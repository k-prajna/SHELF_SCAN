import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


MODEL_FILE = Path(__file__).resolve().parent / "data" / "recommendation_model.json"


def normalize_isbn(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"[^0-9Xx]", "", value).upper()


@lru_cache(maxsize=1)
def load_model() -> dict[str, Any]:
    with MODEL_FILE.open("r", encoding="utf-8") as file:
        model = json.load(file)

    required_keys = {
        "algorithm",
        "minimum_co_ratings",
        "similarity_shrinkage",
        "global_average_rating",
        "books",
        "neighbors",
    }
    if not isinstance(model, dict) or not required_keys.issubset(model):
        raise ValueError(f"Recommendation model has an invalid format: {MODEL_FILE}")
    if not isinstance(model["books"], list) or not isinstance(model["neighbors"], dict):
        raise ValueError(f"Recommendation model has invalid book data: {MODEL_FILE}")
    return model


def rank_personalized(
    seed_isbns: set[str],
    model: dict[str, Any],
    limit: int,
) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for seed_isbn in seed_isbns:
        for neighbor in model["neighbors"].get(seed_isbn, []):
            isbn = neighbor["isbn"]
            similarity = float(neighbor["similarity"])
            if isbn not in seed_isbns and similarity > 0:
                scores[isbn] = scores.get(isbn, 0.0) + similarity

    popularity = {
        item["isbn"]: float(item["popularity_score"])
        for item in model["books"]
    }
    return sorted(
        scores.items(),
        key=lambda item: (item[1], popularity.get(item[0], 0.0), item[0]),
        reverse=True,
    )[:limit]


def rank_popular(model: dict[str, Any], limit: int) -> list[str]:
    return [
        item["isbn"]
        for item in model["books"][:limit]
    ]
