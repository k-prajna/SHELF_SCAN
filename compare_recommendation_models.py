from collections import defaultdict
from itertools import combinations
from math import sqrt
from time import perf_counter

from evaluate_item_based import (
    MIN_CO_RATINGS,
    SHRINKAGE,
    TOP_N,
    build_item_similarities,
    load_ratings,
    recommend as recommend_item_based,
    split_ratings,
)
from evaluate_popularity import (
    build_popularity_ranking,
    recommend as recommend_popularity,
)


USER_NEIGHBORS = 20


def build_user_similarities(train):
    pair_stats = {}

    for book_ratings in _ratings_by_book(train).values():
        for (user_a, rating_a), (user_b, rating_b) in combinations(
            book_ratings, 2
        ):
            pair = (user_a, user_b)
            stats = pair_stats.setdefault(pair, [0.0, 0.0, 0.0])
            stats[0] += rating_a * rating_b
            stats[1] += rating_a * rating_a
            stats[2] += rating_b * rating_b

    similarities = defaultdict(dict)

    for (user_a, user_b), (dot, square_a, square_b) in pair_stats.items():
        denominator = sqrt(square_a * square_b)
        if denominator == 0:
            continue

        similarity = dot / denominator
        if similarity > 0:
            similarities[user_a][user_b] = similarity
            similarities[user_b][user_a] = similarity

    return similarities


def _ratings_by_book(train):
    book_ratings = defaultdict(list)

    for user, ratings in train.items():
        for book, rating in ratings.items():
            book_ratings[book].append((user, rating))

    return book_ratings


def recommend_user_based(user, train, similarities, top_n=TOP_N):
    user_similarities = similarities.get(user, {})
    neighbors = [
        (other_user, user_similarities[other_user])
        for other_user in train
        if other_user in user_similarities
    ]
    neighbors.sort(key=lambda result: result[1], reverse=True)

    rated_books = train[user]
    scores = defaultdict(float)
    weights = defaultdict(float)

    for neighbor, similarity in neighbors[:USER_NEIGHBORS]:
        for book, rating in train[neighbor].items():
            if book in rated_books:
                continue

            scores[book] += similarity * rating
            weights[book] += similarity

    predictions = [
        (book, scores[book] / weights[book])
        for book in scores
        if weights[book] > 0
    ]
    predictions.sort(key=lambda result: result[1], reverse=True)
    return [book for book, _ in predictions[:top_n]]


def evaluate_model(name, build_model, recommend, train, test, catalog_size):
    started_at = perf_counter()
    model = build_model(train)
    precision_sum = 0.0
    recall_sum = 0.0
    users_with_recommendations = 0
    recommended_catalog = set()

    for user, actual_ratings in test.items():
        recommendations = recommend(user, train, model)
        actual_books = set(actual_ratings)
        hits = len(set(recommendations) & actual_books)
        precision_sum += hits / TOP_N
        recall_sum += hits / len(actual_books)

        if recommendations:
            users_with_recommendations += 1
            recommended_catalog.update(recommendations)

    users_evaluated = len(test)
    precision = precision_sum / users_evaluated if users_evaluated else 0.0
    recall = recall_sum / users_evaluated if users_evaluated else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )
    coverage = len(recommended_catalog) / catalog_size if catalog_size else 0.0
    elapsed_seconds = perf_counter() - started_at

    return {
        "name": name,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "coverage": coverage,
        "covered_books": len(recommended_catalog),
        "users_with_recommendations": users_with_recommendations,
        "seconds": elapsed_seconds,
    }


def _build_item_model(train):
    return build_item_similarities(train)


def _recommend_item(user, train, model):
    user_means, item_neighbors = model
    return recommend_item_based(user, train, user_means, item_neighbors)


def _build_popularity_model(train):
    return build_popularity_ranking(train)


def _recommend_popularity(user, train, model):
    return recommend_popularity(user, train, model)


def _recommend_user(user, train, model):
    return recommend_user_based(user, train, model)


def main():
    user_ratings = load_ratings()
    train, test = split_ratings(user_ratings)
    catalog_size = len({book for ratings in train.values() for book in ratings})
    test_rating_count = sum(len(ratings) for ratings in test.values())

    results = [
        evaluate_model(
            "User-based CF",
            build_user_similarities,
            _recommend_user,
            train,
            test,
            catalog_size,
        ),
        evaluate_model(
            "Item-based CF",
            _build_item_model,
            _recommend_item,
            train,
            test,
            catalog_size,
        ),
        evaluate_model(
            "Popularity",
            _build_popularity_model,
            _recommend_popularity,
            train,
            test,
            catalog_size,
        ),
    ]

    print("\n========== MODEL COMPARISON ==========")
    print("Random seed:", 42)
    print("Users:", len(user_ratings))
    print("Test ratings:", test_rating_count)
    print("Training catalog:", catalog_size)
    print(
        "Item-based settings:",
        f"minimum co-ratings={MIN_CO_RATINGS}, shrinkage={SHRINKAGE}",
    )
    print(
        "Metrics use all test users; Precision@10 is hits/10, "
        "recall is hits/test items, and coverage is unique recommended "
        "training-catalog books/catalog size."
    )
    print("Execution time excludes shared loading and train/test splitting.")
    print()
    print(
        f"{'Model':<18} {'Precision@10':>13} {'Recall@10':>11} "
        f"{'F1':>9} {'Coverage':>10} {'Seconds':>10}"
    )
    print("-" * 76)

    for result in results:
        print(
            f"{result['name']:<18} "
            f"{result['precision']:>13.4f} "
            f"{result['recall']:>11.4f} "
            f"{result['f1']:>9.4f} "
            f"{result['coverage']:>9.2%} "
            f"{result['seconds']:>9.2f}"
        )

    print("\nUsers receiving recommendations:")
    for result in results:
        print(
            f"  {result['name']}: "
            f"{result['users_with_recommendations']}/{len(test)}"
        )

    best = max(results, key=lambda result: result["f1"])
    print(
        "\nHighest F1@10 on this split:",
        f"{best['name']} ({best['f1']:.4f})",
    )
    print("This result is limited to this random holdout and dataset.")
    print("======================================")


if __name__ == "__main__":
    main()
