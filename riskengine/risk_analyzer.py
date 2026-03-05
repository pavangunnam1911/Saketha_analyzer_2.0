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

# Risk Engine Paths
RISK_FOLDER = BASE_DIR / "risk"
DEPRECATED_FILE = RISK_FOLDER / "deprecated.json"
RISK_REPORT = RISK_FOLDER / "packages_risk_report.json"

FLAT_API = "https://api.nuget.org/v3-flatcontainer/{package}/index.json"

def load_json(file_path):
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_json(file_path, data):
    file_path.parent.mkdir(exist_ok=True, parents=True)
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
# INFINITE JINA AI CHECKER (NEVER SKIPS)
# ---------------------------------------------------------
def deep_check_deprecation_via_jina(package_name):
    """
    Infinite retry loop. Will not exit until a valid 200 OK 
    response with actual content is received.
    """
    jina_url = f"https://r.jina.ai/https://www.nuget.org/packages/{package_name}"
    ui_indicators = [
        "this package has been deprecated",
        "author has deprecated this package",
        "is no longer maintained",
    ]

    attempt = 1
    while True:  # 🚨 INFINITE RETRY LOOP
        try:
            print(f"🔍 [JINA SCAN] Attempt {attempt} for: {package_name}")
            headers = {"X-Return-Format": "markdown"}
            
            # 30-second blocking request
            response = requests.get(jina_url, headers=headers, timeout=30)

            if response.status_code == 200:
                content = response.text.lower()
                
                # Check if Jina returned a "Still Processing" stub
                if len(content) < 300 and ("processing" in content or "wait" in content):
                    print(f"⏳ Jina hasn't rendered yet. Waiting 10s...")
                    sleep(10)
                    attempt += 1
                    continue

                # SUCCESS: Parse the actual content
                found_keywords = [k for k in ui_indicators if k in content]
                if found_keywords:
                    print(f"🚩 [MATCH FOUND] '{package_name}' matches: {found_keywords}")
                    match = re.search(r"recommended to use \[(.*?)\]", content)
                    alt = match.group(1) if match else "Check NuGet UI"
                    return True, alt, [f"UI Match: {k}" for k in found_keywords]
                
                print(f"🟢 [CLEAN] No deprecation banners found for {package_name}")
                return False, None, []

            elif response.status_code == 429:
                print(f"⚠️ [RATE LIMIT] Jina is throttling. Waiting 20s...")
                sleep(20)
            elif response.status_code == 500:
                print(f"❌ [SERVER ERROR] Jina/NuGet internal error. Retrying in 10s...")
                sleep(10)
            else:
                print(f"❌ [STATUS {response.status_code}] Retrying in 5s...")
                sleep(5)

        except Exception as e:
            print(f"⚠️ [CONNECTION ERROR] {e}. Retrying in 10s...")
            sleep(10)
        
        attempt += 1

def calculate_version_gap(installed, latest):
    try:
        v1, v2 = Version(installed), Version(latest)
        return v2.major - v1.major
    except: return 0

# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------
def run():
    print("\n" + "="*50)
    print("🚀 SAKETHA FORENSIC SCANNER: INFINITE RETRY MODE")
    print("="*50)
    
    packages = load_json(AGGREGATED_FILE)
    if not packages:
        print("❌ Error: packages_aggregated.json is empty!")
        return

    results = []
    deprecated_results = []

    for pkg in packages:
        name = pkg["name"]
        installed_version = pkg["highest_version_found"]

        print(f"\n--- Current Target: {name} ---")
        
        # 1. API Fetch (NuGet API)
        versions = fetch_versions(name)
        latest_version = get_latest_version(versions)
        
        # 2. Jina Deep Scan (Will block here until it succeeds)
        deprecated, alternate, reasons = deep_check_deprecation_via_jina(name)
        
        # 3. Risk Engine Calculations
        gap = calculate_version_gap(installed_version, latest_version) if latest_version else 0

        if deprecated:
            risk_level = "DEPRECATED"
            reason_str = f"LEGACY/DEPRECATED: {', '.join(reasons)}"
        elif gap >= 3:
            risk_level = "CRITICAL"
            reason_str = f"Severe version gap: {gap} majors behind."
        elif gap >= 1:
            risk_level = "HIGH"
            reason_str = f"Outdated: {gap} majors behind."
        else:
            risk_level = "SAFE"
            reason_str = "Up to date."

        entry = {
            "name": name,
            "installed_version": installed_version,
            "latest_version": latest_version,
            "version_gap": gap,
            "deprecated": deprecated,
            "alternate_package": alternate,
            "deprecation_reasons": reasons,
            "risk_level": risk_level,
            "forensic_reason": reason_str
        }

        results.append(entry)
        if deprecated:
            deprecated_results.append(entry)
        
        # Small delay between packages to prevent IP bans
        sleep(2.0)

    # 4. Save Final Forensic Reports
    save_json(OUTPUT_FILE, results)        
    save_json(RISK_REPORT, results)       
    save_json(DEPRECATED_FILE, deprecated_results) 

    print("\n" + "="*50)
    print(f"✅ FORENSIC SCAN FINISHED.")
    print(f"Generated: {DEPRECATED_FILE} ({len(deprecated_results)} items)")
    print("="*50 + "\n")

if __name__ == "__main__":
    run()