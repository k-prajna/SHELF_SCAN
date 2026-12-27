
import csv
from pathlib import Path

GOODREADS_FILE = Path("dataset/books.csv")
BOOK_CROSSING_FILE = Path("datasets/Books.csv")


def get_isbns(file_path):
    isbns = set()

    with open(file_path, "r", encoding="latin-1", newline="") as file:
        sample = file.read(4096)
        file.seek(0)

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(file, dialect=dialect)

        isbn_column = next(
            (
                col for col in reader.fieldnames
                if col.strip().lower() == "isbn"
            ),
            None
        )

        if not isbn_column:
            raise ValueError(f"ISBN column not found in {file_path}")

        for row in reader:
            isbn = (row.get(isbn_column) or "").strip()
            isbn = isbn.replace("-", "").replace(" ", "").upper()

            if isbn:
                isbns.add(isbn)

    return isbns


# Read ISBNs from both datasets
goodreads = get_isbns(GOODREADS_FILE)
book_crossing = get_isbns(BOOK_CROSSING_FILE)

# Find common ISBNs
common = goodreads.intersection(book_crossing)

# Display results
print("\n========== ISBN MATCHING RESULTS ==========")
print("Goodreads unique ISBNs:", len(goodreads))
print("Book-Crossing unique ISBNs:", len(book_crossing))
print("Matching ISBNs:", len(common))
print("==========================================")

if len(common) > 0:
    print("\nSuccess! Common books found between both datasets.")
else:
    print("\nNo matching ISBNs found. Further investigation required.")
