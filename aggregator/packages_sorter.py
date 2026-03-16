import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
FOUND_FOLDER = BASE_DIR / "found"
OUTPUT_FOLDER = BASE_DIR / "aggregated"


def load_all_json_files():
    if not FOUND_FOLDER.exists():
        raise FileNotFoundError(f"Found folder does not exist: {FOUND_FOLDER}")

    return list(FOUND_FOLDER.glob("*.json"))


def clean_previous_outputs():
    if OUTPUT_FOLDER.exists():
        for file in OUTPUT_FOLDER.glob("*.json"):
            file.unlink()
        print("Old aggregated files deleted.")


def aggregate_dependencies():
    """
    Treat every (name, version) pair as unique.
    """

    packages_data = defaultdict(lambda: {"sources": set()})

    files = load_all_json_files()

    for file in files:

        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        source_file = data.get("source_file", "")
        dependencies = data.get("dependencies", [])

        for dep in dependencies:

            name = dep.get("name")
            version = dep.get("version")

            if not name or not version:
                continue

            key = (name, version)

            packages_data[key]["sources"].add(source_file)

    return packages_data


def build_output_structure(data_dict):

    result = []

    for (name, version), info in data_dict.items():

        result.append({
            "name": name,
            "installed_version": version,
            "sources": list(info["sources"])
        })

    result = sorted(result, key=lambda x: (x["name"].lower(), x["installed_version"]))

    for idx, item in enumerate(result, start=1):
        item["id"] = idx

    return result


def write_output(filename, data):

    OUTPUT_FOLDER.mkdir(exist_ok=True)

    output_path = OUTPUT_FOLDER / filename

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"Created: {output_path}")


def run():

    clean_previous_outputs()

    combined_data = aggregate_dependencies()

    packages_filtered = {
        k: v for k, v in combined_data.items()
        if any("packages.config" in s.lower() for s in v["sources"])
    }

    app_filtered = {
        k: v for k, v in combined_data.items()
        if any("app.config" in s.lower() for s in v["sources"])
    }

    packages_output = build_output_structure(packages_filtered)
    app_output = build_output_structure(app_filtered)

    write_output("packages_aggregated.json", packages_output)
    write_output("app_aggregated.json", app_output)

    print("\nAggregation complete")
    print(f"packages.config entries : {len(packages_output)}")
    print(f"app.config entries      : {len(app_output)}")


if __name__ == "__main__":
    run()