import csv
import json
from collections import defaultdict
from pathlib import Path

from evaluate_item_based import (
    DATASET,
    MIN_CO_RATINGS,
    SHRINKAGE,
    build_item_similarities,
    load_ratings,
)


MODEL_FILE = Path(__file__).resolve().parent / "backend" / "data" / "recommendation_model.json"
PRIOR_RATING_COUNT = 5


def main():
    ratings = load_ratings()
    _, item_neighbors = build_item_similarities(ratings)

    book_ratings = defaultdict(list)
    with DATASET.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            isbn = row["ISBN"].strip()
            book_ratings[isbn].append(float(row["Rating"]))

    all_ratings = [
        rating
        for ratings_for_book in book_ratings.values()
        for rating in ratings_for_book
    ]
    global_mean = sum(all_ratings) / len(all_ratings)

    popular_books = []
    for isbn, book_values in book_ratings.items():
        count = len(book_values)
        average = sum(book_values) / count
        bayesian_average = (
            count * average + PRIOR_RATING_COUNT * global_mean
        ) / (count + PRIOR_RATING_COUNT)
        popular_books.append({
            "isbn": isbn,
            "average_rating": round(average, 6),
            "rating_count": count,
            "popularity_score": round(bayesian_average, 8),
        })
    popular_books.sort(
        key=lambda item: (
            item["popularity_score"],
            item["rating_count"],
            item["isbn"],
        ),
        reverse=True,
    )

    model = {
        "algorithm": "Adjusted-cosine item-based collaborative filtering",
        "source": "datasets/filtered_ratings.csv",
        "minimum_co_ratings": MIN_CO_RATINGS,
        "similarity_shrinkage": SHRINKAGE,
        "popularity_prior_rating_count": PRIOR_RATING_COUNT,
        "global_average_rating": round(global_mean, 8),
        "books": popular_books,
        "neighbors": {
            isbn: [
                {"isbn": neighbor, "similarity": round(similarity, 8)}
                for neighbor, similarity in sorted(
                    neighbors,
                    key=lambda pair: pair[1],
                    reverse=True,
                )
            ]
            for isbn, neighbors in item_neighbors.items()
        },
    }

    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    MODEL_FILE.write_text(
        json.dumps(model, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print("Model:", MODEL_FILE)
    print("Source ratings:", len(all_ratings))
    print("Books:", len(popular_books))
    print("Books with item neighbors:", len(item_neighbors))
    print("Stored item similarities:", sum(map(len, item_neighbors.values())))
    print("Global average rating:", round(global_mean, 4))
    print("Model size:", MODEL_FILE.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
