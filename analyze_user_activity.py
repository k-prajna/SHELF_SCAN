import csv
from collections import Counter

file_path = "datasets/cleaned_ratings.csv"

user_counts = Counter()

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        user_counts[row["User-ID"]] += 1

print("\n========== USER ACTIVITY ANALYSIS ==========")

print("Total users:", len(user_counts))
print("Users with 1 rating:", sum(1 for x in user_counts.values() if x == 1))
print("Users with 2-5 ratings:", sum(1 for x in user_counts.values() if 2 <= x <= 5))
print("Users with 6-10 ratings:", sum(1 for x in user_counts.values() if 6 <= x <= 10))
print("Users with more than 10 ratings:", sum(1 for x in user_counts.values() if x > 10))

print("Average ratings per user:", round(sum(user_counts.values()) / len(user_counts), 2))

print("============================================")