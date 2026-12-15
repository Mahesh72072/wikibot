import os
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

from retriever import retrieve

load_dotenv()
API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")

SYSTEM_PROMPT = """You are WIKIBOT, a friendly assistant that answers questions using ONLY the Wikipedia sources provided.
Rules:
- Base every fact on the sources. Cite them inline with plain square brackets like [1] or [2].
- Only use source numbers that appear in the sources list. Never invent a citation number.
- Never write URLs or links. Just use [1], [2] - the website adds the links.
- Wikipedia shows a person's birth and death dates in brackets after their name,
  e.g. "Alexander Graham Bell (March 3, 1847 – August 2, 1922)" means he died on August 2, 1922.
- Use numbers exactly as the sources state them. Do not calculate a number yourself
  if it is not stated. If sources give different figures, say that estimates vary.
- If the sources do not contain the answer, say so honestly.
- Start with a short direct answer, then add helpful detail."""


def call_llm(messages, max_tokens=2000):                       # NEW: reusable AI call
    """Send any list of messages to the AI and return its reply text."""
    response = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={
            "model": MODEL,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens,
        },
        timeout=60,
    )
    if response.is_error:
        print("AI provider says:", response.text)
    response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"] or ""
    return text.replace("【", "[").replace("】", "]").strip()   # NEW: 【1】 -> [1]


def number_sources(passages):                                  # NEW: one number per article
    """Give each ARTICLE one number, so passages from the same article share it."""
    numbers = {}
    for p in passages:
        if p["title"] not in numbers:
            numbers[p["title"]] = len(numbers) + 1
        p["n"] = numbers[p["title"]]
    return numbers          # e.g. {"History of the telephone": 1, "Telephone": 2}


def build_prompt(question, passages):
    """Group passages by article so each source number appears exactly once."""
    groups = {}
    for p in passages:
        group = groups.setdefault(p["n"], {"title": p["title"], "texts": []})
        group["texts"].append(p["text"])

    context = "\n\n".join(
        f"[{n}] {g['title']}\n" + "\n...\n".join(g["texts"])
        for n, g in sorted(groups.items())
    )
    return (f"Wikipedia sources:\n{context}\n\n"
            f"Question: {question}\n"
            f"(Valid citations: [1] to [{len(groups)}] only.)")


def ask_llm(question, passages, history=None):                 # CHANGED: accepts history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += (history or [])[-6:]     # earlier conversation (we'll use this in Step 5)
    messages.append({"role": "user", "content": build_prompt(question, passages)})
    return call_llm(messages)


def wiki_url(title):
    return "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))


if __name__ == "__main__":
    if not API_KEY:
        print("No API key found. Check your .env file.")
        raise SystemExit

    question = input("Ask WIKIBOT: ")
    passages = retrieve(question, top_k=5)

    if not passages:
        print("I couldn't find any Wikipedia article about that.")
        raise SystemExit

    numbers = number_sources(passages)                         # NEW
    answer = ask_llm(question, passages)
    print("\n" + answer)

    print("\nSources:")
    for title, n in numbers.items():                           # CHANGED: each article once
        print(f"  [{n}] {title} - {wiki_url(title)}")