"""Theme and sentiment classification and weekly reports."""
from __future__ import annotations

import csv
import re
from pathlib import Path
from collections import defaultdict

THEMES = (
    "late_delivery", "cold_food", "wrong_item",
    "rude_staff", "price", "app_issue", "other"
)
SENTIMENTS = ("positive", "negative", "neutral")
DATA = Path(__file__).resolve().parents[1] / "data" / "reviews.csv"


def load_reviews(path: str | Path = DATA) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


KEYWORDS = {
    "late_delivery": [
        "late", "delay", "delayed", "waiting", "waited",
        "hour late", "minutes late", "not arrived", "never came",
        "delivery time", "took forever"
    ],
    "cold_food": [
        "cold food", "food was cold", "ice cold", "stone cold",
        "cold meal", "gone cold", "not hot", "lukewarm"
    ],
    "wrong_item": [
        "wrong item", "wrong order", "missing item", "missing food",
        "not what i ordered", "incorrect order", "forgot my",
        "missing from", "received the wrong"
    ],
    "rude_staff": [
        "rude", "impolite", "shouted", "yelled", "unprofessional",
        "bad behaviour", "bad behavior", "staff attitude",
        "driver was rude", "rider was rude"
    ],
    "price": [
        "overpriced", "too expensive", "price", "costly",
        "charged extra", "extra charge", "refund", "not worth",
        "hidden charge", "expensive"
    ],
    "app_issue": [
        "app crashed", "app crash", "app issue", "app not",
        "payment failed", "payment error", "unable to pay",
        "login problem", "login issue", "website crashed",
        "could not place", "can't place"
    ],
}


def _theme(text: str) -> str:
    s = text.lower()
    positions = []

    for theme, words in KEYWORDS.items():
        for word in words:
            match = re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", s)
            if match:
                positions.append((match.start(), theme))
    if not positions:
        return "other"

    positions.sort(key=lambda x: x[0])
    return positions[0][1]


def _sentiment(text: str) -> str:
    s = text.lower()

    # Sarcastic praise with a complaint is negative.
    sarcasm = (
        r"\b(great|wonderful|amazing|excellent|fantastic)\b.*"
        r"\b(late|cold|wrong|rude|missing|crash|failed|wait)\b"
    )
    if re.search(sarcasm, s):
        return "negative"

    negative = [
        "bad", "terrible", "awful", "worst", "rude", "late",
        "cold", "wrong", "missing", "expensive", "overpriced",
        "failed", "crashed", "disappointed", "unhappy", "never",
        "poor", "broken", "dirty", "waste", "not working","shouted","shout","yelled"
    ]
    positive = [
        "good", "great", "excellent", "amazing", "love",
        "loved", "delicious", "fresh", "perfect", "fast",
        "friendly", "wonderful", " tasty", "awesome", "thank"
    ]

    neg_count = sum(1 for word in negative if word in s)
    pos_count = sum(1 for word in positive if word in s)

    if neg_count > pos_count:
        return "negative"
    if pos_count > neg_count:
        return "positive"
    return "neutral"


def classify(texts: list[str]) -> list[dict]:
    results = []
    for text in texts:
        text = str(text or "")
        results.append({
            "theme": _theme(text),
            "sentiment": _sentiment(text)
        })
    return results


def weekly_report(reviews: list[dict], week_start: str) -> list[dict]:
    from datetime import date, timedelta

    start = date.fromisoformat(week_start)
    end = start + timedelta(days=6)

    counts = defaultdict(int)
    examples = {}

    for index, review in enumerate(reviews):
        review_date = date.fromisoformat(review["date"])
        if not start <= review_date <= end:
            continue

        theme = review.get("theme", "")
        sentiment = review.get("sentiment", "")

        if not theme or not sentiment:
            prediction = classify([review.get("text", "")])[0]
            theme = theme or prediction["theme"]
            sentiment = sentiment or prediction["sentiment"]

        if sentiment != "negative" or theme == "other":
            continue

        counts[theme] += 1
        key = (review_date, index)

        if theme not in examples or key < examples[theme][0]:
            examples[theme] = (key, review.get("text", ""))

    ranked = sorted(counts, key=lambda t: (-counts[t], t))[:3]

    return [
        {
            "theme": theme,
            "count": counts[theme],
            "example": examples[theme][1]
        }
        for theme in ranked
    ]