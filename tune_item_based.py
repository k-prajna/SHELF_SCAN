from time import perf_counter

from evaluate_item_based import (
    TOP_N,
    build_item_similarities,
    load_ratings,
    recommend,
    split_ratings,
)


MIN_CO_RATINGS_VALUES = (1, 2, 3, 5)
SHRINKAGE_VALUES = (0, 5, 10, 20)


def evaluate(train, validation, min_co_ratings, shrinkage):
    user_means, item_neighbors = build_item_similarities(
        train,
        min_co_ratings=min_co_ratings,
        shrinkage=shrinkage,
    )
    precision_sum = 0.0
    recall_sum = 0.0
    recommended_catalog = set()

    for user, actual_ratings in validation.items():
        recommendations = recommend(
            user,
            train,
            user_means,
            item_neighbors,
            top_n=TOP_N,
        )
        actual_books = set(actual_ratings)
        hits = len(set(recommendations) & actual_books)
        precision_sum += hits / TOP_N
        recall_sum += hits / len(actual_books)
        recommended_catalog.update(recommendations)

    users = len(validation)
    precision = precision_sum / users if users else 0.0
    recall = recall_sum / users if users else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )
    catalog = {book for ratings in train.values() for book in ratings}
    coverage = len(recommended_catalog) / len(catalog) if catalog else 0.0

    return {
        "min_co_ratings": min_co_ratings,
        "shrinkage": shrinkage,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "coverage": coverage,
        "books_recommended": len(recommended_catalog),
    }


def main():
    ratings = load_ratings()
    outer_train, _ = split_ratings(ratings)
    inner_train, validation = split_ratings(outer_train)
    started_at = perf_counter()
    results = [
        evaluate(inner_train, validation, min_co_ratings, shrinkage)
        for min_co_ratings in MIN_CO_RATINGS_VALUES
        for shrinkage in SHRINKAGE_VALUES
    ]
    results.sort(
        key=lambda result: (
            result["f1"],
            result["precision"],
            result["coverage"],
        ),
        reverse=True,
    )

    print("\n========== ITEM-BASED INNER VALIDATION ==========")
    print("Random seed:", 42)
    print("Outer test split: untouched and not used for parameter selection")
    print("Inner validation users:", len(validation))
    print("Inner validation ratings:", sum(map(len, validation.values())))
    print("Tuning criterion: highest F1@10; ties use precision then coverage")
    print()
    print(
        f"{'Min co-ratings':>14} {'Shrinkage':>10} "
        f"{'Precision@10':>13} {'Recall@10':>11} {'F1':>9} {'Coverage':>10}"
    )
    print("-" * 75)
    for result in results:
        print(
            f"{result['min_co_ratings']:>14} "
            f"{result['shrinkage']:>10} "
            f"{result['precision']:>13.4f} "
            f"{result['recall']:>11.4f} "
            f"{result['f1']:>9.4f} "
            f"{result['coverage']:>9.2%}"
        )

    best = results[0]
    print(
        "\nSelected parameters:",
        f"minimum co-ratings={best['min_co_ratings']},",
        f"shrinkage={best['shrinkage']}",
    )
    print(
        "Best inner-validation result:",
        f"P@10={best['precision']:.4f},",
        f"R@10={best['recall']:.4f},",
        f"F1={best['f1']:.4f},",
        f"coverage={best['coverage']:.2%}",
    )
    print(f"Tuning time: {perf_counter() - started_at:.2f} seconds")
    print("===============================================")


if __name__ == "__main__":
    main()
