import csv
import random
from collections import defaultdict
from itertools import combinations
from math import sqrt
from pathlib import Path
from time import perf_counter


DATASET = Path(__file__).resolve().parent / "datasets" / "filtered_ratings.csv"
RANDOM_SEED = 42
TOP_N = 10
MIN_CO_RATINGS = 2
SHRINKAGE = 5


def load_ratings():
    user_ratings = defaultdict(dict)

    with DATASET.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            user = row["User-ID"]
            book = row["ISBN"]
            user_ratings[user][book] = float(row["Rating"])

    return user_ratings


def split_ratings(user_ratings):
    rng = random.Random(RANDOM_SEED)
    train = defaultdict(dict)
    test = defaultdict(dict)

    for user, ratings in user_ratings.items():
        items = list(ratings.items())
        rng.shuffle(items)

        if len(items) < 2:
            train[user] = dict(items)
            continue

        test_count = max(1, int(len(items) * 0.2))
        test_count = min(test_count, len(items) - 1)
        test[user] = dict(items[:test_count])
        train[user] = dict(items[test_count:])

    return train, test


def build_item_similarities(
    train,
    min_co_ratings=MIN_CO_RATINGS,
    shrinkage=SHRINKAGE,
):
    user_means = {}
    pair_stats = {}

    for user, ratings in train.items():
        if not ratings:
            continue

        mean_rating = sum(ratings.values()) / len(ratings)
        user_means[user] = mean_rating
        centered_ratings = [
            (book, rating - mean_rating)
            for book, rating in ratings.items()
        ]

        for (book_a, centered_a), (book_b, centered_b) in combinations(
            centered_ratings, 2
        ):
            pair = (book_a, book_b)
            stats = pair_stats.setdefault(pair, [0.0, 0.0, 0.0, 0])
            stats[0] += centered_a * centered_b
            stats[1] += centered_a * centered_a
            stats[2] += centered_b * centered_b
            stats[3] += 1

    item_neighbors = defaultdict(list)

    for (book_a, book_b), (dot, square_a, square_b, co_rating_count) in pair_stats.items():
        if co_rating_count < min_co_ratings:
            continue

        denominator = sqrt(square_a * square_b)
        if denominator == 0:
            continue

        cosine = dot / denominator
        shrunk_similarity = cosine * co_rating_count / (
            co_rating_count + shrinkage
        )
        item_neighbors[book_a].append((book_b, shrunk_similarity))
        item_neighbors[book_b].append((book_a, shrunk_similarity))

    return user_means, item_neighbors


def recommend(user, train, user_means, item_neighbors, top_n=TOP_N):
    rated_books = train[user]
    user_mean = user_means.get(user, 0.0)
    weighted_deviations = defaultdict(float)
    similarity_weights = defaultdict(float)

    for rated_book, rating in rated_books.items():
        for candidate, similarity in item_neighbors.get(rated_book, ()):
            if candidate in rated_books or similarity <= 0:
                continue

            weighted_deviations[candidate] += similarity * (rating - user_mean)
            similarity_weights[candidate] += similarity

    predictions = [
        (
            book,
            user_mean + weighted_deviations[book] / similarity_weights[book],
        )
        for book in weighted_deviations
        if similarity_weights[book] > 0
    ]
    predictions.sort(key=lambda result: result[1], reverse=True)

    return [book for book, _ in predictions[:top_n]]


def main():
    started_at = perf_counter()
    user_ratings = load_ratings()
    train, test = split_ratings(user_ratings)
    user_means, item_neighbors = build_item_similarities(train)
    training_books = {book for ratings in train.values() for book in ratings}

    precision_scores = []
    recall_scores = []
    recommended_books = set()
    successful_matches = 0
    total_test_ratings = 0
    users_with_recommendations = 0

    for user, actual_ratings in test.items():
        recommendations = recommend(user, train, user_means, item_neighbors)
        actual_books = set(actual_ratings)
        hits = len(set(recommendations) & actual_books)

        successful_matches += hits
        total_test_ratings += len(actual_books)
        precision_scores.append(hits / TOP_N)
        recall_scores.append(hits / len(actual_books))

        if recommendations:
            users_with_recommendations += 1
            recommended_books.update(recommendations)

    precision = (
        sum(precision_scores) / len(precision_scores)
        if precision_scores else 0.0
    )
    recall = (
        sum(recall_scores) / len(recall_scores)
        if recall_scores else 0.0
    )
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )
    catalog_coverage = (
        len(recommended_books) / len(training_books)
        if training_books else 0.0
    )
    elapsed_seconds = perf_counter() - started_at

    print("\n========== ITEM-BASED EVALUATION ==========")
    print("Algorithm: Adjusted cosine item-based collaborative filtering")
    print("Random seed:", RANDOM_SEED)
    print("Minimum co-ratings:", MIN_CO_RATINGS)
    print("Similarity shrinkage:", SHRINKAGE)
    print("Total users:", len(user_ratings))
    print("Users evaluated:", len(test))
    print("Users receiving recommendations:", users_with_recommendations)
    print("Training books:", len(training_books))
    print("Test ratings:", total_test_ratings)
    print("Successful recommendation matches:", successful_matches)
    print(f"Precision@{TOP_N}: {precision:.4f}")
    print(f"Recall@{TOP_N}: {recall:.4f}")
    print(f"F1 Score: {f1:.4f}")
    print(
        "Catalog coverage:",
        f"{len(recommended_books)}/{len(training_books)} "
        f"({catalog_coverage:.2%})",
    )
    print(f"Evaluation time: {elapsed_seconds:.2f} seconds")
    print("===========================================")


if __name__ == "__main__":
    main()
