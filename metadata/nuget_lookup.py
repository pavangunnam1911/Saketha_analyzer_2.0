import json
import requests
import re
from pathlib import Path
from packaging.version import Version, InvalidVersion
from time import sleep
from tqdm import tqdm

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
AGGREGATED_FILE = BASE_DIR / "aggregated" / "packages_aggregated.json"
METADATA_FOLDER = BASE_DIR / "metadata"
OUTPUT_FILE = METADATA_FOLDER / "packages_metadata.json"
CACHE_FILE = METADATA_FOLDER / "nuget_cache.json"

# APIs
FLAT_API = "https://api.nuget.org/v3-flatcontainer/{package}/index.json"

def load_json(file_path):
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def fetch_versions(package_name):
    url = FLAT_API.format(package=package_name.lower())
    try:
        r = requests.get(url, timeout=10)
        return r.json().get("versions", []) if r.status_code == 200 else []
    except: return []

def get_latest_version(versions):
    if not versions: return None
    try:
        return sorted(versions, key=lambda v: Version(v))[-1]
    except: return versions[-1]

# ---------------------------------------------------------
# MANDATORY JINA AI CHECKER
# ---------------------------------------------------------
def deep_check_deprecation_via_jina(package_name):
    """
    Mandatory UI check. Scrapes the NuGet page via Jina AI 
    to find deprecation banners not yet reflected in the API.
    """
    jina_url = f"https://r.jina.ai/https://www.nuget.org/packages/{package_name}"
    try:
        # NuGet pages are heavy; 20s timeout ensures Jina finishes rendering
        response = requests.get(jina_url, timeout=20)
        if response.status_code != 200:
            return False, None, []

        content = response.text.lower()
        
        # Explicit UI indicators from NuGet.org
        ui_indicators = [
            "this package has been deprecated",
            "author has deprecated this package",
            "is no longer maintained",
            "legacy package",
            "recommend using",
            "this version is no longer supported"
        ]

        is_deprecated = any(indicator in content for indicator in ui_indicators)
        
        if is_deprecated:
            # Try to find the suggested alternative package name
            match = re.search(r"recommended to use \[(.*?)\]", content)
            alt = match.group(1) if match else "Check NuGet UI for manual migration"
            return True, alt, ["UI-Detected Maintenance Warning"]
            
        return False, None, []
    except Exception as e:
        print(f"\n[!] Jina scan failed for {package_name}: {e}")
        return False, None, []

def calculate_version_gap(installed, latest):
    try:
        v1, v2 = Version(installed), Version(latest)
        return v2.major - v1.major
    except: return 0

# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------
def run():
    print("\n🚀 Starting Mandatory Jina AI Forensic Scan...")
    packages = load_json(AGGREGATED_FILE)
    cache = load_json(CACHE_FILE)
    results = []

    for pkg in tqdm(packages, desc="Analyzing Packages"):
        name = pkg["name"]
        installed_version = pkg["highest_version_found"]

        # If it's in cache, we trust the previous deep scan
        if name in cache:
            latest_version = cache[name].get("latest_version")
            deprecated = cache[name].get("deprecated", False)
            alternate = cache[name].get("alternate_package")
            reasons = cache[name].get("deprecation_reasons", [])
        else:
            # 1. Get versioning data
            versions = fetch_versions(name)
            latest_version = get_latest_version(versions)
            
            # 2. FORCE JINA AI CHECK (Mandatory for all unique packages)
            deprecated, alternate, reasons = deep_check_deprecation_via_jina(name)

            cache[name] = {
                "latest_version": latest_version,
                "deprecated": deprecated,
                "alternate_package": alternate,
                "deprecation_reasons": reasons
            }
            # Sleep to avoid rate limiting and allow Jina to breathe
            sleep(1.0) 

        gap = calculate_version_gap(installed_version, latest_version) if latest_version else 0

        results.append({
            "id": pkg["id"],
            "name": name,
            "installed_version": installed_version,
            "latest_version": latest_version,
            "version_gap": gap,
            "deprecated": deprecated,
            "alternate_package": alternate,
            "deprecation_reasons": reasons,
            "versions_found": pkg["versions_found"]
        })

    save_json(OUTPUT_FILE, results)
    save_json(CACHE_FILE, cache)
    print(f"\n✅ Total unique packages verified: {len(results)}")

if __name__ == "__main__":
    run()