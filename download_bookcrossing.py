import kagglehub

print("Downloading Book-Crossing dataset...")

path = kagglehub.dataset_download("somnambwl/bookcrossing-dataset")

print("Download completed successfully!")
print("Dataset location:", path)