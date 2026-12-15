import httpx

# The address of Wikipedia's API
API_URL = "https://en.wikipedia.org/w/api.php"

# Wikipedia blocks programs that don't say who they are.
# The User-Agent is our program's "name tag". It must contain a link.
HEADERS = {
    "User-Agent": "WikiBot/1.0 (https://github.com/Mahesh72072/wikibot; learning project)"
}


def search_wikipedia(query, limit=3):
    """Search Wikipedia and return a list of article titles."""
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "format": "json",
    }
    response = httpx.get(API_URL, params=params, headers=HEADERS, timeout=10)
    response.raise_for_status()          # stop with an error if Wikipedia said no
    data = response.json()               # turn the JSON text into a Python dictionary
    results = data["query"]["search"]    # dig into the dictionary to reach the results
    return [result["title"] for result in results]


def get_article(title):
    """Download the full plain text of one Wikipedia article."""
    params = {
        "action": "query",
        "prop": "extracts",   # "give me the article content"
        "explaintext": 1,     # plain text, not HTML
        "redirects": 1,       # follow redirects (e.g. "USA" -> "United States")
        "titles": title,
        "format": "json",
    }
    response = httpx.get(API_URL, params=params, headers=HEADERS, timeout=10)
    response.raise_for_status()
    pages = response.json()["query"]["pages"]
    page = next(iter(pages.values()))    # pages is {"12345": {...}}, so take the first value
    return page.get("extract", "")


# This part runs only when you run this file directly
if __name__ == "__main__":
    question = input("Ask WIKIBOT: ")

    titles = search_wikipedia(question)
    print("\nArticles found:", titles)

    if titles:
        text = get_article(titles[0])
        print(f"\n--- {titles[0]} ({len(text)} characters) ---\n")
        print(text[:800])   # show only the first 800 characters
    else:
        print("No articles found. Try different words.")