import json
from pathlib import Path
import xml.etree.ElementTree as ET


TARGET_FILES = ["packages.config", "app.config"]


def find_config_files(root_path: str):
    root = Path(root_path)
    matches = []

    for file_name in TARGET_FILES:
        matches.extend(root.rglob(file_name))

    return matches


# -------------------------
# packages.config
# -------------------------
def parse_packages_config(file_path: Path):
    packages = []

    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        for package in root.findall("package"):
            name = package.attrib.get("id")
            version = package.attrib.get("version")

            if name and version:
                packages.append({
                    "name": name,
                    "version": version
                })

    except Exception as e:
        print(f"[ERROR] packages.config parse failed: {file_path} -> {e}")

    return packages


# -------------------------
# app.config (robust)
# -------------------------
def parse_app_config(file_path: Path):
    assemblies = []

    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        # Strip namespace dynamically
        for elem in root.iter():
            if "}" in elem.tag:
                elem.tag = elem.tag.split("}", 1)[1]

        for dep in root.findall(".//dependentAssembly"):

            identity = dep.find("assemblyIdentity")
            binding = dep.find("bindingRedirect")

            if identity is not None and binding is not None:
                name = identity.attrib.get("name")
                new_version = binding.attrib.get("newVersion")

                if name and new_version:
                    assemblies.append({
                        "name": name,
                        "version": new_version  # explicitly newVersion
                    })

    except Exception as e:
        print(f"[ERROR] app.config parse failed: {file_path} -> {e}")

    return assemblies


# -------------------------
# Filename Sanitizer
# -------------------------
def sanitize_filename(path: Path):
    sanitized = str(path).replace(":", "")
    sanitized = sanitized.replace("\\", "_").replace("/", "_")
    return sanitized + ".json"


# -------------------------
# Extraction Runner
# -------------------------
def extract_all(root_path: str):
    found_folder = Path("found")
    found_folder.mkdir(exist_ok=True)

    config_files = find_config_files(root_path)

    print(f"Found {len(config_files)} config files.\n")

    for file in config_files:

        if file.name == "packages.config":
            dependencies = parse_packages_config(file)

        elif file.name == "app.config":
            dependencies = parse_app_config(file)

        else:
            continue

        result = {
            "source_file": file.as_posix(),  # removes double backslash issue
            "dependencies": dependencies
        }

        json_file_path = found_folder / sanitize_filename(file)

        with open(json_file_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        print(f"Saved: {json_file_path}")