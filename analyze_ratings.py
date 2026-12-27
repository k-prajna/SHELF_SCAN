import csv
from collections import Counter

file_path = "datasets/cleaned_ratings.csv"

rating_counts = Counter()

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        rating = int(row["Rating"])
        rating_counts[rating] += 1

print("\n========== RATING DISTRIBUTION ==========")

for rating in sorted(rating_counts):
    print(f"Rating {rating}: {rating_counts[rating]}")

print("=========================================")