
import csv
from collections import Counter

INPUT_FILE = "datasets/cleaned_ratings.csv"
OUTPUT_FILE = "datasets/filtered_ratings.csv"

ratings = []

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        ratings.append(row)

# Count ratings given by each user
user_counts = Counter(row["User-ID"] for row in ratings)

# Keep users with at least 2 ratings
filtered_ratings = [
    row for row in ratings
    if user_counts[row["User-ID"]] >= 2
]

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=["User-ID", "ISBN", "Rating"])
    writer.writeheader()
    writer.writerows(filtered_ratings)

unique_users = set(row["User-ID"] for row in filtered_ratings)
unique_books = set(row["ISBN"] for row in filtered_ratings)

print("\n========== FILTERING RESULTS ==========")
print("Original ratings:", len(ratings))
print("Filtered ratings:", len(filtered_ratings))
print("Remaining users:", len(unique_users))
print("Remaining books:", len(unique_books))
print("Output file:", OUTPUT_FILE)
print("=======================================")
