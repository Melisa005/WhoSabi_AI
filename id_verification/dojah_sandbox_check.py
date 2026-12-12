"""dojah_sandbox_check.py  (Lesson 8)

Calls the Dojah SANDBOX with the official test NIN, builds one full name from
the response, and compares it with the name typed on a profile using
name_matcher.match_names().

SANDBOX ONLY. Fake test data only. No real NINs, ever.

Setup (once):
    pip install requests python-dotenv rapidfuzz
    Create a file called .env next to this script containing:
        DOJAH_APP_ID=your_app_id_here
        DOJAH_SECRET_KEY=your_secret_key_here
    Make sure .env is listed in .gitignore so it is never uploaded.

Run:
    python dojah_sandbox_check.py "Chinedu O." --offline   # no internet, fake response
    python dojah_sandbox_check.py "Chinedu O."             # real call to the sandbox
"""
import argparse
import json
import os
import sys

import requests
from dotenv import load_dotenv

from name_matcher import match_names

load_dotenv()  # reads the .env file into environment variables

BASE_URL = "https://sandbox.dojah.io"   # sandbox. Do NOT change to the live URL.
ENDPOINT = "/api/v1/kyc/nin"            # basic NIN lookup (from Dojah docs)
ALLOWED_TEST_NINS = {"70123456789"}     # the official sandbox test NIN

# Words that might hold name parts in the response. Dojah's exact field names
# must be CONFIRMED by printing the response (Lesson 2). Edit this list if needed.
NAME_KEYS = ["first_name", "firstname", "middle_name", "middlename",
             "last_name", "lastname", "surname"]

# A FAKE response used only for --offline testing of OUR code.  
# This is NOT Dojah's guaranteed format.
OFFLINE_FAKE_RESPONSE = {
    "entity": {"first_name": "CHINEDU", "middle_name": "EMEKA", "last_name": "OKAFOR"}
}


def lookup_nin(nin):
    """Call the sandbox and return the response as a Python dict."""
    if nin not in ALLOWED_TEST_NINS:
        sys.exit("Demo rule: only the official sandbox test NIN is allowed.")

    secret = os.environ.get("DOJAH_SECRET_KEY")
    app_id = os.environ.get("DOJAH_APP_ID")
    if not secret or not app_id:
        sys.exit("Missing DOJAH_SECRET_KEY or DOJAH_APP_ID. Check your .env file.")

    response = requests.get(
        BASE_URL + ENDPOINT,
        headers={"Authorization": secret, "AppId": app_id},  # secret sent as-is, no "Bearer"
        params={"nin": nin},
        timeout=20,
    )

    if response.status_code == 200:
        return response.json()
    explanations = {
        400: "Bad request: a parameter is missing or malformed.",
        401: "Unauthorized: check the secret key and AppId (no 'Bearer' prefix).",
        424: "Provider data source unavailable: wait a bit and retry.",
        429: "Too many requests: slow down and retry later.",
    }
    sys.exit(f"Dojah returned {response.status_code}. "
             f"{explanations.get(response.status_code, 'Unexpected error.')}")


def build_full_name(entity):
    """Join whatever name parts are present into one string."""
    parts = [str(entity[k]) for k in NAME_KEYS if entity.get(k)]
    if not parts:
        raise ValueError("No name fields found. Keys in response: " + ", ".join(entity.keys()))
    return " ".join(parts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile_name", help="the name typed on the profile")
    parser.add_argument("--nin", default="70123456789", help="sandbox test NIN only")
    parser.add_argument("--offline", action="store_true", help="use a fake response, no internet")
    args = parser.parse_args()

    data = OFFLINE_FAKE_RESPONSE if args.offline else lookup_nin(args.nin)
    entity = data.get("entity", data)

    print("Keys in the response:", sorted(entity.keys()))   # confirm the field names here
    verified_name = build_full_name(entity)
    print("Verified (test) name:", verified_name)

    result = match_names(args.profile_name, verified_name)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
