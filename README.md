# 📚 WIKIBOT — Ask anything, answered from Wikipedia

**A chatbot that answers questions using live Wikipedia articles, with clickable sources for every claim.**

🔗 **Live demo:** https://wikibot-f9pt.onrender.com
*(Free hosting: the first load may take ~1 minute while the server wakes up.)*

![WIKIBOT screenshot](docs/screenshot.png)

---

## ✨ Features
- 🔎 **Live Wikipedia search**: always up to date, nothing to download
- 🧠 **AI answers with citations**: every fact links to its source article
- 💬 **Chat memory**: understands follow-ups like *"When did he die?"*
- 🙅 **Honest by design**: says "I don't know" instead of making things up
- 🎨 **Modern UI**: animated aurora background, glass panels, mobile-friendly
- 🛡️ **Safe**: input validation, rate limiting, XSS protection
- 💸 **Zero cost**: free APIs and free hosting

## 🧩 How it works (RAG: Retrieval-Augmented Generation)
Instead of training a model on all of Wikipedia (which needs huge compute and goes out of date), WIKIBOT **looks up** the right articles for each question and lets an AI write the answer from them.

```mermaid
flowchart LR
    Q[User question] --> R{Follow-up?}
    R -- yes --> RW[AI rewrites query<br/>'he' → 'Alexander Graham Bell']
    R -- no --> S
    RW --> S[Search Wikipedia API]
    S --> F[Fetch top 3 articles]
    F --> C[Clean + split into passages]
    C --> B[Rank with BM25<br/>+ always include article intro]
    B --> L[LLM writes answer<br/>citing sources]
    L --> A[Answer + source cards]
```

1. **Retrieve:** search Wikipedia, download the top articles, cut off reference sections, and split them into ~900-character passages.
2. **Rank:** score passages with **BM25** (the classic search-engine algorithm, implemented from scratch), and always include the article's intro, where key facts like dates live.
3. **Generate:** send the best passages to an LLM with strict rules: use only these sources, cite them as [1], and admit when the answer isn't there.

## 🛠️ Tech stack
| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Retrieval | Wikipedia MediaWiki API, BM25 (from scratch) |
| AI | Groq API (`openai/gpt-oss-20b`), OpenAI-compatible format |
| Frontend | HTML, CSS, vanilla JavaScript (no frameworks) |
| Hosting | Render (free tier), GitHub for continuous deployment |

## 📁 Project structure
```
wikibot/
├── search_wiki.py   # Wikipedia API: search + fetch articles
├── retriever.py     # Cleaning, chunking, BM25 ranking
├── ask.py           # Prompt building + LLM calls
├── server.py        # FastAPI: /api/chat, rate limiting, serves website
├── static/          # index.html, style.css, app.js
└── requirements.txt
```

## 🚀 Run it locally
```bash
git clone https://github.com/Mahesh72072/wikibot.git
cd wikibot
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then add your free key from console.groq.com
uvicorn server:app --reload
```
Open http://127.0.0.1:8000

## 🐛 Challenges I solved
- **Follow-up questions failed:** "When did he die?" searched for the film *He Never Died*. → Added an AI query-rewriting step that uses the chat history.
- **Correct article, wrong passage:** BM25 missed Bell's death date because the intro says "(1847 – 1922)", not "death". → Always include the top article's intro, a hybrid of algorithm + knowledge of the data.
- **Book lists ranked highly:** "Further reading" sections repeat names. → Cut articles at References / External links headings.
- **AI invented citation numbers like [4]:** → Grouped passages by article, listed valid numbers in the prompt, and filtered invalid citations in the frontend (defence in depth).
- **Retired AI model / 403 from Wikipedia:** → Learned to read API error bodies; added a proper User-Agent as Wikimedia's policy requires.

## 📖 What I learned
- How RAG systems work, and why retrieval beats training for factual Q&A
- Implementing a search ranking algorithm (BM25) from scratch
- Prompt engineering for grounded, cited answers
- Building and validating REST APIs with FastAPI
- Frontend security (escaping HTML to prevent XSS)
- Git, GitHub, environment secrets, and deploying to the cloud

## 🔮 Future improvements
- Stream answers word-by-word
- Semantic search with embeddings, to match meaning and not just exact words
- Multilingual support (Hindi / Telugu Wikipedia)
- Article thumbnails on source cards

## 📜 Credits
Content from [Wikipedia](https://www.wikipedia.org), licensed under CC BY-SA 4.0. Every answer links to its sources.