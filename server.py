import time
from collections import defaultdict, deque

from fastapi import Request
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ask import ask_llm, call_llm, number_sources, wiki_url
from retriever import retrieve

from pathlib import Path

from fastapi.staticfiles import StaticFiles

app = FastAPI(title="WIKIBOT")


# ---------- What a valid request looks like (Pydantic checks this for us) ----------
class Turn(BaseModel):
    role: Literal["user", "assistant"]          # only these two values are allowed
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)              # no empty or huge questions
    history: list[Turn] = Field(default_factory=list, max_length=20)  # earlier conversation


# ---------- Memory: rewrite follow-up questions ----------
def rewrite_query(question, history):
    """Turn 'When did he die?' into something like 'Alexander Graham Bell death'."""
    conversation = "\n".join(f"{t['role']}: {t['content'][:300]}" for t in history[-4:])
    prompt = (
        f"Conversation so far:\n{conversation}\n\n"
        f"New question: {question}\n\n"
        "Rewrite the new question as a short Wikipedia search query (max 6 words), "
        "replacing words like he/she/it/they with the actual names. Reply with the query only."
    )
    query = call_llm([{"role": "user", "content": prompt}], max_tokens=500)
    lines = query.strip().strip('"').splitlines()
    return lines[0] if lines else question

# ---------- Rate limiting: max 15 questions per minute per visitor ----------
RATE_LIMIT = 15
WINDOW_SECONDS = 60
recent_requests = defaultdict(deque)   # ip -> times of that visitor's recent questions


def check_rate_limit(request: Request):
    # On Hugging Face, the visitor's real IP is in the X-Forwarded-For header
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")

    now = time.time()
    times = recent_requests[ip]
    while times and now - times[0] > WINDOW_SECONDS:   # forget requests older than 60s
        times.popleft()
    if len(times) >= RATE_LIMIT:
        raise HTTPException(429, "Too many questions. Please wait a minute.")
    times.append(now)

# ---------- Endpoints ----------
@app.get("/api/health")
def health():
    """A quick 'are you alive?' check. The website will use this."""
    return {"ok": True}


@app.post("/api/chat")
def chat(req: ChatRequest, request: Request):
    check_rate_limit(request)
    history = [turn.model_dump() for turn in req.history]   # Pydantic objects -> dictionaries

    # 1. Memory: rewrite follow-ups (only if there IS a history)
    search_query = req.message
    if history:
        try:
            search_query = rewrite_query(req.message, history)
        except Exception:
            search_query = req.message       # if rewriting fails, just use the question

    # 2. Retrieve
    try:
        passages = retrieve(search_query, top_k=7)
    except Exception:
        raise HTTPException(502, "Couldn't reach Wikipedia. Please try again.")

    if not passages:
        return {"answer": "I couldn't find any Wikipedia article about that. Try rephrasing.",
                "sources": [], "search_query": search_query}

    # 3. Augment + Generate
    numbers = number_sources(passages)
    print("SEARCH:", search_query, "| PASSAGES:", [(p["title"], p["position"]) for p in passages])
    try:
        answer = ask_llm(req.message, passages, history)
    except Exception:
        raise HTTPException(502, "The AI model is busy right now. Please try again.")

    sources = [{"n": n, "title": title, "url": wiki_url(title)} for title, n in numbers.items()]
    return {"answer": answer, "sources": sources, "search_query": search_query}

# Serve the website (static/index.html, style.css, app.js) at the home page "/".
# This MUST be the last line: "/" matches everything, so the /api routes above must be registered first.
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")