# Gemini Fan-Out Query Extractor

Extract the web search queries that Gemini generates behind the scenes when answering prompts with Google Search grounding enabled. These "fan-out queries" reveal the actual searches Gemini executes to ground its responses — useful for identifying content gaps in SEO.

The script queries three models in parallel for each prompt — Pro, Flash, and Flash Lite — to capture the full range of fan-out behaviors. Flash-class models likely reflect what Google's AI Overviews use in production (given their speed and cost requirements), making them particularly representative for SEO research. Running all three lets you compare how fan-out patterns differ across model tiers and ensures a more complete set of queries to analyze.

## Prerequisites

- Python 3.9+
- A Gemini API key ([get one here](https://aistudio.google.com/apikey))

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Create your `.env` file:

```bash
cp .env.example .env
```

3. Add your API key to `.env`:

```
GEMINI_API_KEY=your-api-key-here
```

4. Add prompts to `prompts.txt` (one per line):

```
best CRM software for small businesses
how to improve website page speed
what is zero click search and how does it affect SEO
```

## Usage

```bash
python extract_fanout_queries.py
```

Output is written to `fanout_queries_multi_model.csv`.

## Output Format

| Column | Description |
|---|---|
| `prompt` | The original prompt sent to Gemini |
| `model` | The Gemini model that generated the fan-out queries |
| `query_index` | 1-based index of the query within that prompt/model pair (0 if none found) |
| `web_search_query` | The fan-out search query Gemini executed |

Example:

```csv
prompt,model,query_index,web_search_query
best CRM software for small businesses,gemini-3.1-pro-preview,1,best CRM for small business 2025
best CRM software for small businesses,gemini-3.1-pro-preview,2,top rated CRM software small business
best CRM software for small businesses,gemini-3-flash-preview,1,best CRM small business 2025
best CRM software for small businesses,gemini-3.1-flash-lite-preview,1,CRM software comparison small business
```

## Configuration

Edit the variables at the top of `extract_fanout_queries.py`:

| Variable | Default | Description |
|---|---|---|
| `MODEL_IDS` | `[gemini-3.1-pro-preview, gemini-3-flash-preview, gemini-3.1-flash-lite-preview]` | List of Gemini models to query |
| `PROMPTS_FILE` | `prompts.txt` | Input file path |
| `OUTPUT_FILE` | `fanout_queries_multi_model.csv` | Output CSV path |
| `DELAY_BETWEEN_CALLS` | `1.0` | Seconds between API calls (rate limiting) |

## Cost Notes

- Gemini 3 charges for Grounding with Google Search (billing started January 5, 2026)
- Each prompt makes one API call with search grounding enabled
- Check current pricing at [Google AI pricing](https://ai.google.dev/pricing)
- Start with a small `prompts.txt` to estimate costs before running at scale

## Background

Google's Gemini (powering AI Mode) averages ~9 fan-out queries per prompt. Understanding these queries lets SEOs identify content gaps — topics their site doesn't cover but AI engines are searching for.

Full context: [How to Create Content Mappings for Fan-Out Queries](https://nectivdigital.com/blog/seo-process-how-to-create-content-mappings-for-fan-out-queries/)

## Maintenance

Run the health check script periodically to verify everything is working before a full run:

```bash
python check_updates.py
```

This checks three things: whether your `google-genai` package is up to date, whether each model in `MODEL_IDS` is accessible and returning grounding metadata, and whether Google's models page contains any deprecation notices for the models you're using.

**Why this matters:** Google's preview models deprecate frequently — sometimes within weeks of release. Running the health check catches broken models before you kick off a large batch job and waste API credits.

If a model is deprecated, update the `MODEL_IDS` list in `extract_fanout_queries.py` with the replacement model ID listed in Google's deprecation notice. The deprecation notice typically includes a migration path and a cutoff date.

If the `google-genai` package is outdated, upgrade it with:

```bash
pip install --upgrade google-genai
```

SDK updates occasionally fix grounding metadata parsing bugs, so keeping the package current reduces the chance of silent data loss (calls succeeding but returning empty `web_search_queries`).
