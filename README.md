# Lactara — Dairy Supply Chain AI Assistant

**Developed by:** Divyesh V. Jawkhede, B.Tech (Agricultural & Food Engineering), IIT Kharagpur
**Under the supervision of:** Prof. Brijesh Kumar Panda, Department of Agricultural & Food Engineering, IIT Kharagpur
**Project type:** B.Tech Final Year Project | Jan 2026 – May 2026

---

## What is Lactara?

Lactara is an AI-powered chatbot built specifically for the dairy industry in India. It helps farmers, veterinarians, dairy plant workers, and researchers get accurate, science-backed answers about everything related to the dairy supply chain — from taking care of cows to packaging milk for the market.

Unlike a general AI chatbot like ChatGPT, Lactara only answers dairy-related questions. It does this by searching through a database of 1,001 scientific documents and extension publications, and it always tells you where it got the information from. If it does not have enough information to answer confidently, it refuses to guess — this is to prevent wrong advice that could harm animals or people.

---

## How Can a Farmer Use This?

A farmer can open Lactara on a browser (no installation needed) and ask questions like:
- *"My cow is producing less milk than usual — what could be the reason?"*
- *"How much fodder should I give to a 400 kg HF cow?"*
- *"What is the safe temperature to store milk before collection?"*
- *"My cow has blood in the milk — what should I do?"*

Lactara will reply with a clear, detailed answer with references from government publications and research papers. If the question involves an animal health emergency (like blood in milk or a difficult calving), Lactara immediately warns the farmer to **contact a veterinarian** before giving any other answer. The bot also supports Hindi, so farmers can ask questions in Hindi and get replies in Hindi.

---

## Nine Specialist Modules

Lactara is divided into 9 specialist areas. When you ask a question, it automatically figures out which area it belongs to and routes it to the right expert module:

| Module | Topic |
|--------|-------|
| A | Farm & Animal Management (breeds, housing, disease, calf care) |
| B | Feed, Nutrition & Fodder (ration balancing, silage, minerals) |
| C | Milk Production & Hygiene (teat care, SCC, clean milk) |
| D | Milk Collection, Cold Chain & Logistics (BMC, 4°C rule, transit) |
| E | Dairy Processing & Engineering (pasteurisation, homogenisation, CIP) |
| F | Quality Testing & Food Safety (adulteration, FSSAI standards, HACCP) |
| G | Packaging, Distribution & Retail (shelf life, labelling, aseptic packs) |
| H | Sustainability & By-products (biogas from manure, whey utilisation) |
| I | Research & General Dairy Science |

---

## How It Works (Technical Architecture)

When a user sends a question, the following steps happen automatically:

1. **Chitchat detection** — greetings like "hi" get a quick reply without using the full system.
2. **Safety check** — the question is scanned for emergency red-flag words. Animal health emergencies get an immediate vet warning.
3. **Module routing** — the question is matched to one of the 9 modules using AI embeddings (bge-large, 1024-dimensional) and keyword matching.
4. **Follow-up rewrite** — if the user says "tell me more", the system rewrites it as a self-contained question using chat history.
5. **Hybrid retrieval** — three retrieval methods run in parallel:
   - Dense vector search (ChromaDB, 1,001 chunks)
   - BM25 lexical search (for exact terms like FSSAI codes, breed names)
   - Cross-encoder reranking (to pick the best chunks from both)
6. **Agentic web search** — if the database does not have a strong enough answer, the system searches live government and research websites (FSSAI, NDDB, FAO, PubMed) automatically.
7. **LLM answer generation** — Groq's llama-3.3-70b model writes the answer using the retrieved chunks. It falls back to a smaller model if needed.
8. **Citation pruning & post-processing** — only sources actually used in the answer are shown. Fake or hallucinated citations are removed automatically.
9. **Safety disclaimer** — a calibrated footer is added based on the risk level of the question.

---

## Six Built-in Calculators

| Calculator | What it does |
|------------|--------------|
| Feed Ration | Calculates daily dry matter, protein, and energy needs for a cow |
| Pasteurisation Equivalence | D-value and log-reduction maths for heat treatment |
| SCC Severity | Maps somatic cell count to mastitis risk level |
| Cold Chain Risk | Estimates microbial growth based on temperature and time |
| Adulteration Test Selector | Recommends the right test based on suspected adulterant |
| CIP Cycle Planner | Generates a 5-step clean-in-place sequence |

---

## Quick Setup

```bash
# 1. Copy environment file and add your API keys
cp .env.example .env

# 2. Install Python dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 3. Start everything (Windows one-click)
start-dairybot.bat
```

You need free API keys from: [Groq](https://console.groq.com) · [Mistral](https://console.mistral.ai) · [Tavily](https://tavily.com)

---

## Tech Stack

**Backend:** Python · FastAPI · LangChain · ChromaDB · Groq (llama-3.3-70b) · Mistral (Pixtral-12b, Mistral-Large) · Tavily
**Frontend:** React 19 · Vite · Tailwind CSS 4
**Retrieval:** BAAI/bge-large-en-v1.5 embeddings · BM25 (rank-bm25) · Cross-encoder reranking · Reciprocal Rank Fusion

---

*Lactara is a decision-support tool. It does not replace a registered veterinarian or certified agronomist.*
