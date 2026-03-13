import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent.parent
ROADMAP_FILE = BASE_DIR / "risk" / "tech_roadmap.json"

# The links you provided (partial list for logic)
OFFICIAL_LINKS = [
    "https://learn.microsoft.com/en-us/partner-center/announcements/2026-march",
    "https://learn.microsoft.com/en-us/lifecycle/end-of-support/end-of-support-2026",
    "https://support.microsoft.com/en-au/topic/updates-and-announcements-313b5279-2a3b-438a-83a5-3d5e2c5fc4a3",
    "https://news.microsoft.com/recent-news/",
    "https://www.microsoft.com/en-us/ai/blog/",
    "https://www.microsoft.com/en-us/microsoft-365/blog/product/sharepoint/",
    "https://www.dropbox.com/product-updates",
    "https://support.microsoft.com/en-us/office/onedrive-release-notes-845dcf18-f921-435e-bf28-4e24b95e5fc0",
    "https://developers.google.com/workspace/drive/release-notes",
    "https://support.box.com/hc/en-us/sections/21358356019347-Announcements",
    "https://support.microsoft.com/en-us/office/what-s-new-in-microsoft-teams-d7092a6d-c896-424c-b362-a472d5f105de",
    "https://slack.com/intl/en-in/help/articles/115004846068-Slack-updates-and-changes",
    "https://devblogs.microsoft.com/dotnet",
    "https://learn.microsoft.com/en-us/lifecycle/"
]

def scrape_with_jina(url):
    """Uses Jina AI to get a clean markdown version of the announcement page."""
    jina_url = f"https://r.jina.ai/{url}"
    headers = {"X-Return-Format": "markdown"}
    try:
        response = requests.get(jina_url, headers=headers, timeout=30)
        return response.text if response.status_code == 200 else ""
    except: return ""

def analyze_announcements():
    print("📡 Watchtower: Scanning official tech stack roadmaps...")
    all_context = ""
    
    # We scrape the top relevant links
    for link in OFFICIAL_LINKS[:5]: # Start with top 5 to manage tokens
        content = scrape_with_jina(link)
        all_context += f"\n--- SOURCE: {link} ---\n{content}\n"

    model = genai.GenerativeModel("gemini-3.1-flash-lite-preview")
    prompt = f"""
    ACT AS: Technology Risk Intelligence Agent.
    INPUT: Scraped content from Microsoft, Google, Slack, and Dropbox updates.
    TASK: Extract upcoming deprecations, EOL (End of Life) dates, and breaking policy changes.
    
    TARGET TECH STACK: .NET, SharePoint, OneDrive, Teams, Dropbox, Box, Google Drive, Slack.
    
    OUTPUT FORMAT (JSON ONLY):
    {{
      "threats": [
        {{
          "platform": "string",
          "feature_or_api": "string",
          "deadline": "YYYY-MM",
          "impact_summary": "string",
          "source_url": "string"
        }}
      ]
    }}
    
    CONTENT:
    {all_context}
    """
    
    response = model.generate_content(prompt)
    # Clean JSON and save
    try:
        data = json.loads(response.text.replace("```json", "").replace("```", ""))
        with open(ROADMAP_FILE, "w") as f:
            json.dump(data, f, indent=2)
        print(f"✅ Watchtower updated: {len(data['threats'])} active threats identified.")
    except:
        print("❌ Watchtower failed to parse AI response.")

if __name__ == "__main__":
    analyze_announcements()