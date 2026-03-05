import json
from pathlib import Path
from collections import defaultdict
from packaging.version import Version, InvalidVersion


# 🔴 FOUND FOLDER PATH
FOUND_FOLDER = Path(r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\found")

# OUTPUT FOLDER
OUTPUT_FOLDER = FOUND_FOLDER.parent / "aggregated"


def load_all_json_files():
    if not FOUND_FOLDER.exists():
        raise FileNotFoundError(f"Found folder does not exist: {FOUND_FOLDER}")

    return list(FOUND_FOLDER.glob("*.json"))


def safe_version_sort(versions):
    try:
        return sorted(versions, key=lambda v: Version(v))
    except InvalidVersion:
        return sorted(versions)


def clean_previous_outputs():
    """
    Delete previously generated aggregated files
    to avoid duplication or stale data.
    """
    if OUTPUT_FOLDER.exists():
        for file in OUTPUT_FOLDER.glob("*.json"):
            file.unlink()
        print("Old aggregated files deleted.")


def aggregate_dependencies():
    packages_data = defaultdict(set)
    app_data = defaultdict(set)

    files = load_all_json_files()

    print(f"Total JSON files detected: {len(files)}")

    for file in files:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        source_file = data.get("source_file", "").lower()
        dependencies = data.get("dependencies", [])

        for dep in dependencies:
            name = dep.get("name")
            version = dep.get("version")

            if not name or not version:
                continue

            if "packages.config" in source_file:
                packages_data[name].add(version)

            elif "app.config" in source_file:
                app_data[name].add(version)

    return packages_data, app_data


def build_output_structure(data_dict):
    """
    Build sorted output with incremental ID
    """
    result = []

    for name, versions in data_dict.items():
        versions_list = list(versions)
        versions_sorted = safe_version_sort(versions_list)

        result.append({
            "name": name,
            "versions_found": versions_sorted,
            "highest_version_found": versions_sorted[-1],
            "unique_versions_count": len(versions_sorted)
        })

    # Sort alphabetically
    result = sorted(result, key=lambda x: x["name"].lower())

    # Add incremental ID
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

    # 🔹 Remove old aggregated files
    clean_previous_outputs()

    packages_data, app_data = aggregate_dependencies()

    packages_output = build_output_structure(packages_data)
    app_output = build_output_structure(app_data)

    write_output("packages_aggregated.json", packages_output)
    write_output("app_aggregated.json", app_output)

    print("\nAggregation complete.")
    print(f"Unique packages.config entries: {len(packages_output)}")
    print(f"Unique app.config entries: {len(app_output)}")


if __name__ == "__main__":
    run()