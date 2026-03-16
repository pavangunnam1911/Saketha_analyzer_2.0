import os
import json
import asyncio
import aiohttp
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# ------------------------------------------------------------------
# CONFIGURATION & ENVIRONMENT SETUP
# ------------------------------------------------------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parent.parent
ROADMAP_FILE = BASE_DIR / "risk" / "tech_roadmap.json"

# Official links for platform risk monitoring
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

# ------------------------------------------------------------------
# ASYNC FETCHING LOGIC (Change C)
# ------------------------------------------------------------------

async def scrape_with_jina_async(session, url):
    """
    Uses Jina AI to get a clean markdown version of the announcement page.
    Asynchronous version to prevent blocking the pipeline.
    """
    jina_url = f"https://r.jina.ai/{url}"
    headers = {"X-Return-Format": "markdown"}
    try:
        # 30-second timeout per request to handle slow government/official pages
        async with session.get(jina_url, headers=headers, timeout=30) as response:
            if response.status == 200:
                content = await response.text()
                return f"\n--- SOURCE: {url} ---\n{content}\n"
            else:
                return f"\n--- SOURCE: {url} (Failed with status {response.status}) ---\n"
    except Exception as e:
        return f"\n--- SOURCE: {url} (Error: {str(e)}) ---\n"

async def run_watchtower_scan():
    """
    Orchestrates the parallel scanning of all official links.
    """
    print(f"📡 Watchtower: Scanning {len(OFFICIAL_LINKS)} official tech stack roadmaps in parallel...")
    
    async with aiohttp.ClientSession() as session:
        # Create a list of asynchronous tasks
        tasks = [scrape_with_jina_async(session, link) for link in OFFICIAL_LINKS]
        
        # Execute all tasks simultaneously and wait for results
        results = await asyncio.gather(*tasks)
        
        # Combine all scraped markdown into one massive context for the AI
        all_context = "".join(results)
        return all_context

# ------------------------------------------------------------------
# AI ANALYSIS LOGIC
# ------------------------------------------------------------------

def analyze_announcements():
    """
    Entry point for the pipeline. Handles the event loop and Gemini interaction.
    """
    # Run the async scan
    all_context = asyncio.run(run_watchtower_scan())

    if not all_context.strip():
        print("❌ Watchtower: No content could be retrieved from official links.")
        return

    print("🤖 Gemini is identifying EOL/Deprecation threats from the scan...")
    
    model = genai.GenerativeModel("gemini-3.1-flash-lite-preview")
    
    # Precise prompt to extract only relevant infrastructure risks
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
    
    try:
        response = model.generate_content(prompt)
        
        # Clean the AI response to ensure valid JSON
        raw_text = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw_text)
        
        # Ensure the risk folder exists
        ROADMAP_FILE.parent.mkdir(exist_ok=True, parents=True)
        
        with open(ROADMAP_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            
        print(f"✅ Watchtower updated: {len(data.get('threats', []))} active threats identified.")
        
    except json.JSONDecodeError:
        print("❌ Watchtower: Failed to parse AI response into JSON. Check raw model output.")
    except Exception as e:
        print(f"❌ Watchtower Error: {str(e)}")

if __name__ == "__main__":
    analyze_announcements()