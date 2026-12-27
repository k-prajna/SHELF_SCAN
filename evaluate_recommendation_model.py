
import csv
import random
from collections import defaultdict
from math import sqrt

DATASET_FILE = "datasets/filtered_ratings.csv"

random.seed(42)

# Load ratings
user_ratings = defaultdict(list)

with open(DATASET_FILE, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        user_ratings[row["User-ID"]].append({
            "ISBN": row["ISBN"],
            "Rating": float(row["Rating"])
        })

# Split each user's ratings into training and testing data
train_data = defaultdict(dict)
test_data = defaultdict(list)

for user, ratings in user_ratings.items():
    ratings = ratings.copy()
    random.shuffle(ratings)

    if len(ratings) < 2:
        train_data[user] = {
            item["ISBN"]: item["Rating"] for item in ratings
        }
        continue

    test_count = max(1, int(len(ratings) * 0.2))
    test_count = min(test_count, len(ratings) - 1)

    test_data[user] = ratings[:test_count]

    for item in ratings[test_count:]:
        train_data[user][item["ISBN"]] = item["Rating"]

# Build book ratings from training data
book_ratings = defaultdict(list)

for user, ratings in train_data.items():
    for book, rating in ratings.items():
        book_ratings[book].append((user, rating))

# Calculate cosine similarity
def cosine_similarity(user1, user2):
    ratings1 = train_data[user1]
    ratings2 = train_data[user2]

    common = set(ratings1) & set(ratings2)

    if not common:
        return 0

    dot = sum(ratings1[b] * ratings2[b] for b in common)

    mag1 = sqrt(sum(ratings1[b] ** 2 for b in common))
    mag2 = sqrt(sum(ratings2[b] ** 2 for b in common))

    if mag1 == 0 or mag2 == 0:
        return 0

    return dot / (mag1 * mag2)

# Recommend books based on similar users
def recommend_books(target_user, top_n=10):
    similarities = []

    for other_user in train_data:
        if other_user == target_user:
            continue

        similarity = cosine_similarity(target_user, other_user)

        if similarity > 0:
            similarities.append((other_user, similarity))

    similarities.sort(key=lambda x: x[1], reverse=True)

    scores = defaultdict(float)
    weights = defaultdict(float)

    already_read = set(train_data[target_user])

    for similar_user, similarity in similarities[:20]:
        for book, rating in train_data[similar_user].items():
            if book not in already_read:
                scores[book] += similarity * rating
                weights[book] += similarity

    recommendations = []

    for book, score in scores.items():
        if weights[book] > 0:
            recommendations.append(
                (book, score / weights[book])
            )

    recommendations.sort(key=lambda x: x[1], reverse=True)

    return [book for book, score in recommendations[:top_n]]

# Evaluate recommendations
hits = 0
total_test_books = 0
users_evaluated = 0
precision_values = []
recall_values = []

for user, actual_items in test_data.items():
    recommendations = recommend_books(user, top_n=10)

    if not recommendations:
        continue

    actual_books = {item["ISBN"] for item in actual_items}
    recommended_books = set(recommendations)

    matched = actual_books & recommended_books

    hits += len(matched)
    total_test_books += len(actual_books)
    users_evaluated += 1

    precision_values.append(len(matched) / len(recommended_books))
    recall_values.append(len(matched) / len(actual_books))

precision = (
    sum(precision_values) / len(precision_values)
    if precision_values else 0
)

recall = (
    sum(recall_values) / len(recall_values)
    if recall_values else 0
)

f1 = (
    2 * precision * recall / (precision + recall)
    if precision + recall > 0 else 0
)

print("\n========== RECOMMENDATION EVALUATION ==========")
print("Total users:", len(user_ratings))
print("Users evaluated:", users_evaluated)
print("Training users:", len(train_data))
print("Test ratings:", total_test_books)
print("Successful recommendation matches:", hits)
print("Precision@10:", round(precision, 4))
print("Recall@10:", round(recall, 4))
print("F1 Score:", round(f1, 4))
print("================================================")
