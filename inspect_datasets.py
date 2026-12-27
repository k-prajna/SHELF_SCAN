import csv
from pathlib import Path

DATASET_DIR = Path("datasets")

files = ["Books.csv", "Ratings.csv", "Users.csv"]

for filename in files:
    file_path = DATASET_DIR / filename

    print("\n" + "=" * 60)
    print(filename.upper())
    print("=" * 60)

    with open(file_path, "r", encoding="latin-1", newline="") as file:
        reader = csv.reader(file, delimiter=";")

        headers = next(reader, [])
        total_records = 0
        empty_values = 0

        for row in reader:
            total_records += 1
            empty_values += sum(1 for value in row if value.strip() == "")

    print("Columns:", headers)
    print("Total records:", total_records)
    print("Empty values:", empty_values)

print("\nDataset inspection completed!")