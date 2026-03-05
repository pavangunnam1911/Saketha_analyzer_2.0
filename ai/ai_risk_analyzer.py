import json
import os
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

# -------------------------
# LOAD ENV VARIABLES
# -------------------------

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=API_KEY)

MODEL = "gemini-2.5-flash-lite"

# -------------------------
# PATH CONFIG
# -------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

RISK_FILE = BASE_DIR / "risk" / "packages_risk_report.json"

OUTPUT_FOLDER = BASE_DIR / "ai_reports"

OUTPUT_JSON = OUTPUT_FOLDER / "ai_dependency_report.json"
OUTPUT_TXT = OUTPUT_FOLDER / "ai_dependency_report.txt"


# -------------------------
# LOAD RISK PACKAGES
# -------------------------

def load_risky_packages():

    with open(RISK_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    risky = []

    for pkg in data:

        if pkg["risk_level"] in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            risky.append({
                "name": pkg["name"],
                "installed_version": pkg["installed_version"],
                "latest_version": pkg["latest_version"],
                "risk_level": pkg["risk_level"],
                "version_gap": pkg["version_gap"]
            })

    return risky


# -------------------------
# BUILD PROMPT
# -------------------------

def build_prompt(packages):

    return f"""
You are a senior .NET dependency security analyst.

Analyze the following NuGet dependencies used in an enterprise system.

Tasks:
1. Verify the package versions using official sources such as NuGet or GitHub or any others.
2. Determine if the package is outdated.
3. Detect if the package is deprecated or approaching deprecation.
4. If possible mention expected deprecation timeline.
5. Explain risks if the package remains outdated.
6. Provide upgrade recommendations.
7. Provide what will be the effect on upgradataion

Sort the analysis from CRITICAL risk to LOW risk.

if required use the following link placing the package name in the link:
https://www.nuget.org/packages/name_of_the_package,eg:(Microsoft.SqlServer.SqlManagementObjects)/

Packages:

{json.dumps(packages, indent=2)}

Return the result as a structured analysis report.
"""


# -------------------------
# CALL GEMINI
# -------------------------

def analyze_with_ai(packages):

    model = genai.GenerativeModel(MODEL)

    prompt = build_prompt(packages)

    response = model.generate_content(prompt)

    return response.text


# -------------------------
# SAVE OUTPUT
# -------------------------

def save_reports(ai_text):

    OUTPUT_FOLDER.mkdir(exist_ok=True)

    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write(ai_text)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"analysis": ai_text}, f, indent=2)

    print(f"\nAI report saved to: {OUTPUT_FOLDER}")


# -------------------------
# RUN
# -------------------------

def run():

    packages = load_risky_packages()

    print(f"Sending {len(packages)} risky packages to AI...\n")

    ai_result = analyze_with_ai(packages)

    save_reports(ai_result)


if __name__ == "__main__":
    run()