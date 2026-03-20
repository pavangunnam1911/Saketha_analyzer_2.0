import json
import urllib.request
import urllib.error

# 1. PASTE YOUR FULL URL HERE
# Ensure there are no spaces at the start or end of the string.
TEAMS_WEBHOOK_URL = "https://default648ca8d938e944cabc2720e5a79ee8.59.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/84610d549f3c42259e2c43d002f3ecb1/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=U4b21AjPXFqUpVl5kDJvSBT6gavF4h5JvMw-3LaWurc"
def test_teams_message(message_text):
    print(f"📡 Attempting to send message: '{message_text}'")
    
    # Payload must be a JSON object with a "text" key
    payload = {"text": message_text}
    
    data = json.dumps(payload).encode('utf-8')
    
    # Setting up the Request
    req = urllib.request.Request(TEAMS_WEBHOOK_URL, data=data, method='POST')
    
    # Power Automate REQUIRES the Content-Type header to be application/json
    req.add_header('Content-Type', 'application/json')
    
    try:
        with urllib.request.urlopen(req) as response:
            status = response.getcode()
            body = response.read().decode('utf-8')
            
            print(f"✅ SUCCESS! Status Code: {status}")
            print(f"📩 Response Body: {body if body else 'Empty Response (Normal)'}")
            return True

    except urllib.error.HTTPError as e:
        print(f"❌ HTTP ERROR: {e.code} {e.reason}")
        # Common fix for 401 in Workflows:
        if e.code == 401:
            print("\n💡 DEBUG TIP: Your Workflow URL is rejecting the request.")
            print("1. Go to Teams Workflows -> Edit your flow.")
            print("2. Click the 'When a Teams webhook request is received' trigger.")
            print("3. Ensure 'Who can trigger the flow?' is set to 'Anyone'.")
            print("4. If it's already 'Anyone', try 'Regenerate URL' and copy the new one.")
            
    except Exception as e:
        print(f"⚠️ CONNECTION ERROR: {e}")
    
    return False

if __name__ == "__main__":
    test_teams_message("Hello from Sentinel Test Script! 🛡️")