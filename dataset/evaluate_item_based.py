
import csv
import random
from collections import defaultdict
from math import sqrt

random.seed(42)

DATASET = "datasets/filtered_ratings.csv"

user_ratings = defaultdict(dict)
book_users = defaultdict(dict)

# Load ratings
with open(DATASET, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        user = row["User-ID"]
        book = row["ISBN"]
        rating = float(row["Rating"])

        user_ratings[user][book] = rating

# Split ratings into training and testing
train = defaultdict(dict)
test = defaultdict(dict)

for user, ratings in user_ratings.items():
    items = list(ratings.items())
    random.shuffle(items)

    if len(items) < 2:
        train[user] = dict(items)
        continue

    test_count = max(1, int(len(items) * 0.2))
    test_count = min(test_count, len(items) - 1)

    test[user] = dict(items[:test_count])
    train[user] = dict(items[test_count:])

# Build book-user ratings
for user, ratings in train.items():
    for book, rating in ratings.items():
        book_users[book][user] = rating

# Calculate similarity between books
def similarity(book1, book2):
    common_users = set(book_users[book1]) & set(book_users[book2])

    if not common_users:
        return 0

    dot = sum(
        book_users[book1][u] * book_users[book2][u]
        for u in common_users
    )

    mag1 = sqrt(sum(book_users[book1][u] ** 2 for u in common_users))
    mag2 = sqrt(sum(book_users[book2][u] ** 2 for u in common_users))

    if mag1 == 0 or mag2 == 0:
        return 0

    return dot / (mag1 * mag2)

# Generate recommendations
def recommend(user, top_n=10):
    scores = defaultdict(float)
    weights = defaultdict(float)

    rated_books = train[user]

    for rated_book, rating in rated_books.items():
        for candidate in book_users:
            if candidate in rated_books:
                continue

            sim = similarity(rated_book, candidate)

            if sim > 0:
                scores[candidate] += sim * rating
                weights[candidate] += sim

    results = []

    for book, score in scores.items():
        if weights[book] > 0:
            results.append((book, score / weights[book]))

    results.sort(key=lambda x: x[1], reverse=True)

    return [book for book, score in results[:top_n]]

# Evaluate
hits = 0
total_test = 0
precision_values = []
recall_values = []
evaluated_users = 0

for user, actual in test.items():
    recommendations = recommend(user)

    if not recommendations:
        continue

    actual_books = set(actual)
    recommended = set(recommendations)

    matched = actual_books & recommended

    hits += len(matched)
    total_test += len(actual_books)
    evaluated_users += 1

    precision_values.append(len(matched) / len(recommended))
    recall_values.append(len(matched) / len(actual_books))

precision = sum(precision_values) / len(precision_values) if precision_values else 0
recall = sum(recall_values) / len(recall_values) if recall_values else 0

f1 = (
    2 * precision * recall / (precision + recall)
    if precision + recall else 0
)

print("\n========== ITEM-BASED EVALUATION ==========")
print("Total users:", len(user_ratings))
print("Users evaluated:", evaluated_users)
print("Test ratings:", total_test)
print("Successful matches:", hits)
print("Precision@10:", round(precision, 4))
print("Recall@10:", round(recall, 4))
print("F1 Score:", round(f1, 4))
print("===========================================")
