"""FastAPI surface for the modular Dairy Supply Chain Assistant.

Endpoints:
  GET  /                  -- liveness
  GET  /health            -- readiness (vectorstore + LLM clients)
  GET  /modules           -- A..H definitions for the sidebar
  GET  /calculators       -- calculator definitions for the Tools menu
  POST /calculate         -- run a calculator with a JSON payload
  POST /chat              -- main RAG endpoint (returns provenance bundle)
  POST /explain_simpler   -- "Explain like I'm a farmer" rewrite
  POST /summarize_paper   -- upload a PDF, get a structured summary
  POST /summarize         -- short conversation title
  POST /transcribe        -- voice -> text via Groq Whisper
"""
from __future__ import annotations

# Chroma needs pysqlite3 on systems where the bundled sqlite3 is too old.
try:
    __import__("pysqlite3")
    import sys as _sys
    _sys.modules["sqlite3"] = _sys.modules.pop("pysqlite3")
except ImportError:
    pass

import asyncio
import io
import logging
import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
from pydantic import BaseModel

try:
    from mistralai import Mistral  # noqa: F401  (re-export ensures import works)
except ImportError:
    from mistralai.client import Mistral  # noqa: F401

from calculators import calculator_choices, run_calculator
from config import Config
from modules import module_choices
from utils import (
    generate_followup_questions,
    initialize_llm,
    load_retriever,
    process_query_v2,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

app = FastAPI(
    title="Dairy Supply Chain Assistant API",
    description="Modular RAG bot for the dairy supply chain (A–H).",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Globals (warmed on startup)
# ---------------------------------------------------------------------------
vectorstore = None
base_llm = None
groq_client = None


@app.on_event("startup")
async def startup_event():
    global vectorstore, base_llm, groq_client
    logger.info("Server starting…")
    try:
        vectorstore = load_retriever()
        base_llm = initialize_llm()
        groq_client = Groq(api_key=Config.GROQ_API_KEY)
        logger.info("Vectorstore + LLM clients initialised")
    except Exception as e:
        logger.exception(f"Startup error: {e}")


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    query: str
    language: str = "english"
    image_data: Optional[str] = None
    chat_history: Optional[List[ChatMessage]] = []
    manual_module: Optional[str] = None       # A..I — overrides the router
    experiment_mode: Optional[str] = "precise" # "precise" | "creative" — affects style only
    # Phase 4c: explicit "Deep Research" mode — forces the live web agent
    # (Tavily) on even when corpus similarity is high. Default off; toggled
    # by the magnifier button in InputBar. Costs a paid search query.
    deep_research: Optional[bool] = False


class CalcRequest(BaseModel):
    calculator_id: str
    payload: Dict[str, Any] = {}


class ExplainSimplerRequest(BaseModel):
    text: str
    language: str = "english"   # "english" | "hindi"


class SummarizeRequest(BaseModel):
    text: str


# ---------------------------------------------------------------------------
# Translation (EN <-> HI). Cached in-memory.
# ---------------------------------------------------------------------------
_translation_cache: dict[tuple[str, str], str] = {}


def _translate(text: str, target_language: str) -> str:
    if not text or target_language.lower() == "english":
        return text
    key = (target_language.lower(), text)
    if key in _translation_cache:
        return _translation_cache[key]

    if target_language.lower() == "hindi":
        prompt = (
            "Translate the following English text to natural conversational "
            "Hindi as spoken in rural India. Keep technical terms (CP, ME, "
            "HTST, FSSAI, IS 1479, etc.), numbers, units, and citation "
            "markers like [1] EXACTLY as they are. Return only the "
            f"translation.\n\nText:\n{text}"
        )
    else:
        prompt = f"Translate the following text to {target_language}, preserving numbers and citation markers exactly.\n\n{text}"

    try:
        time.sleep(0.2)  # rate-limit friendliness
        resp = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
        )
        out = resp.choices[0].message.content.strip()
        _translation_cache[key] = out
        return out
    except Exception as e:
        logger.warning(f"Translation failed: {e}")
        return text


# ---------------------------------------------------------------------------
# Liveness / readiness / catalog endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def root():
    return {"status": "online", "name": "Dairy Supply Chain Assistant API", "version": "2.0.0"}


@app.get("/health")
async def health():
    vs_ready = vectorstore is not None
    llm_ready = base_llm is not None
    groq_ready = groq_client is not None
    ready = vs_ready and llm_ready and groq_ready
    return {
        "status": "ready" if ready else "warming_up",
        "ready": ready,
        "vectorstore": "ready" if vs_ready else "pending",
        "llm": "ready" if llm_ready else "pending",
        "groq": "ready" if groq_ready else "pending",
    }


@app.get("/modules")
async def list_modules():
    return {"modules": module_choices()}


@app.get("/calculators")
async def list_calculators():
    return {"calculators": calculator_choices()}


@app.get("/stats")
async def stats():
    """Live counts pulled from the vector DB — feeds the landing page
    pillars, specialist tiles ("X documents · Y calculators"), and the
    source-mix bar chart. Never hardcode numbers in the UI."""
    global vectorstore
    try:
        if vectorstore is None:
            vectorstore = load_retriever()
        raw = vectorstore._collection.get(include=["metadatas"])
        metas = raw.get("metadatas") or []

        # Per-section counts
        by_section: dict[str, int] = {}
        by_source: dict[str, int] = {}
        by_evidence: dict[str, int] = {}
        unique_files = set()
        for meta in metas:
            sec = meta.get("section") or "unknown"
            by_section[sec] = by_section.get(sec, 0) + 1
            st = meta.get("source_type") or "other"
            by_source[st] = by_source.get(st, 0) + 1
            ev = meta.get("evidence_level")
            ev_key = f"level_{ev}" if ev else "unknown"
            by_evidence[ev_key] = by_evidence.get(ev_key, 0) + 1
            if meta.get("filename"):
                unique_files.add(meta["filename"])

        return {
            "status": "success",
            "total_chunks": len(metas),
            "unique_documents": len(unique_files),
            "by_section": by_section,
            "by_source_type": by_source,
            "by_evidence_level": by_evidence,
            "modules_count": len(module_choices()),
            "calculators_count": len(calculator_choices()),
        }
    except Exception as e:
        logger.exception(f"/stats failed: {e}")
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# Calculator runner
# ---------------------------------------------------------------------------
@app.post("/calculate")
async def calculate(req: CalcRequest):
    result = run_calculator(req.calculator_id, req.payload or {})
    if isinstance(result, dict) and result.get("error"):
        return {"status": "error", "error": result["error"]}
    return {"status": "success", "result": result}


# ---------------------------------------------------------------------------
# Main chat endpoint
# ---------------------------------------------------------------------------
async def _call_with_retry(coro_factory, *, max_attempts: int = 3, base_delay: float = 1.5):
    last = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await coro_factory()
        except Exception as e:
            last = e
            status = getattr(e, "status_code", None)
            if status == 429 and attempt < max_attempts:
                wait = base_delay + attempt
                logger.info(f"Rate limit; retry {attempt}/{max_attempts} in {wait}s")
                await asyncio.sleep(wait)
                continue
            if attempt >= max_attempts:
                raise
            await asyncio.sleep(0.5)
    raise last  # pragma: no cover


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    global vectorstore
    try:
        if vectorstore is None:
            vectorstore = load_retriever()

        history = [{"role": m.role, "content": m.content} for m in (request.chat_history or [])]

        # Translate query into English for the pipeline
        english_query = request.query
        if request.language.lower() == "hindi":
            english_query = _translate(request.query, target_language="english")

        async def _run():
            return await process_query_v2(
                english_query,
                vectorstore,
                user_image_data=request.image_data,
                chat_history=history,
                manual_module=request.manual_module,
                experiment_mode=request.experiment_mode,
                force_web_search=bool(request.deep_research),
            )

        payload = await _call_with_retry(_run)

        # Translate the answer back if the user wants Hindi
        if request.language.lower() == "hindi":
            payload["answer"] = _translate(payload["answer"], target_language="hindi")

        # Generate follow-ups in the target language
        try:
            payload["followups"] = await generate_followup_questions(
                payload["answer"], language=request.language
            )
        except Exception as e:
            logger.warning(f"followups failed: {e}")
            payload["followups"] = []

        payload["status"] = "success"
        # Backwards-compat aliases for the existing React frontend
        payload["response"] = payload["answer"]
        return payload

    except Exception as e:
        logger.exception(f"chat failed: {e}")
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# Explain-like-I'm-a-farmer toggle
# ---------------------------------------------------------------------------
@app.post("/explain_simpler")
async def explain_simpler(req: ExplainSimplerRequest):
    if not req.text.strip():
        return {"status": "error", "error": "text is required"}

    prompt = (
        "Rewrite the following dairy-farming answer in plain language a "
        "smallholder farmer would easily understand. Avoid jargon. Keep all "
        "warnings, vet referrals, and citation markers like [1] intact. "
        "Use short sentences and concrete examples (e.g., 'a litre of "
        f"warm water', 'a bucket of feed').\n\nText:\n{req.text}"
    )
    try:
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )
        out = resp.choices[0].message.content.strip()
        if req.language.lower() == "hindi":
            out = _translate(out, "hindi")
        return {"status": "success", "text": out}
    except Exception as e:
        logger.exception(f"explain_simpler failed: {e}")
        return {"status": "error", "error": str(e)}


# ---------------------------------------------------------------------------
# Paper summariser — upload a PDF, classify into A..H, summarise
# ---------------------------------------------------------------------------
@app.post("/summarize_paper")
async def summarize_paper(file: UploadFile = File(...)):
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise HTTPException(status_code=500, detail="PyMuPDF (pymupdf) not installed on the server.")

    raw = await file.read()
    try:
        doc = fitz.open(stream=raw, filetype="pdf")
        text = "\n\n".join(page.get_text() for page in doc)[:60_000]   # safety cap
        doc.close()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse PDF: {e}")

    if not text.strip():
        return {"status": "error", "error": "PDF appeared to be empty / image-only."}

    # Classify which module
    from router import route as route_query
    from utils import get_embedder
    decision = route_query(text[:2000], embedder=get_embedder())

    summary_prompt = (
        "You are summarising a scientific paper for a Dairy Supply Chain "
        "knowledge base.\n\n"
        f"Paper text (truncated):\n{text[:15000]}\n\n"
        "Produce a JSON object with these keys exactly:\n"
        "  title (string), authors (string), year (int or null), "
        "methods (string), findings (string), practical_implications "
        "(string), keywords (list of strings, max 8).\n"
        "Return ONLY the JSON object."
    )
    try:
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": summary_prompt}],
            response_format={"type": "json_object"},
        )
        import json as _json
        try:
            summary = _json.loads(resp.choices[0].message.content)
        except _json.JSONDecodeError:
            summary = {"raw": resp.choices[0].message.content}
    except Exception as e:
        logger.exception(f"summarize_paper LLM failed: {e}")
        summary = {"error": str(e)}

    return {
        "status": "success",
        "module_id": decision.module_id,
        "module_confidence": round(decision.confidence, 3),
        "summary": summary,
        "filename": file.filename,
    }


# ---------------------------------------------------------------------------
# Conversation title
# ---------------------------------------------------------------------------
@app.post("/summarize")
async def summarize(req: SummarizeRequest):
    try:
        prompt = (
            f"Create a very short professional title (max 4 words) for a dairy-"
            f"farming conversation that started with: '{req.text}'. Return "
            "ONLY the title, no quotes, no punctuation."
        )
        resp = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
        )
        title = resp.choices[0].message.content.strip().strip('"*')
        return {"status": "success", "title": title}
    except Exception:
        return {"status": "success", "title": req.text[:25] + "…"}


# ---------------------------------------------------------------------------
# Voice transcription
# ---------------------------------------------------------------------------
@app.post("/transcribe")
async def transcribe(audio_file: UploadFile = File(...), language: str = Form("english")):
    try:
        audio_bytes = await audio_file.read()
        client = Groq(api_key=Config.GROQ_API_KEY)
        lang_code = "hi" if language.lower() == "hindi" else "en"
        transcription = await asyncio.to_thread(
            client.audio.transcriptions.create,
            file=("audio.wav", io.BytesIO(audio_bytes).read()),
            model="whisper-large-v3-turbo",
            language=lang_code,
        )
        return {"status": "success", "text": transcription.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription error: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
