import requests
import json
from datetime import datetime
import sys

sys.stdout.reconfigure(encoding="utf-8")

# -------------------------------
# CONFIG
# -------------------------------
NEWSDATA_API_KEY = "pub_06a2f01fbf0e458cb1ada19a5358cc51"
GNEWS_API_KEY = "17e7e2d7ce179e1ce65cae0b51856c37"
NEWSAPI_API_KEY = "bcfb0ab3dc464e09be1199110be92783"

OUTPUT_FILE = "stock_market_news.json"

# -------------------------------
# STOCK MARKET KEYWORDS (HARD FILTER)
# -------------------------------
MARKET_KEYWORDS = [
    "stock", "stocks", "share", "shares", "equity",
    "market", "markets",
    "nifty", "sensex", "banknifty",
    "nasdaq", "dow", "s&p",
    "earnings", "revenue", "profit", "loss",
    "ipo", "listing",
    "rbi", "interest rate", "inflation",
    "bond", "yield",
    "fii", "dii",
    "sebi",
    "dividend", "buyback",
    "valuation", "guidance",
    "q1", "q2", "q3", "q4"
]

# -------------------------------
# NORMALIZED SCHEMA
# -------------------------------
def normalize_article(
    title="",
    description="",
    source="",
    url="",
    published_at="",
    category="business",
    language="en",
    country="in"
):
    return {
        "title": title,
        "description": description,
        "source": source,
        "url": url,
        "published_at": published_at,
        "category": category,
        "language": language,
        "country": country
    }

# -------------------------------
# STOCK MARKET FILTER
# -------------------------------
def is_stock_market_news(article):
    text = f"{article['title']} {article['description']}".lower()
    return any(keyword in text for keyword in MARKET_KEYWORDS)

# -------------------------------
# FETCH FROM NEWSDATA.IO
# -------------------------------
def fetch_newsdata():
    url = "https://newsdata.io/api/1/market"

    params = {
        "apikey": NEWSDATA_API_KEY,
        "country": "in",
        "language": "en",
        # keyword-based filtering instead of category
        "q": "stock OR market OR nifty OR sensex OR earnings OR ipo"
    }

    response = requests.get(url, params=params, timeout=10)

    # SAFER than raise_for_status for APIs
    if response.status_code != 200:
        print("NewsData fetch failed:", response.status_code, response.text)
        return []

    data = response.json()
    articles = []

    for item in data.get("results", []):
        article = normalize_article(
            title=item.get("title", ""),
            description=item.get("description", ""),
            source=item.get("source_id", ""),
            url=item.get("link", ""),
            published_at=item.get("pubDate", ""),
            category="business",
            language=item.get("language", "en"),
            country=item.get("country", "in")
        )

        # HARD STOCK MARKET FILTER (already defined)
        if is_stock_market_news(article):
            articles.append(article)

    return articles

# -------------------------------
# FETCH FROM GNEWS.IO
# -------------------------------
def fetch_gnews(max_results=20):
    url = "https://gnews.io/api/v4/top-headlines"

    params = {
        "category": "business",
        "lang": "en",
        "country": "in",
        "max": max_results,
        "apikey": GNEWS_API_KEY
    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    articles = []

    for item in data.get("articles", []):
        article = normalize_article(
            title=item.get("title", ""),
            description=item.get("description", ""),
            source=item.get("source", {}).get("name", ""),
            url=item.get("url", ""),
            published_at=item.get("publishedAt", ""),
            category="business",
            language="en",
            country="in"
        )

        if is_stock_market_news(article):
            articles.append(article)

    return articles

# -------------------------------
# FETCH FROM NEWSAPI.ORG
# -------------------------------
def fetch_newsapi():
    if not NEWSAPI_API_KEY:
        return []

    url = (
        "https://newsapi.org/v2/top-headlines"
        f"?country=in&category=business&apiKey={NEWSAPI_API_KEY}"
    )

    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()

    articles = []

    for item in data.get("articles", []):
        article = normalize_article(
            title=item.get("title", ""),
            description=item.get("description", ""),
            source=item.get("source", {}).get("name", ""),
            url=item.get("url", ""),
            published_at=item.get("publishedAt", ""),
            category="business",
            language="en",
            country="in"
        )

        if is_stock_market_news(article):
            articles.append(article)

    return articles

# -------------------------------
# DEDUPLICATION
# -------------------------------
def deduplicate_articles(articles):
    seen_urls = set()
    unique = []

    for article in articles:
        if article["url"] and article["url"] not in seen_urls:
            seen_urls.add(article["url"])
            unique.append(article)

    return unique

# -------------------------------
# MAIN
# -------------------------------
def main():
    all_articles = []

    print("Fetching stock market news from NewsData.io...")
    all_articles.extend(fetch_newsdata())

    print("Fetching stock market news from GNews.io...")
    all_articles.extend(fetch_gnews())

    print("Fetching stock market news from NewsAPI.org...")
    all_articles.extend(fetch_newsapi())

    all_articles = deduplicate_articles(all_articles)

    output = {
        "fetched_at": datetime.utcnow().isoformat(),
        "total_articles": len(all_articles),
        "articles": all_articles
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=4)

    print(f"Saved {len(all_articles)} stock-market articles to {OUTPUT_FILE}")

# -------------------------------
if __name__ == "__main__":
    main()
