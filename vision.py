"""Vision abstraction layer.

Encapsulates the multi-step image-analysis pipeline so the LLM provider
can be swapped without touching the RAG plumbing.

Today: Mistral Pixtral (`pixtral-12b-2409`) for the visual draft +
Mistral-Large for RAG-grounded refinement.

Future swap (one-liner): change `_call_vision()` to hit Groq's
Llama-vision endpoint or any other provider that accepts the
OpenAI-compatible content array `[{type:"text", ...}, {type:"image_url",
...}]`.

Per-specialist prompts come from `Module.vision_focus`. The base prompt
template enforces:
  * the citation marker convention,
  * the "indicative only" disclaimer,
  * the "ask for a better photo if blurry/poor lighting" rule,
  * the red-flag forwarding to the safety post-processor.
"""
from __future__ import annotations

import asyncio
import base64
import io
import logging
from dataclasses import dataclass
from typing import Optional

from PIL import Image

try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral  # type: ignore

from config import Config
from modules import Module, get_module

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public payload type
# ---------------------------------------------------------------------------
@dataclass
class VisionResult:
    answer: str
    model_chain: list[str]
    quality_warning: Optional[str] = None  # set when image is too low-quality to analyse


# ---------------------------------------------------------------------------
# Image preprocessing — strip EXIF, cap long edge at 1600 px, JPEG-encode
# ---------------------------------------------------------------------------
MAX_LONG_EDGE = 1600
MAX_BYTES = 2 * 1024 * 1024   # 2 MB safety cap before base64 inflation


def normalise_image(image_b64: str) -> str:
    """Resize, strip EXIF, JPEG-recompress. Always returns a `data:image/jpeg;base64,...` URI."""
    try:
        if "," in image_b64:
            _, raw = image_b64.split(",", 1)
        else:
            raw = image_b64
        img_bytes = base64.b64decode(raw)
        img = Image.open(io.BytesIO(img_bytes))

        # EXIF gone — Image.open + .save without exif kwarg drops it.
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        w, h = img.size
        if max(w, h) > MAX_LONG_EDGE:
            scale = MAX_LONG_EDGE / max(w, h)
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        # Iteratively reduce quality if still too big
        out = io.BytesIO()
        quality = 88
        while True:
            out.seek(0); out.truncate()
            img.save(out, format="JPEG", quality=quality, optimize=True)
            if out.tell() <= MAX_BYTES or quality <= 55:
                break
            quality -= 8
        return f"data:image/jpeg;base64,{base64.b64encode(out.getvalue()).decode('utf-8')}"
    except Exception as e:
        logger.warning(f"normalise_image failed ({e}); returning original")
        return image_b64 if image_b64.startswith("data:") else f"data:image/jpeg;base64,{image_b64}"


def quality_check(image_b64: str) -> Optional[str]:
    """Return a human-readable warning if the image is unusable, else None."""
    try:
        if "," in image_b64:
            _, raw = image_b64.split(",", 1)
        else:
            raw = image_b64
        img = Image.open(io.BytesIO(base64.b64decode(raw)))
        w, h = img.size
        if min(w, h) < 200:
            return "The image is very small. Please upload a photo at least 400×400 pixels."
        return None
    except Exception:
        return "I couldn't read the uploaded file. Please re-upload a JPG or PNG image."


# ---------------------------------------------------------------------------
# Prompt assembly — per-specialist focus + universal rules
# ---------------------------------------------------------------------------
_BASE_VISION_RULES = """\
Format your response as a tight, professional analysis.

1. Start with a concrete description of what you actually see in the
   image: "In the attached image, I can see…". Do not invent details
   that aren't visible.

2. If the image is blurry, poorly lit, or doesn't show what's needed,
   say so explicitly and ask the user for a better photo. Do NOT guess.

3. Provide a Visual Assessment section followed by an Action Plan
   (numbered list of 2–4 concrete next steps).

4. End with this exact line:
   *Image-based analysis is indicative only.*

5. If you observe blood, severe lameness, swollen quarter with
   discoloration, abnormal milk colour, downer cow, or any sign of a
   notifiable disease, prepend a SHORT urgent line at the very top
   that the safety layer will recognise (use the word "veterinary" so
   the post-processor escalates correctly).

6. Do NOT wrap the entire response in ```markdown ... ``` code blocks.
"""


def build_vision_prompt(module: Module, user_query: str) -> str:
    focus = module.vision_focus or "general dairy operations relevant to your specialty."
    return (
        f"You are Lactara's **{module.display_name}** for the IIT Kharagpur "
        f"Agricultural & Food Engineering department.\n\n"
        f"User query: '{user_query}'\n\n"
        f"Your visual focus for this domain:\n{focus}\n\n"
        + _BASE_VISION_RULES
    )


def build_refine_prompt(module: Module, prelim: str, ctx_block: str) -> str:
    return (
        f"{module.system_prompt}\n\n"
        f"=== Preliminary visual analysis (your draft):\n{prelim}\n\n"
        f"=== Knowledge-base context (numbered for citation):\n"
        f"{ctx_block or '(no relevant retrieval context — write the final answer from the visual analysis alone)'}\n\n"
        "Rewrite the visual analysis as the final answer. Cite the context "
        "using [1], [2], … markers — only cite numbers that appear above. "
        "Preserve every safety phrase from the draft. Do NOT add a "
        "References section yourself — the pipeline appends it."
    )


# ---------------------------------------------------------------------------
# Provider client (Mistral) — single shared instance
# ---------------------------------------------------------------------------
_client: Optional[Mistral] = None


def _get_client() -> Mistral:
    global _client
    if _client is None:
        _client = Mistral(api_key=Config.MISTRAL_API_KEY, timeout_ms=Config.REQUEST_TIMEOUT * 1000)
    return _client


async def _call_async(model: str, messages: list[dict]):
    """Call Mistral; transparently fall back from async to thread-pooled sync."""
    client = _get_client()
    try:
        return await client.chat.complete_async(model=model, messages=messages)
    except AttributeError:
        return await asyncio.to_thread(client.chat.complete, model=model, messages=messages)


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------
async def describe_image(
    *,
    module_id: str,
    user_query: str,
    image_b64: str,
    chat_history: Optional[list[dict]] = None,
) -> VisionResult:
    """First pass: visual draft only (no RAG context yet)."""
    module = get_module(module_id)
    img_uri = normalise_image(image_b64)

    warn = quality_check(img_uri)
    if warn:
        return VisionResult(answer=warn, model_chain=["pre:quality-check"], quality_warning=warn)

    messages: list[dict] = []
    if chat_history:
        for m in chat_history[-2:]:
            if m.get("role") in ("user", "assistant"):
                messages.append({"role": m["role"], "content": m["content"]})
    messages.append({
        "role": "user",
        "content": [
            {"type": "text", "text": build_vision_prompt(module, user_query)},
            {"type": "image_url", "image_url": img_uri},
        ],
    })

    try:
        resp = await _call_async("pixtral-12b-2409", messages)
        text = resp.choices[0].message.content
        return VisionResult(
            answer=_strip_md_fence(text),
            model_chain=["mistral:pixtral-12b-2409"],
        )
    except Exception as e:
        logger.exception(f"Pixtral call failed: {e}")
        return VisionResult(
            answer="I couldn't analyse the image right now (vision provider error). "
                   "Please retry in a moment.",
            model_chain=["fallback:none"],
        )


async def refine_with_context(
    *,
    module_id: str,
    preliminary: str,
    context_block: str,
) -> VisionResult:
    """Second pass: rewrite the visual draft with retrieval context for citations."""
    module = get_module(module_id)
    prompt = build_refine_prompt(module, preliminary, context_block)
    try:
        resp = await _call_async(
            "mistral-large-latest",
            [{"role": "user", "content": prompt}],
        )
        return VisionResult(
            answer=_strip_md_fence(resp.choices[0].message.content),
            model_chain=["mistral:mistral-large-latest"],
        )
    except Exception as e:
        logger.exception(f"Mistral-Large refinement failed: {e}")
        return VisionResult(answer=preliminary, model_chain=["mistral:pixtral-12b-2409 (no-refine)"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _strip_md_fence(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```markdown"):
        text = text[len("```markdown"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text
