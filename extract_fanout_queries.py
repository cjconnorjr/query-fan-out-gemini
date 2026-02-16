"""
Gemini 3 Fan-Out Query Extractor

Extracts the web search queries that Gemini generates behind the scenes
when answering prompts with Google Search grounding enabled.
"""

import csv
import os
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

# ── Configuration ───────────────────────────────────────────────────────────
MODEL = "gemini-3-pro-preview"
PROMPTS_FILE = "prompts.txt"
OUTPUT_FILE = "fanout_queries.csv"
DELAY_BETWEEN_CALLS = 0.5  # seconds

# ── Load API key ────────────────────────────────────────────────────────────
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("Error: GEMINI_API_KEY not found.")
    print("Create a .env file with: GEMINI_API_KEY=your-api-key-here")
    print("Get a key at: https://aistudio.google.com/apikey")
    sys.exit(1)

# ── Read prompts ────────────────────────────────────────────────────────────
if not os.path.exists(PROMPTS_FILE):
    print(f"Error: {PROMPTS_FILE} not found.")
    print("Create it with one prompt per line.")
    sys.exit(1)

with open(PROMPTS_FILE, "r", encoding="utf-8") as f:
    prompts = [line.strip() for line in f if line.strip()]

if not prompts:
    print(f"Error: {PROMPTS_FILE} is empty.")
    sys.exit(1)

print(f"Loaded {len(prompts)} prompts from {PROMPTS_FILE}")
print(f"Model: {MODEL}")
print(f"Output: {OUTPUT_FILE}")
print()

# ── Set up Gemini client ────────────────────────────────────────────────────
client = genai.Client(api_key=API_KEY)
grounding_tool = types.Tool(google_search=types.GoogleSearch())
config = types.GenerateContentConfig(tools=[grounding_tool])

# ── Process prompts ─────────────────────────────────────────────────────────
all_rows = []
total_queries = 0

for i, prompt in enumerate(prompts, start=1):
    print(f"[{i}/{len(prompts)}] {prompt}")

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=config,
        )

        # Extract fan-out queries from all candidates
        queries = []
        for candidate in response.candidates:
            if candidate.grounding_metadata and candidate.grounding_metadata.web_search_queries:
                queries.extend(candidate.grounding_metadata.web_search_queries)

        # Deduplicate while preserving order
        seen = set()
        unique_queries = []
        for q in queries:
            if q not in seen:
                seen.add(q)
                unique_queries.append(q)

        if unique_queries:
            for idx, query in enumerate(unique_queries, start=1):
                all_rows.append((prompt, idx, query))
            total_queries += len(unique_queries)
            print(f"  -> {len(unique_queries)} queries extracted")
        else:
            all_rows.append((prompt, 0, ""))
            print("  -> No queries found")

    except Exception as e:
        all_rows.append((prompt, 0, ""))
        print(f"  -> Error: {e}")

    # Rate limiting (skip delay after last prompt)
    if i < len(prompts):
        time.sleep(DELAY_BETWEEN_CALLS)

# ── Write CSV ───────────────────────────────────────────────────────────────
with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["prompt", "query_index", "web_search_query"])
    writer.writerows(all_rows)

print()
print(f"Done! Results saved to {OUTPUT_FILE}")
print(f"  Total prompts:  {len(prompts)}")
print(f"  Total queries:  {total_queries}")
if prompts:
    print(f"  Avg per prompt: {total_queries / len(prompts):.1f}")
