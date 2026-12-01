from pathlib import Path
import hashlib

import requests

DATA_DIR = Path("data/raw")

SOURCES = [
    {
        "name": "mendeley",
        "filename": "DSE_Data.csv",
        "listing_url": "https://data.mendeley.com/public-api/datasets/5mww8rb9td/files?folder_id=root&version=1",
    },
]

def get_file_info(source):
    response = requests.get(source["listing_url"], timeout=30)
    response.raise_for_status()
    items = response.json()
    if not isinstance(items, list):
        raise ValueError("unexpected listing for " + source["name"] + ": " + str(items))
    download_url = None
    expected_size = None
    expected_hash = None
    for item in items:
        if item["filename"] == source["filename"]:
            download_url = item["content_details"]["download_url"]
            expected_size = item["size"]
            expected_hash = item["content_details"]["sha256_hash"]
    if download_url is None:
        raise ValueError("not found in the listing: " + source["filename"])
    return download_url, expected_size, expected_hash


def download_source(source):
    download_url, expected_size, expected_hash = get_file_info(source)
    path = DATA_DIR / source["filename"]
    if path.exists() and path.stat().st_size == expected_size and hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash:
        print(source["name"], "already downloaded and the size and hash match")
    else:
        print(source["name"], "downloading...")
        file_response = requests.get(download_url, timeout=60)
        file_response.raise_for_status()
        if len(file_response.content) != expected_size:
            raise ValueError("downloaded file has the wrong size: " + source["filename"])
        if hashlib.sha256(file_response.content).hexdigest() != expected_hash:
            raise ValueError("downloaded file has the wrong hash: " + source["filename"])
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file_response.content)
        print(source["name"], "saved", path.stat().st_size, "bytes")


if __name__ == "__main__":
    for source in SOURCES:
        download_source(source)