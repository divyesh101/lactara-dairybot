"""Runtime RAG pipeline.

Two entry points:

  * `process_query()`      -- legacy 2-tuple `(answer, images)` shape, kept
                              so the old Streamlit / vanilla-JS frontends
                              don't break while we migrate.
  * `process_query_v2()`   -- new shape returning a full provenance bundle:
                              answer + module + safety tier + citations +
                              confidence + source mix + retrieved-images.

The pipeline is:
    query
      -> [pre] safety.classify_risk      (red-flag detection)
      -> [pre] router.route              (module A..H selection)
      -> retrieval (Chroma, filtered by `section` if backfill has been run)
      -> citations.build_bundle          (similarity, citations, confidence)
      -> knowledge-gap short-circuit     (if max_sim < threshold)
      -> LLM call                        (Groq text / Mistral vision)
      -> [post] citation rendering + safety disclaimer
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image
from groq import Groq
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
try:
    # mistralai 1.x
    from mistralai import Mistral
except ImportError:
    # mistralai 0.x
    from mistralai.client import Mistral

import citations as citations_mod
import safety as safety_mod
from config import Config
from modules import get_module
from router import RoutingDecision, route as route_query

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared resource initialisation
# ---------------------------------------------------------------------------
_embedder: Optional[HuggingFaceEmbeddings] = None


def get_embedder() -> HuggingFaceEmbeddings:
    """Cache a single embedder instance for the process."""
    global _embedder
    if _embedder is None:
        _embedder = HuggingFaceEmbeddings(
            model_name="BAAI/bge-large-en-v1.5",
            model_kwargs={"device": "cuda" if Config.USE_GPU else "cpu"},
        )
    return _embedder


def load_retriever() -> Chroma:
    return Chroma(
        collection_name="knowledge_base",
        embedding_function=get_embedder(),
        persist_directory=str(Config.CHROMA_DIR),
    )


def initialize_llm() -> Mistral:
    return Mistral(api_key=Config.MISTRAL_API_KEY, timeout_ms=Config.REQUEST_TIMEOUT * 1000)


# ---------------------------------------------------------------------------
# Helpers retained from the old utils.py (still used by other call sites)
# ---------------------------------------------------------------------------
def deserialize_metadata(metadata: Dict) -> Dict:
    """Convert serialised JSON-string metadata fields back to Python objects."""
    out = {}
    for key, value in (metadata or {}).items():
        if isinstance(value, str):
            try:
                out[key] = json.loads(value)
            except json.JSONDecodeError:
                out[key] = value
        else:
            out[key] = value
    return out


def should_include_image(query: str, image_info: Dict) -> bool:
    q = (query or "").lower()
    if any(kw.lower() in q for kw in (image_info.get("keywords") or [])):
        return True
    if any(ind in q for ind in ["look", "show", "appear", "visual", "picture", "image", "diagram", "photo"]):
        return True
    return False


_META_CITE_PATTERNS = [
    # "[no citation … in the context]" / "[no direct citation available …]" -> ""
    (re.compile(r"\s*\[no\s+\w*\s*citation[^\]]*\]\.?", re.IGNORECASE), ""),
    # "[no source available …]" / "[citation needed]" / "[ref needed]" -> ""
    (re.compile(r"\s*\[no\s+\w*\s*source[^\]]*\]\.?", re.IGNORECASE), ""),
    (re.compile(r"\s*\[citation\s+needed\]\.?", re.IGNORECASE), ""),
    (re.compile(r"\s*\[ref(erence)?\s+needed\]\.?", re.IGNORECASE), ""),
    # "according to [1]"  ->  "[1]"
    (re.compile(r"\baccording to\s+(\[\d+\])", re.IGNORECASE), r"\1"),
    # "from the context [1]"  ->  "[1]"
    (re.compile(r"\b(from\s+|in\s+)?the\s+context\s+(\[\d+\])", re.IGNORECASE), r"\2"),
    # "context [1] mentions/provides/states/shows/notes/describes (that) "  ->  ""
    (re.compile(
        r"\bcontext\s+\[\d+\]\s+(mentions|provides|states|shows|notes|describes|discusses|indicates)\s+(that\s+)?",
        re.IGNORECASE,
    ), ""),
    # "[1] provides context / background / information for/about ..."  ->  ""
    (re.compile(
        r"\s*\[\d+\]\s+(provides|gives|offers)\s+(context|background|information)\b[^.\n]*\.\s*",
        re.IGNORECASE,
    ), " "),
    # "as shown in [1]"  ->  "[1]"
    (re.compile(r"\bas\s+(shown|noted|seen|demonstrated)\s+in\s+(\[\d+\])", re.IGNORECASE), r"\2"),
    # User can't see figures / tables embedded inside retrieved PDF chunks.
    # Drop the artifact reference but keep the citation marker.
    # "as shown in figure 1 in [2]" / "according to figure 1 in [2]" -> "[2]"
    (re.compile(
        r"\b(?:as\s+(?:shown|seen|illustrated|depicted)|according to|per|refer(?:ring)? to|in)\s+"
        r"(?:figure|fig\.?|table|annex|exhibit|chart|diagram|image|plate)\s+\w+\s+in\s+"
        r"(\[\d+\])",
        re.IGNORECASE,
    ), r"\1"),
    # "Figure 1 in [2] shows / suggests / says ..." -> "[2] shows / suggests / says ..."
    (re.compile(
        r"\b(?:figure|fig\.?|table|annex|exhibit|chart|diagram|image|plate)\s+\w+\s+in\s+"
        r"(\[\d+\])\s+(shows|suggests|says|states|indicates|describes|notes|presents|provides|gives)\b",
        re.IGNORECASE,
    ), r"\1 \2"),
    # Standalone "see figure 1" / "see table 2" -> ""
    (re.compile(
        r"\s*\(?\bsee\s+(?:figure|fig\.?|table|annex|exhibit|chart|diagram|plate)\s+[\w\d.-]+\)?",
        re.IGNORECASE,
    ), ""),
    # Double-space cleanup
    (re.compile(r"  +"), " "),
]


# Force-bracket bare numbers used as citations. The LLM sometimes writes
# "in context 1, 2 and 3" or "as listed in 4 and 5" — without brackets,
# our citation-chip renderer can't pick them up. These regexes catch the
# common "<noun-prep> N (, M)... (and M)?" patterns and rewrite to
# "[N], [M]…".
_BARE_CITE_TRIGGER = re.compile(
    r"\b(context|reference|references|source|sources|listed|mentioned|in|as|per)\s+"
    r"(\d{1,3}(?:\s*,\s*\d{1,3})*(?:\s*,?\s*(?:and|&)\s*\d{1,3})?)"
    r"(?=[\s,.;:!?)]|$)",
    re.IGNORECASE,
)


def _bracketize_run(run: str) -> str:
    """Turn a run of bare numbers like '1, 2 and 3' into '[1], [2] and [3]'."""
    return re.sub(r"(\d{1,3})", r"[\1]", run)


def _force_bracket_citations(text: str) -> str:
    """Find unbracketed citation runs after trigger words (context, in, as,
    listed, per, etc.) and wrap each number in [].
    Skip if the number is already bracketed or part of a larger number.
    """
    if not text:
        return text

    def repl(m):
        trigger = m.group(1)
        run = m.group(2)
        return f"{trigger} {_bracketize_run(run)}"
    return _BARE_CITE_TRIGGER.sub(repl, text)


def scrub_meta_citation_chatter(text: str) -> str:
    """Strip the few meta-commentary phrases the LLM still produces despite
    the system prompt rules. Run on every answer before it's returned."""
    if not text:
        return text
    out = text
    for pat, sub in _META_CITE_PATTERNS:
        out = pat.sub(sub, out)
    return out.strip()


# The safety layer appends an official disclaimer footer at the end of
# every answer. Some LLM outputs duplicate it because they were taught
# (via prompt history / training) to "always close with a disclaimer".
# Strip those LLM-written closing paragraphs so we don't show two.
_DISCLAIMER_BANNED_LINES = re.compile(
    r"(?:^|\n)\s*(?:[-_*]+\s*\n)?\s*"
    r"\*?(?:"
    # Sentence patterns the LLM uses for its self-written closing
    r"this is general guidance[^\n]*"
    r"|always verify (?:with|against)[^\n]*"
    r"|(?:dairybot|lactara) is a decision[- ]support tool[^\n]*"
    r"|consult a (?:registered )?veterinar(?:ian|y)[^\n]*"
    r"|consult (?:your )?(?:local )?(?:vet|veterinarian|extension)[^\n]*"
    r"|educational information based on the cited sources[^\n]*"
    r")\*?"
    r"(?:\s*\.\s*)*",
    re.IGNORECASE,
)


def strip_llm_disclaimer(text: str) -> str:
    """Strip any closing-paragraph disclaimer the LLM wrote itself, so the
    safety post-processor's official footer doesn't duplicate."""
    if not text:
        return text
    out = _DISCLAIMER_BANNED_LINES.sub("\n", text)
    # Collapse runs of horizontal-rule + blank lines that may be left over
    out = re.sub(r"\n\s*-{3,}\s*\n(?:\s*\n)+", "\n\n", out)
    return out.strip()


def strip_markdown_wrapping(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("```markdown"):
        text = text[len("```markdown"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text


def format_table_data(table_data: Dict) -> str:
    """Format structured table data as readable bullets. (No `eval`.)"""
    try:
        if isinstance(table_data, str):
            table_data = json.loads(table_data)
        if isinstance(table_data, dict):
            return "\n".join(f"- {k}: {v}" for k, v in table_data.items())
        return str(table_data)
    except Exception:
        return str(table_data)


def compress_image_if_needed(image_base64: str, max_size_mb: float = 2.0) -> str:
    try:
        if "," in image_base64:
            _, encoded = image_base64.split(",", 1)
        else:
            encoded = image_base64
        img_data = base64.b64decode(encoded)
        if len(img_data) / (1024 * 1024) <= max_size_mb:
            return image_base64
        img = Image.open(io.BytesIO(img_data))
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.thumbnail((1536, 1536), Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=75, optimize=True)
        return f"data:image/jpeg;base64,{base64.b64encode(out.getvalue()).decode('utf-8')}"
    except Exception as e:
        logger.error(f"Compression failed: {e}")
        return image_base64


# ---------------------------------------------------------------------------
# Retrieval — module-aware
# ---------------------------------------------------------------------------
def _dense_retrieve(
    vectorstore: Chroma,
    query: str,
    section: Optional[str],
    k: int = Config.RETRIEVAL_K,
) -> Tuple[list[tuple[Document, float]], list[Document]]:
    """Dense-only retrieval (legacy path). Filtered by `section` with an
    unfiltered top-up if the filter returns too few results."""
    fetch_k = max(k * 3, k + 4)

    text_filter: Optional[dict] = None
    if section:
        # Chroma 0.4.x filter: {field: {"$eq": value}}
        text_filter = {"section": {"$eq": section}}

    try:
        results = vectorstore.similarity_search_with_score(query, k=fetch_k, filter=text_filter)
    except Exception as e:
        logger.warning(f"Filtered retrieval failed ({e}); falling back to unfiltered")
        results = vectorstore.similarity_search_with_score(query, k=fetch_k)

    if section and len(results) < k:
        # Top up with unfiltered results — keep the filter-matched ones first
        try:
            extra = vectorstore.similarity_search_with_score(query, k=fetch_k)
            seen = {id(d) for d, _ in results}
            for doc, score in extra:
                if id(doc) not in seen:
                    results.append((doc, score))
                if len(results) >= fetch_k:
                    break
        except Exception:
            pass

    text_chunks = [(d, s) for d, s in results if (d.metadata or {}).get("type") != "image"][:k]
    image_chunks = [d for d, _ in results if (d.metadata or {}).get("type") == "image"][:2]
    return text_chunks, image_chunks


def _retrieve(
    vectorstore: Chroma,
    query: str,
    section: Optional[str],
    k: int = Config.RETRIEVAL_K,
) -> Tuple[list[tuple[Document, float]], list[Document]]:
    """Hybrid retrieval (Phase 4a): dense + BM25, fused via RRF, then
    cross-encoder reranked. Falls back to dense-only on any failure.

    Always tops up with at least 2 URL-having chunks when the primary
    result set is all local-PDF (no public link). That guarantees the
    references panel has at least some citable, professor-showable
    Europe PMC / DOI / Wikipedia links — even when the legacy corpus
    chunks are stronger BM25 matches.

    Each layer can be disabled via env vars (LACTARA_BM25=0,
    LACTARA_RERANK=0) — see retrieval.py for details.
    """
    from retrieval import hybrid_retrieve  # local import: optional dependency

    def _dense():
        return _dense_retrieve(vectorstore, query, section, k=k)

    try:
        text_chunks, image_chunks = hybrid_retrieve(
            vectorstore, query, section=section, k=k, dense_fn=_dense
        )
    except Exception as e:
        logger.warning(
            "Hybrid retrieval failed (%s); falling back to dense-only.", e
        )
        text_chunks, image_chunks = _dense()

    # Citable-source top-up. If the primary k chunks have NO real URL,
    # query a few URL-having chunks from the same section so the user
    # always has something to point a professor at. We pick from a wider
    # dense search and filter in Python.
    has_real_url = any(
        ((d.metadata or {}).get("doi_or_url") or (d.metadata or {}).get("url"))
        for d, _ in text_chunks
    )
    if not has_real_url:
        try:
            extra, _ = _dense_retrieve(vectorstore, query, section, k=k * 4)
            citable = [
                (d, s) for (d, s) in extra
                if ((d.metadata or {}).get("doi_or_url") or (d.metadata or {}).get("url"))
            ]
            if not citable and section:
                # Last resort: drop the section filter and try anywhere in
                # the corpus — better an off-section real link than none.
                extra2, _ = _dense_retrieve(vectorstore, query, section=None, k=k * 4)
                citable = [
                    (d, s) for (d, s) in extra2
                    if ((d.metadata or {}).get("doi_or_url") or (d.metadata or {}).get("url"))
                ]
            text_chunks = text_chunks + citable[:2]
            if citable:
                logger.info("Citation top-up added %d URL-having chunk(s).",
                            min(2, len(citable)))
        except Exception as e:
            logger.warning("Citable-source top-up failed: %s", e)

    return text_chunks, image_chunks


# ---------------------------------------------------------------------------
# Prompt assembly
# ---------------------------------------------------------------------------
# Stopwords for term-overlap filtering — keep this list short; we want to
# preserve any 4+ char word that's likely the user's actual topic.
_QUERY_STOPWORDS = frozenset({
    "what", "when", "where", "which", "while", "with", "would", "could",
    "should", "shall", "their", "there", "these", "those", "they",
    "have", "this", "that", "from", "into", "onto", "your", "yours",
    "about", "after", "before", "above", "below", "under", "over",
    "than", "then", "some", "such", "very", "much", "more", "most",
    "many", "also", "just", "only", "even", "ever", "tell", "told",
    "give", "gave", "going", "good", "best", "make", "made", "want",
    "need", "look", "find", "show", "know", "knew", "think", "thought",
    "okay", "yeah", "yes", "please", "thanks", "hello",
    "doesn", "didn", "wasn", "weren", "isn", "aren", "haven", "hasn",
    "don", "won", "can", "cannot",
    # Verbs + filler that show up in dairy questions but aren't topical
    "use", "used", "uses", "using", "do", "does", "did", "doing",
    "the", "and", "but", "for", "are", "was", "were", "been", "being",
    "left", "leftover",  # the user said "leftover water" — both filler
})


def _query_terms(query: str) -> set[str]:
    """Extract significant 4+ char content words from the user query, used
    to verify retrieved chunks actually mention what the user asked about."""
    if not query:
        return set()
    words = re.findall(r"[a-zA-Z][a-zA-Z'-]{3,}", query.lower())
    return {w for w in words if w not in _QUERY_STOPWORDS}


def _chunk_mentions_query(doc_text: str, terms: set[str]) -> bool:
    """True if the chunk contains any of the user's content words. We're
    permissive — substring match, lowercased."""
    if not terms or not doc_text:
        return False
    body = doc_text.lower()
    return any(t in body for t in terms)


_MODE_SUFFIX = {
    "creative": (
        "\n\nSTYLE: Lean engaging and exploratory. Use vivid concrete examples, "
        "analogies a smallholder farmer would recognise, and a warm tone. "
        "Still ground every factual claim in the retrieved context or the "
        "general-knowledge fallback rules above."
    ),
    "precise": (
        "\n\nSTYLE: Be tight, factual, and direct. Skip filler. Lead with "
        "numbers, ranges, and units when they apply."
    ),
    # Activated by the Deep Research button. The user has explicitly
    # accepted a longer wait in exchange for a ChatGPT-style, deeply
    # researched answer. We force more length, more structure, and
    # heavy use of the live web citations that were just retrieved.
    "deep_research": (
        "\n\nSTYLE — DEEP RESEARCH MODE\n"
        "The user invoked Deep Research and just paid (in latency and "
        "tokens) for a thorough, well-cited answer. Match that effort:\n"
        "- Aim for 8–14 paragraphs, structured like a well-edited "
        "ChatGPT / Wikipedia overview. Multiple `###` sections are "
        "expected.\n"
        "- Open with a 2–4 sentence executive summary that directly "
        "answers the question, then expand into sections.\n"
        "- Cover scope thoroughly: definitions, mechanisms / how it "
        "works, real-world numbers and ranges, regulatory context "
        "(FSSAI / BIS / Codex / DAHD where relevant), practical do's "
        "and don'ts, and common pitfalls.\n"
        "- Cite EVERY live-web source `[n]` you draw from at least "
        "once. Prefer web/government/peer-reviewed citations over "
        "corpus citations when both speak to the same claim — fresh, "
        "linkable sources are exactly why the user clicked Deep "
        "Research.\n"
        "- Use Markdown tables for any comparison of 3+ items "
        "(standards, breeds, processing methods, etc.).\n"
        "- End with a `### Key takeaways` bullet list and a "
        "`### Further reading` block listing 3–5 of the most useful "
        "cited sources by `[n]` and one-line description.\n"
        "- Use plain language; define every technical term inline on "
        "first use. Keep sentences readable (15–25 words).\n"
        "- Do NOT add a self-written disclaimer footer — the system "
        "appends one automatically."
    ),
}


def _build_text_messages(
    *,
    module_id: str,
    query: str,
    bundle: citations_mod.RetrievalBundle,
    chat_history: Optional[List[Dict]] = None,
    experiment_mode: str = "precise",
    auto_routed: bool = False,
) -> list[dict]:
    """Build a messages list for the chat-completion call.

    Off-topic chunks tend to hijack the LLM (it cites them dutifully even
    when they're irrelevant). Two guards here:

      1. Drop individual chunks with similarity < CHUNK_KEEP_THRESHOLD
         from the context block — they never reach the LLM.
      2. Use a higher RELEVANT_THRESHOLD (0.65) for the "context is
         relevant — cite it" hint. Below that we tell the LLM to fall
         back to general dairy science.
    """
    CHUNK_KEEP_THRESHOLD = 0.55     # per-chunk floor
    RELEVANT_THRESHOLD = 0.65       # max-sim floor for "trust the context"

    module = get_module(module_id)

    # Separate corpus (origin='corpus', has similarity) from web citations
    # (origin='web', no similarity score). The corpus chunks go through
    # the similarity / term-overlap filter; web chunks always pass through.
    web_citations = [c for c in bundle.citations if c.origin == "web"]

    # Pair (citation, doc, sim) and keep only the strong corpus chunks.
    # `citation_docs` / `citation_sims` are guaranteed aligned with
    # `citations` (post URL-preference re-rank) — see citations.build_bundle.
    ranked = list(zip(bundle.citations, bundle.citation_docs, bundle.citation_sims))
    strong = [(c, d, s) for (c, d, s) in ranked
              if c.origin == "corpus" and s >= CHUNK_KEEP_THRESHOLD]

    # Term-overlap filter: even if a chunk passes the similarity bar, drop
    # it unless it actually mentions one of the user's content words. This
    # catches the "user asks about paneer whey, chunk talks about manure
    # storage" failure mode where embedding similarity is misleadingly
    # high for tangentially-related dairy text.
    terms = _query_terms(query)
    if terms and len(strong) > 0:
        on_topic = [(c, d, s) for (c, d, s) in strong
                    if _chunk_mentions_query(d.page_content, terms)]
        # Only apply the filter if it leaves us with at least one chunk;
        # otherwise we'd starve the LLM of context entirely on rare
        # vocabulary. (Empty context still triggers the general-knowledge
        # fallback below — that's fine.)
        if on_topic:
            strong = on_topic
        else:
            # No chunk mentions the user's topic at all. Force-empty the
            # context so the LLM goes straight to general-knowledge mode.
            strong = []

    # Renumber: corpus chunks first, then web citations after them.
    corpus_ctx_parts = []
    for new_n, (c, doc, _sim) in enumerate(strong, start=1):
        c.n = new_n
        corpus_ctx_parts.append(f"[{new_n}] {doc.page_content.strip()}")

    web_ctx_parts = []
    web_start_n = len(corpus_ctx_parts) + 1
    for offset, c in enumerate(web_citations):
        c.n = web_start_n + offset
        # Web context: include domain so the LLM knows the source authority.
        web_ctx_parts.append(
            f"[{c.n}] ({c.source_type} · {c.authors or c.url}) {c.snippet}"
        )

    has_corpus = bool(corpus_ctx_parts)
    has_web    = bool(web_ctx_parts)

    if has_corpus and has_web:
        context_block = (
            "Curated corpus chunks (extension publications):\n"
            + "\n\n".join(corpus_ctx_parts)
            + "\n\nLive web results from authoritative dairy sources "
              "(govt / standards / journals — fresher data):\n"
            + "\n\n".join(web_ctx_parts)
        )
    elif has_web:
        context_block = (
            "Live web results from authoritative dairy sources "
            "(govt / standards / journals):\n"
            + "\n\n".join(web_ctx_parts)
        )
    elif has_corpus:
        context_block = "\n\n".join(corpus_ctx_parts)
    else:
        context_block = "(no retrieved context)"

    # Trim the bundle in place so the API response surfaces only the
    # citations the LLM was actually shown.
    bundle.citations = [c for (c, _, _) in strong] + web_citations
    bundle.docs       = [d for (_, d, _) in strong]   # web has no Document
    bundle.similarities = [s for (_, _, s) in strong]
    if bundle.similarities:
        bundle.max_similarity = max(bundle.similarities)
        bundle.avg_similarity = sum(bundle.similarities) / len(bundle.similarities)
    elif has_web:
        bundle.max_similarity = 0.7   # treat web hits as decently confident
        bundle.avg_similarity = 0.65
    else:
        bundle.max_similarity = 0.0
        bundle.avg_similarity = 0.0

    has_relevant = (has_corpus and bundle.max_similarity >= RELEVANT_THRESHOLD) or has_web
    retrieval_status = (
        f"RETRIEVAL: {'corpus + web' if (has_corpus and has_web) else ('web' if has_web else 'corpus')} "
        "context provided. Cite specific claims with [n] using the numbers "
        "from the context block. Prefer web sources for current data, "
        "regulations, and research; prefer corpus for hands-on extension advice."
        if has_relevant
        # ---- BRAINSTORM MODE — corpus had nothing useful ----
        else (
            "RETRIEVAL: weak or off-topic. The context block (if any) is "
            "likely about a different sub-topic. IGNORE the numbered "
            "context and DO NOT cite [1], [2], … markers — they don't "
            "back what the user asked.\n\n"
            "BRAINSTORM MODE — the user asked something real and deserves "
            "a real answer. Draw on your established dairy-science training "
            "and write a thorough, useful response. Specifically:\n"
            "  • Open with this exact callout (one line): "
            "`> [!info] No matching documents in the corpus — answering "
            "from general dairy-science training.`\n"
            "  • Then give a detailed answer with concrete numbers, "
            "ranges, units, dimensions, and standards wherever they apply. "
            "Don't be vague. Don't refuse.\n"
            "  • Reference well-known authoritative sources by NAME (not "
            "numbered citations) when they apply, e.g. \"per IS 1479\", "
            "\"FSSAI 2.1.7\", \"Codex Alimentarius CXS 281\", \"NDDB "
            "guidance\", \"FAO Dairy Processing Handbook (Bylund, 1995)\", "
            "\"Tetra Pak Dairy Processing Handbook\", \"ISO 9001\", etc. "
            "Use only sources you are CONFIDENT exist — never fabricate "
            "DOIs, paper titles, or URLs.\n"
            "  • Close with a `### Where to verify` block listing 3–5 "
            "named sources the reader should cross-check against (FSSAI, "
            "BIS, NDDB, Codex, IDF, Tetra Pak handbook, journal name, "
            "etc.) — names only, no fake URLs.\n"
            "  • DO NOT write a self-disclaimer at the end — the system "
            "appends one automatically."
        )
    )

    # When the router chose this specialist (vs the user pinning one),
    # announce that choice so the user understands WHY this answer comes
    # from this specialist. Skipped when the user explicitly pinned the
    # module — they already know.
    routing_preamble = ""
    if auto_routed:
        # We hand the LLM the EXACT specialist name to use. Past failure
        # mode: the LLM saw a calculator name (e.g. "Feed Ration Balancer")
        # mentioned later in the system prompt and substituted it for the
        # specialist display_name in the routing line. The reinforcement
        # below ("DO NOT substitute…") prevents that.
        routing_preamble = (
            "FIRST LINE FORMAT — auto-router picked this specialist for this "
            "question. Open the answer with EXACTLY one short, friendly line "
            "(no heading, no bullet) of the form:\n"
            f"  > This looks like a **{module.title}** question — routed to the "
            f"{module.display_name}. Here's a detailed answer:\n"
            f"The specialist name in that line MUST be exactly "
            f"\"{module.display_name}\" — do NOT substitute a calculator "
            f"name, tool name, or any other phrase. Then leave a blank line "
            f"and write the actual answer. The opener must be a Markdown "
            f"blockquote (begins with `> `).\n\n"
        )

    user_content = (
        f"{routing_preamble}"
        f"{retrieval_status}\n\n"
        f"Context (numbered for citation):\n{context_block}\n\n"
        f"User question: {query}\n\n"
        "Write the answer following the rules in the system message. Cite "
        "the context using [1], [2], … markers — only cite numbers that "
        "appear in the context block above."
    )

    system_prompt = module.system_prompt + _MODE_SUFFIX.get(experiment_mode, _MODE_SUFFIX["precise"])
    # Append self-knowledge / out-of-domain guard when the user is asking
    # ABOUT the bot or asking something clearly off-dairy. These addons
    # are empty for normal in-domain questions, so no token waste there.
    try:
        import bot_self
        system_prompt += bot_self.system_prompt_addons(query)
    except Exception as e:
        logger.warning("bot_self addons failed: %s", e)
    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if chat_history:
        for m in chat_history[-4:]:
            role = m.get("role")
            if role in ("user", "assistant"):
                messages.append({"role": role, "content": m.get("content", "")})
    messages.append({"role": "user", "content": user_content})
    return messages


# ---------------------------------------------------------------------------
# Provenance dataclass
# ---------------------------------------------------------------------------
class Provenance(dict):
    """A plain dict subclass so it's JSON-serialisable and easy to extend."""
    pass


def _make_provenance(
    *,
    routing: RoutingDecision,
    risk: safety_mod.RiskAssessment,
    bundle: citations_mod.RetrievalBundle,
    model_used: str,
    pipeline: str,
) -> Provenance:
    return Provenance(
        module_id=routing.module_id,
        module_title=get_module(routing.module_id).title,
        routing_method=routing.method,
        routing_confidence=round(routing.confidence, 3),
        runner_up_module=routing.runner_up,
        risk_tier=risk.tier,
        red_flag=risk.red_flag,
        red_flag_match=risk.matched_pattern,
        retrieval_k=len(bundle.docs),
        max_similarity=round(bundle.max_similarity, 3),
        avg_similarity=round(bundle.avg_similarity, 3),
        confidence_label=bundle.confidence_label,
        confidence_score=round(bundle.confidence_score, 3),
        source_mix=bundle.source_mix,
        is_knowledge_gap=bundle.is_knowledge_gap,
        model_used=model_used,
        pipeline=pipeline,
    )


# ---------------------------------------------------------------------------
# Chitchat detection — greetings / acks / "what can you do" should NOT go
# through the full RAG + safety pipeline. Detect early and return a brief
# friendly reply instead.
# ---------------------------------------------------------------------------
_CHITCHAT_RE = re.compile(
    r"^\s*("
    r"hi|hii+|hey+|hello+|hola|namaste|namaskar|salaam|"
    r"good\s+(morning|afternoon|evening|night)|gm|ge|gn|"
    r"thanks|thank\s+you|thx|ty|tysm|"
    r"ok|okay|cool|nice|great|got\s+it|sure|alright|awesome|perfect|"
    r"who\s+are\s+you|what\s+(can|do)\s+you\s+do|what\s+is\s+this|"
    r"how\s+do\s+(i|you)|help|how\s+does\s+this\s+work|"
    r"what'?s\s+up|how\s+are\s+you|how'?s\s+it\s+going|"
    r"yo|sup|cheers|bye|goodbye|see\s+(you|ya)|tata|"
    r"test|testing|ping|"
    r"\?+|\.+|"
    r")[\s\.\!\?,]*$",
    re.IGNORECASE,
)


# Phrases that strongly imply the user is referring back to the prior turn
# rather than introducing a brand-new topic. We rewrite the retrieval
# query whenever any of these (or a very short query) shows up alongside
# chat history.
_FOLLOWUP_HINTS = (
    "explain", "elaborate", "more detail", "in detail", "tell me more",
    "go deeper", "expand", "what about", "and what", "and how",
    "what else", "more on", "more about", "continue", "go on",
    "summarize", "summarise", "tldr", "tl;dr", "shorter", "longer",
    "give me steps", "step by step", "walk me through",
    "what does", "what is", "what are",  # often a clarifier of the prior topic
    "why", "how", "when", "where", "which",
    "this", "that", "it", "them", "those", "these",
)


def _looks_like_followup(query: str, has_history: bool) -> bool:
    """True when the query is short / pronoun-heavy / starts with a
    follow-up phrase AND there's prior conversation to refer to."""
    if not has_history or not query:
        return False
    q = query.strip().lower()
    # Very short queries almost always lean on prior context.
    if len(q.split()) <= 4:
        return True
    return any(h in q for h in _FOLLOWUP_HINTS)


async def _rewrite_followup_for_retrieval(
    query: str,
    chat_history: Optional[List[Dict]],
) -> str:
    """If the current query is a vague follow-up ("explain more", "and
    what about X", "in detail"), use the fast LLM to fold the prior
    conversation back in so retrieval matches the actual topic — not
    whatever generic words happen to be in the new turn.

    Returns the rewritten query (or the original on any failure).
    """
    if not chat_history or not _looks_like_followup(query, True):
        return query
    try:
        # Build a tiny rewrite prompt. Only the last two turns are
        # needed — older history adds noise without helping recall.
        recent = []
        for m in chat_history[-4:]:
            role = m.get("role")
            content = (m.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                recent.append(f"{role.upper()}: {content[:400]}")
        if not recent:
            return query

        sys = (
            "You rewrite a vague follow-up question into a self-contained "
            "search query for a dairy-science knowledge base. Use the "
            "prior conversation to fill in any pronouns or implicit topics. "
            "Output ONLY the rewritten query — no preamble, no quotes, no "
            "explanation. Keep it to one sentence under 25 words."
        )
        user = (
            "PRIOR CONVERSATION:\n" + "\n".join(recent) +
            f"\n\nCURRENT QUESTION: {query}\n\n"
            "REWRITTEN SEARCH QUERY:"
        )
        client = Groq(api_key=Config.GROQ_API_KEY)
        resp = await asyncio.to_thread(
            client.chat.completions.create,
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": sys},
                {"role": "user",   "content": user},
            ],
            temperature=0.1,
            max_tokens=80,
        )
        rewritten = (resp.choices[0].message.content or "").strip()
        # Strip surrounding quotes the LLM sometimes adds despite the prompt.
        rewritten = rewritten.strip().strip('"').strip("'").strip()
        if not rewritten or len(rewritten) > 250:
            return query
        logger.info("retrieval-rewrite: %r -> %r", query, rewritten)
        return rewritten
    except Exception as e:
        logger.warning("Followup rewrite failed (%s); using original query.", e)
        return query


def is_chitchat(query: str) -> bool:
    """Return True for short greetings/acks that don't deserve a RAG call."""
    if not query:
        return True
    q = query.strip()
    # Hard cap: anything over 8 words is treated as a real query.
    if len(q.split()) > 8:
        return False
    return bool(_CHITCHAT_RE.match(q))


async def _chitchat_reply(query: str, specialist=None) -> str:
    """Tiny Groq call for a friendly conversational reply. No citations,
    no disclaimer, no module pill."""
    if specialist:
        scope_hint = (
            f"You are currently the **{specialist.display_name}** specialist of "
            f"Lactara. If the user asks a real dairy question, answer in your "
            f"domain ({specialist.title}). For now, the user's message is "
            f"conversational — reply briefly and warmly."
        )
    else:
        scope_hint = (
            "You are Lactara — a domain-specialised assistant for the dairy "
            "supply chain at IIT Kharagpur Agricultural & Food Engineering. "
            "If the user asks what you can do, mention you have **9 specialists** "
            "(Herd & Welfare, Nutrition & Fodder, Milking & Hygiene, Cold Chain, "
            "Process Engineering, Quality & Safety, Packaging, Sustainability, "
            "Breeding & Reproduction) and **6 calculators** (feed ration, "
            "pasteurization equivalence, SCC, cold-chain risk, adulteration "
            "tests, CIP cycle). Suggest they pin a specialist from the sidebar "
            "or just type a real dairy question."
        )

    system_prompt = (
        f"{scope_hint}\n\n"
        "Reply in 1–3 short sentences. Match the user's tone. "
        "Do NOT cite sources, do NOT use [1] / [2] markers, do NOT add a "
        "disclaimer footer. Just be conversational."
    )

    try:
        client = Groq(api_key=Config.GROQ_API_KEY)
        resp = await asyncio.to_thread(
            client.chat.completions.create,
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ],
        )
        return strip_markdown_wrapping(resp.choices[0].message.content)
    except Exception as e:
        logger.warning(f"chitchat groq call failed: {e}")
        # Hardcoded fallback so we never fail
        q = (query or "").lower().strip()
        if any(g in q for g in ["who", "what can", "what do", "help", "how does"]):
            return ("Hi! I'm **Lactara** — a domain-specialised assistant for the "
                    "dairy supply chain. I have 9 specialists (herd welfare, nutrition, "
                    "milking, cold chain, processing, quality, packaging, sustainability, "
                    "breeding) and 6 built-in calculators. Pin a specialist from the "
                    "sidebar, or just ask your dairy question.")
        return "Hi! Ask me anything about dairy — feed, milking, processing, quality, packaging, or sustainability."


def _chitchat_provenance(t0: float, specialist=None) -> "Provenance":
    """Provenance payload for a chitchat reply — no module, no retrieval."""
    return Provenance(
        module_id=specialist.id if specialist else None,
        module_title=specialist.display_name if specialist else "Conversation",
        routing_method="chitchat",
        routing_confidence=1.0,
        runner_up_module=None,
        risk_tier="informational",
        red_flag=None,
        red_flag_match=None,
        retrieval_k=0,
        max_similarity=0.0,
        avg_similarity=0.0,
        confidence_label="—",
        confidence_score=0.0,
        source_mix={},
        is_knowledge_gap=False,
        model_used="groq:llama-3.1-8b-instant (chitchat)",
        pipeline="chitchat",
        latency_ms=int((time.time() - t0) * 1000),
    )


# ---------------------------------------------------------------------------
# v2 entry point — returns the full provenance bundle
# ---------------------------------------------------------------------------
async def process_query_v2(
    query: str,
    vectorstore: Chroma,
    *,
    user_image_data: Optional[str] = None,
    chat_history: Optional[List[Dict]] = None,
    manual_module: Optional[str] = None,
    experiment_mode: str = "precise",   # "precise" | "creative" — style-only
    force_web_search: bool = False,     # Phase 4c — user-opt-in deep research
) -> Dict[str, Any]:
    """Run the full RAG pipeline and return a structured payload.

    Returns:
        {
          "answer": str,                   # markdown, with disclaimer + refs
          "module_id": "A".."H",
          "risk_tier": str,
          "citations": [Citation.dict, …],
          "images": [{image_content, source, description}, …],
          "provenance": {…},               # see _make_provenance
          "followups_hint": …              # caller should generate followups
        }
    """
    t0 = time.time()

    # Chitchat short-circuit — greetings, acks, "what can you do", etc.
    # bypass routing/retrieval/safety entirely. Skip when an image is
    # attached (vision branch) OR when the user is asking ABOUT THE BOT
    # (those need the SELF_KNOWLEDGE-augmented main pipeline, not a
    # tiny conversational reply).
    try:
        import bot_self
        meta = bot_self.is_meta_query(query)
    except Exception:
        meta = False
    if not user_image_data and not meta and is_chitchat(query):
        spec = get_module(manual_module) if manual_module else None
        answer = await _chitchat_reply(query, specialist=spec)
        return {
            "answer": answer,
            "module_id": spec.id if spec else None,
            "risk_tier": "informational",
            "citations": [],
            "images": [],
            "provenance": _chitchat_provenance(t0, specialist=spec),
        }

    routing = route_query(query, embedder=get_embedder(), manual_override=manual_module)
    module = get_module(routing.module_id)

    risk = safety_mod.classify_risk(query, module_id=module.id, default_tier=module.disclaimer_tier)

    # Vision branch: image present → run vision pipeline first, ignore RAG
    # filter (image questions usually need broad retrieval).
    if user_image_data:
        return await _vision_pipeline(
            query=query,
            vectorstore=vectorstore,
            user_image_data=user_image_data,
            routing=routing,
            risk=risk,
            chat_history=chat_history,
            t0=t0,
        )

    # Text branch — corpus retrieval first.
    # Rewrite vague follow-ups ("explain more", "in detail", "what about
    # that") into self-contained search queries using the prior chat so
    # retrieval matches the actual topic instead of grabbing whatever
    # corpus chunk happens to share generic words with "explain more".
    retrieval_query = await _rewrite_followup_for_retrieval(query, chat_history)
    text_chunks, image_chunks = _retrieve(
        vectorstore, retrieval_query, section=module.id,
    )
    bundle = citations_mod.build_bundle(text_chunks)

    # Optional: agentic web search to augment thin/missing corpus context.
    # Triggered when (a) the user asks for "research"/"latest"/"FSSAI"/etc.
    # OR (b) the corpus's max similarity is weak. Free Tavily tier; degrades
    # gracefully when no TAVILY_API_KEY is set.
    web_used = False
    try:
        import web_search
        # Phase 4c: `force_web_search` (Deep Research button) bypasses the
        # confidence gate so the user can explicitly demand fresh sources
        # even when the corpus would have been enough.
        should_search = (
            force_web_search
            or web_search.should_search_web(retrieval_query, max_corpus_sim=bundle.max_similarity)
        )
        if should_search:
            # Deep Research: explicit user opt-in — fetch MORE results
            # (10 vs 5), use Tavily's "advanced" search depth (slower but
            # better-curated). Auto-triggered web search stays cheap.
            # We use the REWRITTEN query so a follow-up ("explain more")
            # still searches for the actual topic, not the literal phrase.
            num = 10 if force_web_search else 5
            web_results = await asyncio.to_thread(
                web_search.search_dairy, retrieval_query, num, deep=force_web_search,
            )
            if web_results:
                # Build the new web citations.
                new_web_cits = [
                    citations_mod.web_result_to_citation(wr, 0)  # n re-assigned below
                    for wr in web_results
                ]
                # Put web citations FIRST in the references list — when the
                # user asked for fresh sources (or the system fell back to
                # web because the corpus was weak), those should be the
                # most prominent references in the panel. Then corpus
                # citations follow in their existing URL-first order.
                merged = new_web_cits + bundle.citations
                # Re-number sequentially so [1], [2], ... line up with the
                # context block the LLM sees and the references panel UI.
                for i, c in enumerate(merged, start=1):
                    c.n = i
                bundle.citations = merged
                # Update the bundle's source_mix so the right-panel shows web slices.
                from collections import Counter
                bundle.source_mix = dict(Counter(c.source_type for c in bundle.citations))
                web_used = True
                logger.info(f"web_search: added {len(web_results)} results "
                            f"({sum(1 for w in web_results if w.source_type != 'web')} from authoritative domains)")
    except ImportError:
        pass  # tavily not installed; skip silently
    except Exception as e:
        logger.warning(f"web_search failed: {e}")

    # Knowledge-gap short-circuit — only fires when neither corpus nor web
    # produced anything usable.
    if bundle.is_knowledge_gap and not web_used:
        answer = safety_mod.apply_disclaimer(
            citations_mod.KNOWLEDGE_GAP_REPLY, risk.tier, risk.red_flag
        )
        prov = _make_provenance(
            routing=routing, risk=risk, bundle=bundle,
            model_used="none (knowledge gap)", pipeline="text",
        )
        prov["latency_ms"] = int((time.time() - t0) * 1000)
        prov["web_search_used"] = False
        return {
            "answer": answer, "module_id": module.id, "risk_tier": risk.tier,
            "citations": [c.to_dict() for c in bundle.citations],
            "images": _image_payload(image_chunks),
            "provenance": prov,
        }

    # LLM call (Groq llama-3.3-70b). `auto_routed` triggers the friendly
    # "This looks like a milking question — routed to ..." opener; we treat
    # an absent or empty manual_module as auto-routed. Deep Research mode
    # overrides the user's `experiment_mode` because the user explicitly
    # asked for the deeper, longer ChatGPT-style answer.
    effective_mode = "deep_research" if force_web_search else experiment_mode
    messages = _build_text_messages(
        module_id=module.id, query=query, bundle=bundle,
        chat_history=chat_history, experiment_mode=effective_mode,
        auto_routed=not bool(manual_module),
    )
    groq_client = Groq(api_key=Config.GROQ_API_KEY)
    # Deep Research asks for 8–14 paragraphs + tables + sections; default
    # max_tokens (~1024) gets truncated. Give it room.
    max_tokens = 4096 if force_web_search else 1500
    # Try the strong model first; on failure (rate limit, transient,
    # context too big) fall back to a smaller/faster model that almost
    # always gets through. Only if BOTH fail do we apologise — never
    # again do we dump raw chunks at the user.
    _CANDIDATES = [
        ("llama-3.3-70b-versatile",  max_tokens),
        ("llama-3.1-8b-instant",     min(max_tokens, 2048)),
    ]
    raw_answer = None
    model_used = None
    last_err: Optional[Exception] = None
    for mdl, mt in _CANDIDATES:
        try:
            response = await asyncio.to_thread(
                groq_client.chat.completions.create,
                model=mdl,
                messages=messages,
                max_tokens=mt,
            )
            raw_answer = strip_markdown_wrapping(response.choices[0].message.content)
            model_used = f"groq:{mdl}"
            break
        except Exception as e:
            last_err = e
            logger.warning("Groq call to %s failed: %s", mdl, e)
            continue

    if raw_answer is None:
        # Final fallback — clean apology with practical next steps. We
        # NEVER dump retrieved chunks at the user; that confuses more
        # than it helps. The provenance still records what we tried.
        logger.error("All Groq attempts failed: %s", last_err)
        raw_answer = (
            "Sorry — I had trouble reaching the language model just now "
            "(this usually clears up in a few seconds). Please try the "
            "question again. If it keeps happening, reload the page or "
            "check the backend window for the underlying error."
        )
        model_used = "fallback:llm-unavailable"

    # The numbered References block is NOT appended to the answer text — the
    # right-hand panel + the collapsible "Sources" pill on the bubble already
    # render `payload["citations"]`. Inline `[n]` markers stay so they're
    # clickable. The meta-cite scrub strips phrases like "according to [1]"
    # / "from the context [1]" that the LLM occasionally emits despite the
    # system-prompt rules.
    cleaned_answer = _force_bracket_citations(
        strip_llm_disclaimer(scrub_meta_citation_chatter(raw_answer))
    )

    # If the LLM didn't actually USE any of the retrieved chunks (e.g. it
    # fell back to general knowledge with the [!info] callout), drop the
    # unused citations so the Sources pill / right-panel don't show
    # off-topic references the answer never relied on.
    used_indices = citations_mod.referenced_indices(cleaned_answer)
    if used_indices:
        bundle.citations = [c for c in bundle.citations if c.n in used_indices]
    else:
        bundle.citations = []

    final_answer = safety_mod.apply_disclaimer(cleaned_answer, risk.tier, risk.red_flag)

    prov = _make_provenance(
        routing=routing, risk=risk, bundle=bundle, model_used=model_used, pipeline="text",
    )
    prov["latency_ms"] = int((time.time() - t0) * 1000)
    prov["web_search_used"] = web_used
    prov["web_results_count"] = sum(1 for c in bundle.citations if getattr(c, "origin", "corpus") == "web")

    return {
        "answer": final_answer,
        "module_id": module.id,
        "risk_tier": risk.tier,
        "citations": [c.to_dict() for c in bundle.citations],
        "images": _image_payload(image_chunks),
        "provenance": prov,
    }


async def _vision_pipeline(
    *,
    query: str,
    vectorstore: Chroma,
    user_image_data: str,
    routing: RoutingDecision,
    risk: safety_mod.RiskAssessment,
    chat_history: Optional[List[Dict]],
    t0: float,
) -> Dict[str, Any]:
    """Per-specialist vision pipeline (delegated to vision.py).

    Pixtral draft -> Mistral-Large refinement with RAG context.
    """
    import vision as vision_mod  # local import to keep utils import-cheap

    module = get_module(routing.module_id)

    # Step 1 — visual draft using the specialist's `vision_focus`
    prelim_result = await vision_mod.describe_image(
        module_id=module.id,
        user_query=query,
        image_b64=user_image_data,
        chat_history=chat_history,
    )
    model_chain = list(prelim_result.model_chain)
    prelim = prelim_result.answer

    # Re-classify safety tier on the VISION OUTPUT — vision can reveal
    # red-flags the user query didn't mention (blood in milk, lameness).
    vision_risk = safety_mod.classify_risk(
        prelim, module_id=module.id, default_tier=risk.tier,
    )
    if vision_risk.tier == safety_mod.TIER_VET_URGENT and risk.tier != safety_mod.TIER_VET_URGENT:
        risk = vision_risk

    # Step 2 — retrieval (module-filtered) for grounding
    text_chunks, image_chunks = _retrieve(vectorstore, query, section=module.id, k=3)
    bundle = citations_mod.build_bundle(text_chunks)

    # Step 3 — refine with RAG context, only if quality_warning didn't fire
    if not prelim_result.quality_warning:
        ctx_block = "\n\n".join(
            f"[{c.n}] {d.page_content.strip()}"
            for c, d in zip(bundle.citations, bundle.docs)
        )
        refined = await vision_mod.refine_with_context(
            module_id=module.id, preliminary=prelim, context_block=ctx_block,
        )
        raw_answer = refined.answer
        model_chain.extend(refined.model_chain)
    else:
        raw_answer = prelim

    # Inline References block is intentionally NOT appended — see the text
    # branch comment above for rationale.
    cleaned_answer = _force_bracket_citations(
        strip_llm_disclaimer(scrub_meta_citation_chatter(raw_answer))
    )
    used_indices = citations_mod.referenced_indices(cleaned_answer)
    if used_indices:
        bundle.citations = [c for c in bundle.citations if c.n in used_indices]
    else:
        bundle.citations = []
    final_answer = safety_mod.apply_disclaimer(cleaned_answer, risk.tier, risk.red_flag)

    prov = _make_provenance(
        routing=routing, risk=risk, bundle=bundle,
        model_used=" -> ".join(model_chain), pipeline="vision",
    )
    prov["latency_ms"] = int((time.time() - t0) * 1000)
    prov["vision_quality_warning"] = prelim_result.quality_warning

    # Echo the user's normalised image back so the UI can re-render it
    images_payload = [{
        "image_content": vision_mod.normalise_image(user_image_data),
        "description": "User upload",
    }]
    images_payload.extend(_image_payload(image_chunks))

    return {
        "answer": final_answer,
        "module_id": module.id,
        "risk_tier": risk.tier,
        "citations": [c.to_dict() for c in bundle.citations],
        "images": images_payload,
        "provenance": prov,
    }


def _image_payload(image_chunks: list[Document]) -> list[dict]:
    out = []
    for d in image_chunks:
        meta = deserialize_metadata(d.metadata or {})
        out.append({
            "description": d.page_content,
            "image_content": meta.get("image_content"),
            "source": meta.get("source_file") or meta.get("filename"),
        })
    return out


# ---------------------------------------------------------------------------
# Legacy compatibility shim — keeps the OLD shape (answer, images)
# ---------------------------------------------------------------------------
async def process_query(
    query: str,
    vectorstore,
    user_image_data: Optional[str] = None,
    chat_history: Optional[List[Dict]] = None,
) -> Tuple[str, List[Dict]]:
    """Legacy wrapper. Returns just (answer, images) from the v2 payload."""
    payload = await process_query_v2(
        query, vectorstore,
        user_image_data=user_image_data,
        chat_history=chat_history,
    )
    return payload["answer"], payload["images"]


# ---------------------------------------------------------------------------
# Follow-up generation (kept here so old callers keep working)
# ---------------------------------------------------------------------------
async def generate_followup_questions(response_text: str, language: str = "english") -> List[str]:
    try:
        groq_client = Groq(api_key=Config.GROQ_API_KEY)
        lang = "Hindi" if (language or "").lower() == "hindi" else "English"
        prompt = (
            f"Based on this dairy-farming answer:\n\n{response_text}\n\n"
            f"Generate 3 short follow-up questions in {lang}, one per line, "
            "no numbering, no bullets."
        )
        resp = await asyncio.to_thread(
            groq_client.chat.completions.create,
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
        )
        lines = [
            l.strip().lstrip("-•*0123456789. ").strip()
            for l in resp.choices[0].message.content.split("\n")
            if l.strip()
        ]
        return [l for l in lines if l][:3]
    except Exception as e:
        logger.warning(f"follow-up generation failed: {e}")
        return ["Tell me more.", "What should I do next?", "How do I prevent this?"]


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
def get_collection_stats(vectorstore) -> Dict:
    try:
        return {
            "total_documents": vectorstore._collection.count(),
            "collection_name": vectorstore._collection.name,
        }
    except Exception:
        return {}


def load_embeddings():
    """Backward-compat alias used by callers that imported it from old utils."""
    return get_embedder()
