import math
import re
from collections import Counter
from embeddings import semantic_scores
from search_wiki import search_wikipedia, get_article

# Filler words that carry no meaning for search
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "of", "in", "on",
    "at", "to", "for", "from", "by", "with", "about", "as", "and", "or", "but",
    "what", "which", "who", "whom", "when", "where", "why", "how", "do", "does",
    "did", "can", "could", "would", "should", "this", "that", "it", "its", "i",
    "me", "my", "you", "your", "tell", "explain", "please", "give", "some",
}


def tokenize(text):
    """'Who invented the Telephone?' -> ['invented', 'telephone']"""
    words = re.findall(r"[a-z0-9]+", text.lower())   # lowercase, keep only letters/digits
    return [w for w in words if w not in STOPWORDS]

# Sections at the end of articles that are just lists of books and links
END_SECTIONS = ["== See also ==", "== Notes ==", "== References ==", "== Sources ==",
                "== Bibliography ==", "== Further reading ==", "== External links =="]


def clean_article(text):
    """Cut the article at the first 'References'-type section."""
    cut = len(text)
    for heading in END_SECTIONS:
        position = text.find(heading)     # -1 means "not found"
        if position != -1:
            cut = min(cut, position)       # keep the earliest one
    return text[:cut]

def chunk_text(text, size=900):
    """Group paragraphs into passages of about `size` characters."""
    paragraphs = [p.strip() for p in text.split("\n") if len(p.strip()) > 40]
    chunks = []
    current = ""
    for p in paragraphs:
        if current and len(current) + len(p) > size:   # passage is full -> save it
            chunks.append(current)
            current = ""
        current = (current + "\n" + p).strip()
    if current:                                         # don't forget the last one
        chunks.append(current)
    return chunks


def bm25_scores(query, passages, k1=1.5, b=0.75):
    """Give every passage a relevance score for the query."""
    query_words = tokenize(query)
    docs = [tokenize(p) for p in passages]
    n = len(docs)
    avg_len = sum(len(d) for d in docs) / n
    # How many passages contain each word? (used for the "rare words matter more" rule)
    doc_freq = Counter(word for d in docs for word in set(d))

    scores = []
    for d in docs:
        tf = Counter(d)            # how often each word appears in this passage
        score = 0.0
        for word in query_words:
            if word not in tf:
                continue
            idf = math.log(1 + (n - doc_freq[word] + 0.5) / (doc_freq[word] + 0.5))
            freq = tf[word]
            length_fix = 1 - b + b * len(d) / avg_len
            score += idf * freq * (k1 + 1) / (freq + k1 * length_fix)
        scores.append(score)
    return scores


def retrieve(question, top_k=7):
    """Hybrid pipeline: keywords (BM25) + meaning (embeddings) + intro rule."""
    keywords = " ".join(tokenize(question)) or question
    titles = search_wikipedia(keywords)

    passages = []
    for title in titles:
        for i, chunk in enumerate(chunk_text(clean_article(get_article(title)))):
            passages.append({"title": title, "text": chunk, "position": i})

    if not passages:
        return []

    # Score every passage two ways
    keyword_scores = bm25_scores(question, [p["title"] + " " + p["text"] for p in passages])
    meaning_scores = semantic_scores(question, [p["text"] for p in passages])
    for p, kw, mean in zip(passages, keyword_scores, meaning_scores):
        p["bm25"] = kw
        p["meaning"] = float(mean)

    by_keywords = sorted(passages, key=lambda p: p["bm25"], reverse=True)
    by_meaning = sorted(passages, key=lambda p: p["meaning"], reverse=True)

    best = []

    def add(passage):
        if passage not in best:
            best.append(passage)

    # 1. The intro of the top article (key facts such as dates)
    for p in passages:
        if p["title"] == titles[0] and p["position"] == 0:
            add(p)
            break

    # 2. The best KEYWORD match (exact names and rare terms, e.g. "Hut 8")
    add(by_keywords[0])

    # 3. Fill the remaining places with the best MEANING matches
    for p in by_meaning:
        if len(best) >= top_k:
            break
        add(p)

    return best


if __name__ == "__main__":
    question = input("Ask WIKIBOT: ")
    print("Search keywords:", " ".join(tokenize(question)))

    results = retrieve(question)
    for i, p in enumerate(results, start=1):
        print(f"\n[{i}] {p['title']}  (keywords {p['bm25']:.2f} | meaning {p['meaning']:.2f})")
        print(p["text"][:300], "...")