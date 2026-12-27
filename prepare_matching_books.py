
import csv
from pathlib import Path

GOODREADS_FILE = Path("dataset/books.csv")
BOOK_CROSSING_FILE = Path("datasets/Books.csv")
OUTPUT_FILE = Path("datasets/matching_books.csv")


def read_csv(file_path):
    with open(file_path, "r", encoding="latin-1", newline="") as file:
        sample = file.read(4096)
        file.seek(0)

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        except csv.Error:
            dialect = csv.excel

        return list(csv.DictReader(file, dialect=dialect))


def clean_isbn(isbn):
    return (isbn or "").strip().replace("-", "").replace(" ", "").upper()


# Read both datasets
goodreads_books = read_csv(GOODREADS_FILE)
book_crossing_books = read_csv(BOOK_CROSSING_FILE)

# Create Goodreads ISBN lookup
goodreads_lookup = {}

for book in goodreads_books:
    isbn = clean_isbn(book.get("isbn"))

    if isbn:
        goodreads_lookup[isbn] = book

# Match Book-Crossing books with Goodreads
matching_books = []

for book in book_crossing_books:
    isbn = clean_isbn(book.get("ISBN"))

    if isbn in goodreads_lookup:
        goodreads = goodreads_lookup[isbn]

        matching_books.append({
            "ISBN": isbn,
            "Title": book.get("Title", ""),
            "Author": book.get("Author", ""),
            "Year": book.get("Year", ""),
            "Publisher": book.get("Publisher", ""),
            "Goodreads_Rating": goodreads.get("average_rating", ""),
            "Goodreads_Ratings_Count": goodreads.get("ratings_count", ""),
            "Goodreads_Language": goodreads.get("language_code", "")
        })


# Save matching books
fieldnames = [
    "ISBN",
    "Title",
    "Author",
    "Year",
    "Publisher",
    "Goodreads_Rating",
    "Goodreads_Ratings_Count",
    "Goodreads_Language"
]

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(matching_books)


print("\n========== DATA PREPARATION RESULTS ==========")
print("Goodreads books:", len(goodreads_books))
print("Book-Crossing books:", len(book_crossing_books))
print("Matching books:", len(matching_books))
print("Output file:", OUTPUT_FILE)
print("==============================================")
print("\nMatching book dataset created successfully!")
