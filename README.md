# 📚 WIKIBOT — Ask anything, answered from Wikipedia

**A chatbot that answers questions using live Wikipedia articles, with clickable sources for every claim.**

🔗 **Live demo:** https://wikibot-f9pt.onrender.com
*(Free hosting: the first load may take ~1 minute while the server wakes up.)*

![WIKIBOT screenshot](docs/screenshot.png)
![WIKIBOT follow-up example](docs/screenshot-2.png)

---

## ✨ Features
- 🔎 **Hybrid search**: BM25 keywords + semantic embeddings (`model2vec`) + an article-intro rule
- 🌐 **Live Wikipedia**: always up to date, nothing to download or store
- 🧠 **AI answers with citations**: every fact links to its source article
- 💬 **Chat memory**: understands follow-ups like *"When did he die?"*
- 🙅 **Honest by design**: says "I don't know" instead of making things up, and never invents numbers
- 🎨 **Modern UI**: animated aurora background, glass panels, mobile-friendly
- 🛡️ **Safe**: input validation, rate limiting, XSS protection, secrets kept out of the code
- 💸 **Zero cost**: free APIs, a free local embedding model, and free hosting

## 🧩 How it works (RAG: Retrieval-Augmented Generation)
Training a model on all of Wikipedia would need huge compute and would go out of date. Instead, WIKIBOT **looks up** the right articles for each question and lets an AI write the answer from them.

```mermaid
flowchart LR
    Q[User question] --> R{Follow-up?}
    R -- yes --> RW[AI rewrites query<br/>'he' → 'Alexander Graham Bell']
    R -- no --> S
    RW --> S[Search Wikipedia API]
    S --> F[Fetch top 3 articles]
    F --> C[Remove reference sections<br/>split into passages]
    C --> H[Hybrid ranking]
    H --> H1[Intro of top article]
    H --> H2[Best BM25 keyword match]
    H --> H3[Best embedding<br/>meaning matches]
    H1 & H2 & H3 --> L[LLM writes answer<br/>citing sources]
    L --> A[Answer + source cards]
```

1. **Retrieve:** search Wikipedia, download the top 3 articles, cut off *References / Further reading / External links*, and split the rest into ~900-character passages.
2. **Rank (hybrid):** pick 7 passages from three sources:
   - the **intro** of the top article, where key facts like dates live;
   - the best **BM25** keyword match (implemented from scratch), which is good for exact names and rare terms;
   - the best **semantic** matches, using cosine similarity of `model2vec` embeddings, which is good when the wording differs.
3. **Generate:** send the passages, grouped and numbered by article, to an LLM with strict rules: use only these sources, cite them as [1], quote numbers exactly as stated, and admit when the answer isn't there.

## 🛠️ Tech stack
| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Retrieval | Wikipedia MediaWiki API, BM25 (from scratch), `model2vec` embeddings (`potion-retrieval-32M`), NumPy |
| AI | Groq API (`openai/gpt-oss-20b`), OpenAI-compatible chat format |
| Frontend | HTML, CSS, vanilla JavaScript (no frameworks) |
| Hosting | Render (free tier) with continuous deployment from GitHub |

## 📁 Project structure
```
wikibot/
├── search_wiki.py    # Wikipedia API: search + fetch articles
├── retriever.py      # Cleaning, chunking, BM25, hybrid ranking
├── embeddings.py     # Semantic similarity with model2vec
├── ask.py            # Prompt building + LLM calls
├── server.py         # FastAPI: /api/chat, memory, rate limiting, serves website
├── static/           # index.html, style.css, app.js
├── list_models.py    # Utility: list models available for your API key
├── requirements.txt
└── .env.example      # Settings template (copy to .env)
```

## 🚀 Run it locally
```bash
git clone https://github.com/Mahesh72072/wikibot.git
cd wikibot
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
```
Add your free API key from [console.groq.com](https://console.groq.com) to `.env`, then:
```bash
uvicorn server:app --reload
```
Open http://127.0.0.1:8000. The first start downloads the embedding model (~125 MB) once.

## 🐛 Challenges I solved
- **Follow-up questions failed:** "When did he die?" searched for the film *He Never Died*. → Added an AI query-rewriting step that uses the chat history.
- **Correct article, wrong passage:** BM25 missed Bell's death date because the intro says "(1847 – 1922)", not "death". → Always include the top article's intro, combining the algorithm with knowledge of the data.
- **Book lists ranked highly:** "Further reading" sections repeat names many times. → Cut articles at References / External links headings.
- **AI invented citation numbers like [4]:** → Grouped passages by article, listed the valid numbers in the prompt, and filtered invalid citations in the frontend (defence in depth).
- **Wrong and then missing numbers:** asked how many survived the Titanic, the AI first answered "729" by subtracting mismatched figures (Wikipedia states 710). A prompt rule stopped it calculating, but then it said the figure wasn't available: the correct passage ranked **#56** under keyword search, because "rescued all of the 710 survivors" shares few words with "how many survived". → Compared BM25 vs embeddings on 7 test questions, then built hybrid retrieval. Now it answers **"710"**, cited correctly.
- **Deployment surprises:** a retired AI model returned 404, Wikipedia returned 403 without a proper User-Agent, and free Hugging Face hosting was restricted. → Learned to read API error bodies, followed Wikimedia's User-Agent policy, and moved hosting to Render.

## ⚠️ Known limitations
- Small LLMs can occasionally blur timelines or details when summarising. Every answer links to its sources so users can check.
- Only the top 3 articles per question are searched.
- The free hosting sleeps after 15 minutes without visitors, so the first request then takes ~1 minute.
- English Wikipedia only (for now).

## 📖 What I learned
- How RAG systems work, and why retrieval beats training for factual Q&A
- Implementing BM25 from scratch, and when embeddings work better
- Embeddings, cosine similarity and hybrid search
- Evaluating options with data before choosing, plus regression testing
- Prompt engineering for grounded, cited, honest answers
- Building and validating REST APIs with FastAPI
- Frontend security (escaping HTML to prevent XSS)
- Git, GitHub, environment secrets, and cloud deployment

## 🔮 Future improvements
- Stream answers word-by-word
- Search more articles and re-rank with a cross-encoder
- Multilingual support (Hindi / Telugu Wikipedia)
- Article thumbnails on source cards
- An automated test set of questions with expected answers, to catch regressions

## 📜 Credits
Content from [Wikipedia](https://www.wikipedia.org), licensed under CC BY-SA 4.0. Every answer links to its sources.