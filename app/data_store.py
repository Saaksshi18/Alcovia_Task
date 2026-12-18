import json
from pathlib import Path
from copy import deepcopy

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

DATA_FILES = [
    "students","parents","coaches","roadmaps","sessions","progress_logs","faqs","meta"
]

def load_json(filename):
    """Load a JSON file from the data directory."""

    file_path = DATA_DIR / f"{filename}.json"

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

def load_all_data():
    """Load all dataset into memory"""

    data = {}
    for filename in DATA_FILES:
        data[filename] = load_json(filename)
    return data

ORIGNAL_DATA = load_all_data()

DATA = deepcopy(ORIGNAL_DATA)

def reset_data():

    """Reset the original data"""

    global DATA
    DATA = deepcopy(ORIGNAL_DATA)

def get_current_time():
    """Return the authoritative application time"""

    return DATA["meta"]["now"]