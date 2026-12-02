# ai_review.py
# OPTIONAL screenshot review with Google Gemini (off by default).
# Uses only the standard library (urllib.request, base64, json).
# The API key is read from the GEMINI_API_KEY environment variable.
# It is never hardcoded and never written to audits.json.
# AI findings are advice only and never change the numeric score.
#
# Request format follows the Gemini "Interactions" API docs
# (checked December 2026). If Google changes the API, update the
# constants below.

import os
import json
import base64
import urllib.request
import urllib.error

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL_NAME = "gemini-3.8-flash"
API_KEY_ENV_VAR = "GEMINI_API_KEY"
TIMEOUT_SECONDS = 30
MAX_FILE_BYTES = 4 * 1024 * 1024  # 4 MB
ALLOWED_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
VALID_SEVERITIES = ["low", "medium", "high"]

AI_LABEL = "AI suggestions (advice only, may be inaccurate)"

# Messages from the last AI attempt, so the window app can show them too.
messages = []


# Print a message and remember it in the messages list.
def say(text):
    print(text)
    messages.append(text.strip())

# The JSON shape we ask the model to answer with.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": VALID_SEVERITIES},
                    "issue": {"type": "string"},
                    "suggestion": {"type": "string"}
                },
                "required": ["severity", "issue", "suggestion"]
            }
        },
        "remark": {"type": "string"}
    },
    "required": ["findings", "remark"]
}


# Return the API key from the environment, or an empty string if not set.
def get_api_key():
    return os.environ.get(API_KEY_ENV_VAR, "").strip()


# Check a screenshot path. Returns the MIME type if the file is OK,
# otherwise prints a message and returns None.
def check_screenshot(path):
    if not os.path.isfile(path):
        say("  Screenshot not found: " + path + ". Skipping the AI step.")
        return None
    extension = os.path.splitext(path)[1].lower()
    if extension not in ALLOWED_TYPES:
        say("  Only .png, .jpg and .jpeg files are accepted. Skipping the AI step.")
        return None
    if os.path.getsize(path) > MAX_FILE_BYTES:
        say("  The screenshot is larger than 4 MB. Skipping the AI step.")
        return None
    return ALLOWED_TYPES[extension]


# Build the instruction text sent to the model.
def build_prompt(page_name, change_summary):
    prompt = ("You are an HCI reviewer checking a student web page called '" + page_name + "'. "
              "Look at the screenshot and list up to 5 usability or accessibility problems "
              "(contrast, text size, button size, layout, clarity, Nielsen heuristics). "
              "For each give severity (low, medium or high), the issue, and a short, "
              "practical suggestion. Also give one short 'remark' sentence (max 25 words) "
              "with your overall advice. ")
    if change_summary != "":
        prompt = prompt + ("This page was audited before. Changes found by the rule checks: "
                           + change_summary + " Mention progress in the remark. ")
    prompt = prompt + ("Reply ONLY with JSON in this form: "
                       '{"findings": [{"severity": "...", "issue": "...", "suggestion": "..."}], '
                       '"remark": "..."}')
    return prompt


# Pull the generated text out of the API response.
# The text is in steps -> (type "model_output") -> content -> (type "text") -> text.
def extract_text(response_data):
    text = ""
    steps = response_data.get("steps", [])
    for step in steps:
        if isinstance(step, dict) and step.get("type") == "model_output":
            for part in step.get("content", []):
                if isinstance(part, dict) and part.get("type") == "text":
                    text = text + part.get("text", "")
    return text


# Remove ```json ... ``` fences in case the model added them.
def strip_code_fence(text):
    text = text.strip()
    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]
        if text.endswith("```"):
            text = text[:-3]
    return text.strip()


# Turn the model's text into a checked result dictionary:
# {"findings": [ {severity, issue, suggestion}, ... ], "remark": "..."}
# Returns None if the JSON is invalid or has the wrong shape.
def parse_ai_answer(text):
    try:
        answer = json.loads(strip_code_fence(text))
    except (json.JSONDecodeError, TypeError):
        say("  The AI answer was not valid JSON. Continuing with the manual results.")
        return None

    if not isinstance(answer, dict) or not isinstance(answer.get("findings"), list):
        say("  The AI answer did not have a findings list. Continuing with the manual results.")
        return None

    findings = []
    skipped = 0
    for item in answer["findings"]:
        # every finding must have all three fields as text
        good = isinstance(item, dict)
        if good:
            for field in ["severity", "issue", "suggestion"]:
                if not isinstance(item.get(field), str) or item.get(field).strip() == "":
                    good = False
        if good:
            severity = item["severity"].strip().lower()
            if severity not in VALID_SEVERITIES:
                severity = "medium"
            findings.append({
                "severity": severity,
                "issue": item["issue"].strip(),
                "suggestion": item["suggestion"].strip()
            })
        else:
            skipped = skipped + 1
    if skipped > 0:
        say("  Skipped " + str(skipped) + " AI finding(s) with missing fields.")

    remark = answer.get("remark", "")
    if not isinstance(remark, str):
        remark = ""
    return {"findings": findings, "remark": remark.strip()}


# Read the short error message Google sends back with an HTTP error.
def read_error_message(http_error):
    try:
        details = json.loads(http_error.read().decode("utf-8"))
        # Google sometimes wraps the error object in a list
        if isinstance(details, list):
            details = details[0]
        message = details["error"]["message"]
    except Exception:
        message = "(no details)"
    return message[:200]


# Send the screenshot to Gemini and return the checked result, or None.
# Any problem (no key, no internet, timeout, bad file, bad JSON) prints a
# short message and returns None. This function never crashes the program.
def review_screenshot(path, page_name, change_summary=""):
    messages.clear()
    api_key = get_api_key()
    if api_key == "":
        say("  AI step skipped: the " + API_KEY_ENV_VAR + " environment variable is not set.")
        return None

    mime_type = check_screenshot(path)
    if mime_type is None:
        return None

    try:
        with open(path, "rb") as file:
            image_bytes = file.read()
    except OSError:
        say("  Could not read the screenshot file. Skipping the AI step.")
        return None

    body = {
        "model": MODEL_NAME,
        "input": [
            {"type": "text", "text": build_prompt(page_name, change_summary)},
            {"type": "image",
             "data": base64.b64encode(image_bytes).decode("ascii"),
             "mime_type": mime_type}
        ],
        "response_format": {
            "type": "text",
            "mime_type": "application/json",
            "schema": RESPONSE_SCHEMA
        }
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST"
    )

    say("  Asking the AI to review the screenshot (up to " + str(TIMEOUT_SECONDS) + " seconds)...")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code in [401, 403]:
            say("  AI step failed: the API key was rejected (HTTP " + str(error.code) + ").")
        elif error.code == 429:
            say("  AI step failed: too many requests or quota used up (HTTP 429).")
        else:
            say("  AI step failed: the server answered with HTTP " + str(error.code) + ".")
        say("  Server message: " + read_error_message(error))
        return None
    except urllib.error.URLError as error:
        if isinstance(error.reason, TimeoutError):
            say("  AI step failed: no answer within " + str(TIMEOUT_SECONDS) + " seconds.")
        else:
            say("  AI step failed: no internet connection or the server could not be reached.")
        return None
    except TimeoutError:
        say("  AI step failed: no answer within " + str(TIMEOUT_SECONDS) + " seconds.")
        return None
    except (json.JSONDecodeError, UnicodeDecodeError):
        say("  AI step failed: the server reply was not valid JSON.")
        return None
    except Exception as error:
        # last safety net so the AI step can never crash the program
        say("  AI step failed (" + type(error).__name__ + "). Continuing with the manual results.")
        return None

    if not isinstance(response_data, dict):
        say("  AI step failed: unexpected reply from the server.")
        return None
    text = extract_text(response_data)
    if text == "":
        say("  AI step failed: the reply did not contain any text.")
        return None
    return parse_ai_answer(text)
