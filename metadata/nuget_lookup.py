import json
import requests
from pathlib import Path
from packaging.version import Version, InvalidVersion
from time import sleep
from tqdm import tqdm


# -------------------------
# Paths
# -------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

AGGREGATED_FILE = BASE_DIR / "aggregated" / "packages_aggregated.json"

METADATA_FOLDER = BASE_DIR / "metadata"
METADATA_FOLDER.mkdir(exist_ok=True)

OUTPUT_FILE = METADATA_FOLDER / "packages_metadata.json"
CACHE_FILE = METADATA_FOLDER / "nuget_cache.json"


# -------------------------
# NuGet API
# -------------------------

NUGET_API = "https://api.nuget.org/v3-flatcontainer/{package}/index.json"


# -------------------------
# Helpers
# -------------------------

def load_json(file_path):
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def safe_version_compare(v1, v2):
    try:
        return Version(v1) < Version(v2)
    except InvalidVersion:
        return v1 < v2


# -------------------------
# Fetch versions from NuGet
# -------------------------

def fetch_versions(package_name):

    url = NUGET_API.format(package=package_name.lower())

    try:
        response = requests.get(url, timeout=10)

        if response.status_code != 200:
            return []

        data = response.json()

        return data.get("versions", [])

    except Exception as e:
        print(f"[NuGet ERROR] {package_name}: {e}")
        return []


# -------------------------
# Determine latest version
# -------------------------

def get_latest_version(versions):

    if not versions:
        return None

    try:
        versions_sorted = sorted(versions, key=lambda v: Version(v))
        return versions_sorted[-1]
    except InvalidVersion:
        return versions[-1]


# -------------------------
# Version Gap Calculation
# -------------------------

def calculate_version_gap(installed, latest):

    try:
        v1 = Version(installed)
        v2 = Version(latest)

        return v2.major - v1.major

    except Exception:
        return 0


# -------------------------
# Main Lookup Logic
# -------------------------

def run():

    print("\nStarting NuGet Metadata Lookup...\n")

    packages = load_json(AGGREGATED_FILE)

    cache = load_json(CACHE_FILE)

    results = []

    for pkg in tqdm(packages):

        name = pkg["name"]
        installed_version = pkg["highest_version_found"]

        # -------------------------
        # Use cache if available
        # -------------------------

        if name in cache:

            latest_version = cache[name]["latest_version"]

        else:

            versions = fetch_versions(name)

            if not versions:
                latest_version = None
            else:
                latest_version = get_latest_version(versions)

            cache[name] = {
                "latest_version": latest_version
            }

            # Prevent API abuse
            sleep(0.1)

        # -------------------------
        # Version Gap
        # -------------------------

        if latest_version:
            version_gap = calculate_version_gap(installed_version, latest_version)
        else:
            version_gap = None

        results.append({

            "id": pkg["id"],

            "name": name,

            "installed_version": installed_version,

            "latest_version": latest_version,

            "version_gap": version_gap,

            "versions_found": pkg["versions_found"]

        })

    # -------------------------
    # Save outputs
    # -------------------------

    save_json(OUTPUT_FILE, results)
    save_json(CACHE_FILE, cache)

    print("\nNuGet Metadata Created")
    print(f"File: {OUTPUT_FILE}")
    print(f"Cache Updated: {CACHE_FILE}")


# -------------------------
# Runner
# -------------------------

if __name__ == "__main__":
    run()