import os
import win32com.client as win32
import markdown2
from pathlib import Path

# --- ABSOLUTE PATH CONFIGURATION ---
# Updated to match your specific report location
REPORT_FILE = Path(r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\ai_reports\Saketa_Forensic_Report.md")
RECIPIENT = "pavan.g@pravaltech.com"

def send_forensic_report():
    """
    Converts the Saketa Forensic Report into a styled HTML body 
    and sends it via the local Outlook client.
    """
    print(f"📧 Notifier: Accessing report at {REPORT_FILE}")
    
    if not REPORT_FILE.exists():
        print(f"❌ Notifier Error: Forensic Report file not found.")
        return False

    # Check if the file is empty
    if REPORT_FILE.stat().st_size == 0:
        print("⚠️ Notifier Warning: Report file is empty. Skipping email.")
        return False

    try:
        # 1. Read Markdown content
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            md_text = f.read()

        # 2. Convert to HTML with Table and GFM Support
        # 'extras' are required for the markdown tables in your AI report
        html_content = markdown2.markdown(
            md_text, 
            extras=["tables", "fenced-code-blocks", "break-on-newline"]
        )

        # 3. Define Professional Outlook Styling
        styled_html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: 'Segoe UI', Tahoma, sans-serif; line-height: 1.6; color: #323130; }}
                h1 {{ color: #0078d4; border-bottom: 2px solid #0078d4; padding-bottom: 8px; }}
                h2 {{ color: #2b88d8; margin-top: 20px; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; font-family: 'Consolas', monospace; font-size: 13px; }}
                th {{ background-color: #f3f2f1; color: #201f1e; padding: 12px; border: 1px solid #edebe9; text-align: left; }}
                td {{ padding: 10px; border: 1px solid #edebe9; vertical-align: top; }}
                tr:nth-child(even) {{ background-color: #faf9f8; }}
                .risk-text {{ color: #d83b01; font-weight: 600; }}
                .footer {{ font-size: 11px; color: #605e5c; margin-top: 40px; border-top: 1px solid #edebe9; padding-top: 15px; }}
            </style>
        </head>
        <body>
            <h1>🛡️ Saketa Forensic Dependency Audit</h1>
            <p>Hello Pavan,</p>
            <p>The Sentinel AI has completed its version-specific forensic audit. Below is the summary of risks and technical debt identified within the project dependencies.</p>
            
            <div class="report-content">
                {html_content}
            </div>

            <div class="footer">
                <p><strong>System:</strong> Sentinel Analyzer 2.0<br>
                <strong>Methodology:</strong> Multi-Version Jina AI Scrape<br>
                <strong>Confidentiality:</strong> Internal PravalTech Technical Report</p>
            </div>
        </body>
        </html>
        """

        # 4. Connect to Outlook and Send
        outlook = win32.Dispatch('outlook.application')
        mail = outlook.CreateItem(0) 
        
        mail.To = RECIPIENT
        mail.Subject = "🚨 Sentinel Report: Saketha Forensic Audit Results"
        mail.HTMLBody = styled_html
        
        # High Importance
        mail.Importance = 2 

        # Using .Send() for direct delivery
        mail.Send()
        
        print(f"✅ Notifier: Report successfully sent to {RECIPIENT}")
        return True

    except Exception as e:
        print(f"❌ Notifier: Failed to send mail. Error: {e}")
        return False

if __name__ == "__main__":
    send_forensic_report()