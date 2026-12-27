
import csv
from collections import Counter

file_path = "datasets/filtered_ratings.csv"

book_counts = Counter()

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        book_counts[row["ISBN"]] += 1

print("\n========== BOOK ACTIVITY ANALYSIS ==========")

print("Total books:", len(book_counts))
print("Books with 1 rating:", sum(1 for x in book_counts.values() if x == 1))
print("Books with 2-5 ratings:", sum(1 for x in book_counts.values() if 2 <= x <= 5))
print("Books with 6-10 ratings:", sum(1 for x in book_counts.values() if 6 <= x <= 10))
print("Books with more than 10 ratings:", sum(1 for x in book_counts.values() if x > 10))

print("Average ratings per book:", round(sum(book_counts.values()) / len(book_counts), 2))

print("============================================")

