
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

# File paths
DATASET_FILE = Path("datasets/filtered_ratings.csv")
MODEL_DIR = Path("models")
MODEL_FILE = MODEL_DIR / "recommendation_model.json"

# Store ratings
user_ratings = defaultdict(dict)
book_ratings = defaultdict(list)

print("\n========== TRAINING RECOMMENDATION MODEL ==========")

# Load dataset
with open(DATASET_FILE, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        user = row["User-ID"]
        book = row["ISBN"]
        rating = float(row["Rating"])

        user_ratings[user][book] = rating
        book_ratings[book].append(rating)

print("Users loaded:", len(user_ratings))
print("Books loaded:", len(book_ratings))

# Calculate book popularity scores
book_scores = {}

for book, ratings in book_ratings.items():
    average_rating = sum(ratings) / len(ratings)
    rating_count = len(ratings)

    book_scores[book] = {
        "average_rating": round(average_rating, 3),
        "rating_count": rating_count
    }

# Calculate user similarity using cosine similarity
def cosine_similarity(user1, user2):
    ratings1 = user_ratings[user1]
    ratings2 = user_ratings[user2]

    common_books = set(ratings1) & set(ratings2)

    if not common_books:
        return 0.0

    dot_product = sum(
        ratings1[book] * ratings2[book]
        for book in common_books
    )

    magnitude1 = math.sqrt(sum(
        ratings1[book] ** 2 for book in common_books
    ))

    magnitude2 = math.sqrt(sum(
        ratings2[book] ** 2 for book in common_books
    ))

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)


# Save model data
MODEL_DIR.mkdir(parents=True, exist_ok=True)

model_data = {
    "algorithm": "User-Based Collaborative Filtering",
    "users": {
        user: ratings
        for user, ratings in user_ratings.items()
    },
    "books": book_scores
}

with open(MODEL_FILE, "w", encoding="utf-8") as file:
    json.dump(model_data, file)

print("\n========== MODEL TRAINING RESULTS ==========")
print("Algorithm: User-Based Collaborative Filtering")
print("Total users:", len(user_ratings))
print("Total books:", len(book_scores))
print("Similarity method: Cosine Similarity")
print("Model saved to:", MODEL_FILE)
print("Training completed successfully!")
print("============================================")
