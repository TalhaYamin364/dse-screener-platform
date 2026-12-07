from pathlib import Path
import hashlib
from datetime import datetime
from urllib import response

import requests

DATA_DIR = Path("data/raw")
LOG_FILE = Path("data/odd_responses.log")

SOURCES = [
    {
        "name": "mendeley",
        "filename": "DSE_Data.csv",
        "listing_url": "https://data.mendeley.com/public-api/datasets/5mww8rb9td/files?folder_id=root&version=1",
    },
]


def log_odd_response(what, response):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    line = (
        datetime.now().isoformat()
        + " | " + what
        + " | status " + str(response.status_code)
        + " | " + str(response.headers.get("Content-Type"))
        + " | " + str(len(response.content)) + " bytes"
        + " | " + str(response.content[:100])
    )
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")


def get_file_info(source):
    response = requests.get(source["listing_url"], timeout=30)
    if not response.ok: 
        log_odd_response("listing request failed", response)
    response.raise_for_status()
    try:
        items = response.json()
    except requests.exceptions.JSONDecodeError:
        log_odd_response("listing is not JSON", response)
        raise ValueError("unexpected listing for " + source["name"])
    if not isinstance(items, list):
        log_odd_response("listing is not a list", response)
        raise ValueError("unexpected listing for " + source["name"] + ": " + str(items))
    download_url = None
    expected_size = None
    expected_hash = None
    for item in items:
        if item["filename"] == source["filename"]:
            download_url = item["content_details"]["download_url"]
            expected_size = item["size"]
            expected_hash = item["content_details"]["sha256_hash"]
    if download_url is None or expected_size is None or expected_hash is None:
        log_odd_response("download URL not found in listing", response)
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
        if not file_response.ok:
            log_odd_response("file request failed", file_response)
        file_response.raise_for_status()
        downloaded_size = len(file_response.content)
        if downloaded_size != expected_size:
            log_odd_response("downloaded file has the wrong size", file_response)
            raise ValueError(
                "downloaded file has the wrong size: " + source["filename"]
                + " (expected " + str(expected_size) + " bytes, got " + str(downloaded_size)
                + " bytes, difference " + str(abs(downloaded_size - expected_size)) + " bytes)"
            )
        downloaded_hash = hashlib.sha256(file_response.content).hexdigest()
        if downloaded_hash != expected_hash:
            log_odd_response("downloaded file has the wrong hash", file_response)
            raise ValueError(
                "downloaded file has the wrong hash: " + source["filename"]
                + " (expected " + expected_hash + ", got " + downloaded_hash + ")"
            )
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file_response.content)
        print(source["name"], "saved", path.stat().st_size, "bytes")


if __name__ == "__main__":
    for source in SOURCES:
        download_source(source)