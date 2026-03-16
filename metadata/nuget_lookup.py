import json
import asyncio
import aiohttp
import re
import time
from pathlib import Path
from packaging.version import Version
from tqdm import tqdm

# ----------------------------------------------------
# PATH CONFIG
# ----------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

PACKAGES_CONFIG_JSON = BASE_DIR / "aggregated" / "packages_aggregated.json"
APP_CONFIG_JSON = BASE_DIR / "aggregated" / "app_aggregated.json"

METADATA_FOLDER = BASE_DIR / "metadata"
OUTPUT_FILE = METADATA_FOLDER / "packages_metadata.json"
CACHE_FILE = METADATA_FOLDER / "nuget_cache.json"

# ----------------------------------------------------
# JINA RATE LIMIT
# ----------------------------------------------------

JINA_REQUESTS_PER_MINUTE = 20
JINA_INTERVAL = 60 / JINA_REQUESTS_PER_MINUTE

last_jina_request = 0
jina_lock = asyncio.Lock()

# ----------------------------------------------------
# FILE HELPERS
# ----------------------------------------------------

def load_json(path):
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_json_atomic(path, data):

    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_suffix(".tmp")

    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    temp.replace(path)

# ----------------------------------------------------
# RATE LIMITER
# ----------------------------------------------------

async def wait_for_jina_slot():

    global last_jina_request

    async with jina_lock:

        now = time.time()
        wait_time = JINA_INTERVAL - (now - last_jina_request)

        if wait_time > 0:
            await asyncio.sleep(wait_time)

        last_jina_request = time.time()

# ----------------------------------------------------
# FETCH PACKAGE VERSIONS
# ----------------------------------------------------

async def fetch_versions(session, package):

    url = f"https://api.nuget.org/v3-flatcontainer/{package.lower()}/index.json"

    try:

        async with session.get(url, timeout=12) as r:

            if r.status == 200:

                data = await r.json()
                return data.get("versions", [])

    except Exception as e:

        print(f"[ERROR] Version fetch failed for {package}: {e}")

    return []

# ----------------------------------------------------
# JINA DEPRECATION CHECK
# ----------------------------------------------------

async def check_deprecation_live(session, package, version):

    url = f"https://r.jina.ai/https://www.nuget.org/packages/{package}/{version}"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "X-Return-Format": "markdown"
    }

    retry_count = 0

    while True:

        try:

            await wait_for_jina_slot()

            print(f"🔎 Scanning {package} {version}")

            async with session.get(url, headers=headers, timeout=40) as r:

                # SUCCESS
                if r.status == 200:

                    text = (await r.text()).lower()

                    deprecated = False
                    reasons = []

                    if "this package has been deprecated" in text:
                        deprecated = True
                        reasons.append("UI banner: package deprecated")

                    if "this version has been deprecated" in text:
                        deprecated = True
                        reasons.append("UI banner: version deprecated")

                    alt = None

                    if deprecated:

                        match = re.search(
                            r"recommended\s+to\s+use\s+\[(.*?)\]",
                            text
                        )

                        if match:
                            alt = match.group(1)
                        else:
                            alt = "Manual Review Required"

                        print(
                            f"🚩 DEPRECATED → {package} {version} "
                            f"| Indicator: {', '.join(reasons)}"
                        )

                    else:

                        print(f"✅ OK → {package} {version}")

                    return deprecated, alt, reasons


                # RATE LIMIT
                elif r.status == 429:

                    retry_count += 1
                    wait = 10 * retry_count

                    print(
                        f"⚠️ 429 Rate Limit for {package}. "
                        f"Retrying in {wait}s"
                    )

                    await asyncio.sleep(wait)

                    continue


                # OTHER HTTP ERROR
                else:

                    retry_count += 1

                    if retry_count > 5:

                        print(
                            f"❌ FAILED → {package} "
                            f"after {retry_count} retries"
                        )

                        return False, None, []

                    wait = 5 * retry_count

                    print(
                        f"⚠️ Status {r.status} for {package}. "
                        f"Retrying in {wait}s"
                    )

                    await asyncio.sleep(wait)

        except Exception as e:

            retry_count += 1

            if retry_count > 5:

                print(f"❌ ERROR → {package}: {e}")
                return False, None, []

            wait = 5 * retry_count

            print(
                f"Retry {retry_count} for {package} "
                f"in {wait}s | {e}"
            )

            await asyncio.sleep(wait)

# ----------------------------------------------------
# PACKAGE PROCESSOR
# ----------------------------------------------------

async def process_package(session, pkg_name, installed_version, sources):

    versions_task = fetch_versions(session, pkg_name)

    depr_task = check_deprecation_live(
        session,
        pkg_name,
        installed_version
    )

    versions, (deprecated, alt, reasons) = await asyncio.gather(
        versions_task,
        depr_task
    )

    latest = installed_version

    if versions:

        try:
            latest = sorted(versions, key=lambda v: Version(v))[-1]
        except:
            latest = versions[-1]

    return {
        "name": pkg_name,
        "installed_version": installed_version,
        "latest_version": latest,
        "deprecated": deprecated,
        "alternate_package": alt,
        "deprecation_reasons": reasons,
        "sources": sources
    }

# ----------------------------------------------------
# MAIN RUNNER
# ----------------------------------------------------

async def run_async():

    raw_data = load_json(PACKAGES_CONFIG_JSON) + load_json(APP_CONFIG_JSON)

    if not raw_data:
        print("❌ No package data found.")
        return

    unique_packages = {}

    for pkg in raw_data:

        name = pkg.get("name")
        version = pkg.get("installed_version", "0.0.0")
        source_list = pkg.get("sources", [])

        key = (name.lower(), version.lower())

        if key not in unique_packages:

            unique_packages[key] = {
                "name": name,
                "version": version,
                "sources": set(source_list)
            }

        else:

            unique_packages[key]["sources"].update(source_list)

    print(f"\n🚀 Starting scan: {len(unique_packages)} packages\n")

    results = []

    async with aiohttp.ClientSession() as session:

        tasks = [

            process_package(
                session,
                info["name"],
                info["version"],
                list(info["sources"])
            )

            for info in unique_packages.values()
        ]

        for task in tqdm(
            asyncio.as_completed(tasks),
            total=len(tasks),
            desc="NuGet Scan"
        ):

            data = await task
            results.append(data)

    save_json_atomic(OUTPUT_FILE, results)

    cache = {
        f"{r['name']}|{r['installed_version']}": r
        for r in results
    }

    save_json_atomic(CACHE_FILE, cache)

    print("\n🚩 Deprecated Packages\n")

    deprecated_count = 0

    for r in results:

        if r["deprecated"]:

            deprecated_count += 1

            print(
                f"{r['name']} ({r['installed_version']}) "
                f"| Indicator: {', '.join(r['deprecation_reasons'])}"
            )

    print("\n--------------------------------")

    print(f"Total scanned : {len(results)}")
    print(f"Deprecated    : {deprecated_count}")

    print(f"\nMetadata saved → {OUTPUT_FILE}")

# ----------------------------------------------------
# ENTRY POINT
# ----------------------------------------------------

def run():
    asyncio.run(run_async())

if __name__ == "__main__":
    run()