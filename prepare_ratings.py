
import csv
from pathlib import Path

RATINGS_FILE = Path("datasets/Ratings.csv")
MATCHING_BOOKS_FILE = Path("datasets/matching_books.csv")
OUTPUT_FILE = Path("datasets/cleaned_ratings.csv")


def read_csv(file_path, delimiter, encoding="latin-1"):
    with open(file_path, "r", encoding=encoding, newline="") as file:
        reader = csv.DictReader(file, delimiter=delimiter)
        return list(reader)
    
def clean_isbn(isbn):
    return (isbn or "").strip().replace("-", "").replace(" ", "").upper()


# Read matching books and collect their ISBNs
matching_books = read_csv(
    MATCHING_BOOKS_FILE,
    ",",
    encoding="utf-8-sig"
)

matching_isbns = {
    clean_isbn(book.get("ISBN"))
    for book in matching_books
    if clean_isbn(book.get("ISBN"))
}

# Read Book-Crossing ratings
ratings = read_csv(RATINGS_FILE, ";")

cleaned_ratings = []
seen = set()

for rating in ratings:
    user_id = (rating.get("User-ID") or "").strip()
    isbn = clean_isbn(rating.get("ISBN"))
    score = (rating.get("Rating") or "").strip()

    if not user_id or isbn not in matching_isbns:
        continue

    try:
        score = int(score)
    except ValueError:
        continue

    # Keep only explicit ratings (1–10); exclude implicit rating 0
    if score < 1 or score > 10:
        continue

    key = (user_id, isbn)

    if key in seen:
        continue

    seen.add(key)

    cleaned_ratings.append({
        "User-ID": user_id,
        "ISBN": isbn,
        "Rating": score
    })


# Save cleaned ratings
with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["User-ID", "ISBN", "Rating"]
    )
    writer.writeheader()
    writer.writerows(cleaned_ratings)


print("\n========== RATINGS PREPARATION RESULTS ==========")
print("Original ratings:", len(ratings))
print("Matching book ISBNs:", len(matching_isbns))
print("Cleaned ratings:", len(cleaned_ratings))
print("Unique users:", len({r["User-ID"] for r in cleaned_ratings}))
print("Unique books:", len({r["ISBN"] for r in cleaned_ratings}))
print("Output file:", OUTPUT_FILE)
print("=================================================")
print("\nRatings dataset created successfully!")
