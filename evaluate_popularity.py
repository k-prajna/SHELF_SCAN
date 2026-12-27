import csv
import random
from collections import defaultdict
from pathlib import Path
from time import perf_counter


DATASET = Path(__file__).resolve().parent / "datasets" / "filtered_ratings.csv"
RANDOM_SEED = 42
TOP_N = 10
PRIOR_RATING_COUNT = 5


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


def build_popularity_ranking(train):
    book_ratings = defaultdict(list)

    for ratings in train.values():
        for book, rating in ratings.items():
            book_ratings[book].append(rating)

    all_ratings = [
        rating
        for ratings in book_ratings.values()
        for rating in ratings
    ]
    global_mean = sum(all_ratings) / len(all_ratings)

    ranked_books = []
    for book, ratings in book_ratings.items():
        rating_count = len(ratings)
        average_rating = sum(ratings) / rating_count
        bayesian_average = (
            rating_count * average_rating
            + PRIOR_RATING_COUNT * global_mean
        ) / (rating_count + PRIOR_RATING_COUNT)
        ranked_books.append((book, bayesian_average))

    ranked_books.sort(key=lambda result: result[1], reverse=True)
    return [book for book, _ in ranked_books]


def recommend(user, train, ranked_books, top_n=TOP_N):
    already_rated = set(train[user])
    return [
        book
        for book in ranked_books
        if book not in already_rated
    ][:top_n]


def main():
    started_at = perf_counter()
    user_ratings = load_ratings()
    train, test = split_ratings(user_ratings)
    ranked_books = build_popularity_ranking(train)

    precision_scores = []
    recall_scores = []
    recommended_books = set()
    successful_matches = 0
    total_test_ratings = 0
    users_with_recommendations = 0

    for user, actual_ratings in test.items():
        recommendations = recommend(user, train, ranked_books)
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
        len(recommended_books) / len(ranked_books)
        if ranked_books else 0.0
    )
    elapsed_seconds = perf_counter() - started_at

    print("\n========== POPULARITY EVALUATION ==========")
    print("Algorithm: Bayesian average of rating count and average rating")
    print("Random seed:", RANDOM_SEED)
    print("Bayesian prior rating count:", PRIOR_RATING_COUNT)
    print("Total users:", len(user_ratings))
    print("Users evaluated:", len(test))
    print("Users receiving recommendations:", users_with_recommendations)
    print("Training books:", len(ranked_books))
    print("Test ratings:", total_test_ratings)
    print("Successful recommendation matches:", successful_matches)
    print(f"Precision@{TOP_N}: {precision:.4f}")
    print(f"Recall@{TOP_N}: {recall:.4f}")
    print(f"F1 Score: {f1:.4f}")
    print(
        "Catalog coverage:",
        f"{len(recommended_books)}/{len(ranked_books)} "
        f"({catalog_coverage:.2%})",
    )
    print(f"Evaluation time: {elapsed_seconds:.2f} seconds")
    print("===========================================")


if __name__ == "__main__":
    main()
