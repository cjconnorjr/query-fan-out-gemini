"""
Health check script for the Gemini Fan-Out Query Extractor.

Checks:
  1. google-genai package version (installed vs. latest)
  2. Each model in MODEL_IDS — accessibility and grounding metadata
  3. Google's models page for deprecation notices

All three checks run concurrently; model calls within check 2 also run in parallel.
"""

import importlib.metadata
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ── ANSI colours ─────────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
RESET  = "\033[0m"

ok   = f"{GREEN}✔{RESET}"
fail = f"{RED}✘{RESET}"
warn = f"{YELLOW}⚠{RESET}"

# ── Model list (keep in sync with extract_fanout_queries.py) ─────────────────
MODEL_IDS = [
    "gemini-3.1-pro-preview",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite-preview",
]

# ── Models page config ────────────────────────────────────────────────────────
MODELS_PAGE = "https://ai.google.dev/gemini-api/docs/models"
# Only keywords that mean the model itself is being retired.
# "migrate" is intentionally excluded — "migrate to model X" would be a false positive.
DEPRECATION_KEYWORDS = ["deprecated", "shut down", "deprecation", "end of life"]

# ── Load API key ─────────────────────────────────────────────────────────────
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

# ─────────────────────────────────────────────────────────────────────────────
# Worker functions (no printing — return results only)
# ─────────────────────────────────────────────────────────────────────────────

def check_package():
    """Returns (installed_version, latest_version, status)."""
    try:
        installed = importlib.metadata.version("google-genai")
    except importlib.metadata.PackageNotFoundError:
        return (None, None, "not_installed")

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "index", "versions", "google-genai"],
            capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        latest = None
        for line in output.splitlines():
            if "Available versions:" in line:
                versions_part = line.split("Available versions:")[-1].strip()
                latest = versions_part.split(",")[0].strip()
                break
            if "LATEST:" in line:
                latest = line.split("LATEST:")[-1].strip()
                break

        if not latest:
            return (installed, None, "unknown_latest")

        status = "ok" if installed == latest else "outdated"
        return (installed, latest, status)

    except Exception as e:
        return (installed, None, f"error:{e}")


def check_model(model, client, config):
    """Returns (model, status) where status is 'ok' | 'no_grounding' | 'error:<msg>'."""
    try:
        response = client.models.generate_content(
            model=model,
            contents="What are the best project management tools in 2026?",
            config=config,
        )
        for candidate in response.candidates:
            if (candidate.grounding_metadata and
                    candidate.grounding_metadata.web_search_queries):
                return (model, "ok")
        return (model, "no_grounding")
    except Exception as e:
        return (model, f"error:{str(e)[:120]}")


def check_deprecation():
    """Returns (page_fetched, results) where results is a list of (model, flagged, message)."""
    try:
        resp = requests.get(MODELS_PAGE, timeout=15)
        page_text = resp.text.lower()
    except Exception as e:
        return (False, [], f"Could not fetch {MODELS_PAGE}: {e}")

    results = []
    for model in MODEL_IDS:
        model_lower = model.lower()
        if page_text.find(model_lower) == -1:
            results.append((model, "missing", None))
            continue

        pos = 0
        flagged_msg = None
        while True:
            idx = page_text.find(model_lower, pos)
            if idx == -1:
                break
            after_model = page_text[idx + len(model_lower):idx + len(model_lower) + 300]
            for keyword in DEPRECATION_KEYWORDS:
                if keyword in after_model:
                    snippet = page_text[max(0, idx - 80):idx + 300].replace("\n", " ").strip()
                    flagged_msg = f"'{model}' — found '{keyword}' after model name: ...{snippet}..."
                    break
            if flagged_msg:
                break
            pos = idx + 1

        if flagged_msg:
            results.append((model, "flagged", flagged_msg))
        else:
            results.append((model, "ok", None))

    return (True, results, None)


# ─────────────────────────────────────────────────────────────────────────────
# Run all checks concurrently
# ─────────────────────────────────────────────────────────────────────────────
print("Running all checks in parallel...\n")

pkg_future        = None
model_futures     = {}
deprecation_future = None

if API_KEY:
    client = genai.Client(api_key=API_KEY)
    grounding_tool = types.Tool(google_search=types.GoogleSearch())
    config = types.GenerateContentConfig(tools=[grounding_tool])

# ThreadPoolExecutor with enough workers for all concurrent tasks:
# 1 (package) + 3 (models) + 1 (deprecation) = 5
with ThreadPoolExecutor(max_workers=5) as executor:
    pkg_future = executor.submit(check_package)
    deprecation_future = executor.submit(check_deprecation)

    if API_KEY:
        for model in MODEL_IDS:
            model_futures[model] = executor.submit(check_model, model, client, config)

# Collect results
pkg_installed, pkg_latest, pkg_status = pkg_future.result()
dep_fetched, dep_results, dep_error   = deprecation_future.result()

model_results = {}
if API_KEY:
    for model, future in model_futures.items():
        _, status = future.result()
        model_results[model] = status
else:
    for model in MODEL_IDS:
        model_results[model] = "error:no API key"

# ─────────────────────────────────────────────────────────────────────────────
# Print results
# ─────────────────────────────────────────────────────────────────────────────

# 1. Package
print("=" * 60)
print("1. Package Version Check")
print("=" * 60)

if pkg_status == "not_installed":
    print(f"   {fail} google-genai is not installed")
else:
    print(f"   Installed : {pkg_installed}")
    if pkg_latest:
        print(f"   Latest    : {pkg_latest}")
    if pkg_status == "ok":
        print(f"   {ok} Package is up to date")
    elif pkg_status == "outdated":
        print(f"   {warn} Newer version available!")
        print(f"      Run: pip install --upgrade google-genai")
    elif pkg_status == "unknown_latest":
        print(f"   {warn} Could not determine latest version from pip output")
    else:
        print(f"   {warn} {pkg_status}")

print()

# 2. Models
print("=" * 60)
print("2. Model Accessibility Check")
print("=" * 60)

if not API_KEY:
    print(f"   {fail} GEMINI_API_KEY not found in .env — skipping model checks")
else:
    for model, status in model_results.items():
        if status == "ok":
            print(f"   {ok} {model} — accessible, grounding metadata returned")
        elif status == "no_grounding":
            print(f"   {warn} {model} — accessible, but no web_search_queries in grounding metadata")
        else:
            print(f"   {fail} {model} — {status}")

print()

# 3. Deprecation
print("=" * 60)
print("3. Deprecation Notice Check")
print("=" * 60)

deprecation_warnings = []

if dep_error and not dep_fetched:
    print(f"   {warn} {dep_error}")
    deprecation_warnings.append(dep_error)
else:
    for model, status, msg in dep_results:
        if status == "ok":
            print(f"   {ok} {model} — no deprecation notices found")
        elif status == "missing":
            note = f"'{model}' not found on the models page — may be very new or renamed"
            print(f"   {warn} {note}")
            deprecation_warnings.append(note)
        elif status == "flagged":
            print(f"   {warn} {msg}")
            deprecation_warnings.append(msg)

print()

# ─────────────────────────────────────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────────────────────────────────────
print("=" * 60)
print("Summary")
print("=" * 60)

# Package
if pkg_status == "ok":
    print(f"   {ok} Package    : google-genai is up to date ({pkg_installed})")
elif pkg_status == "outdated":
    print(f"   {warn} Package    : google-genai {pkg_installed} installed, newer version available")
    print(f"              Run: pip install --upgrade google-genai")
else:
    print(f"   {fail} Package    : google-genai not installed or version check failed")

# Models
print()
print("   Models:")
for model, status in model_results.items():
    if status == "ok":
        print(f"   {ok}  {model}")
    elif status == "no_grounding":
        print(f"   {warn}  {model} — accessible but returned no grounding metadata")
    else:
        print(f"   {fail}  {model} — {status}")

# Deprecation
print()
if deprecation_warnings:
    print(f"   {warn} Deprecation warnings ({len(deprecation_warnings)}):")
    for w in deprecation_warnings:
        print(f"      - {w}")
else:
    print(f"   {ok} Deprecation : No deprecation notices detected")

print()
