# Gemini 3 Fan-Out Query Extractor

Extract the web search queries that Gemini generates behind the scenes when answering prompts with Google Search grounding enabled. These "fan-out queries" reveal the actual searches Gemini executes to ground its responses — useful for identifying content gaps in SEO.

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

Output is written to `fanout_queries.csv`.

## Output Format

| Column | Description |
|---|---|
| `prompt` | The original prompt sent to Gemini |
| `query_index` | 1-based index of the query within that prompt (0 if none found) |
| `web_search_query` | The fan-out search query Gemini executed |

Example:

```csv
prompt,query_index,web_search_query
best CRM software for small businesses,1,best CRM for small business 2025
best CRM software for small businesses,2,top rated CRM software small business
best CRM software for small businesses,3,CRM software comparison small business
```

## Configuration

Edit the variables at the top of `extract_fanout_queries.py`:

| Variable | Default | Description |
|---|---|---|
| `MODEL` | `gemini-3-pro-preview` | Gemini model to use |
| `PROMPTS_FILE` | `prompts.txt` | Input file path |
| `OUTPUT_FILE` | `fanout_queries.csv` | Output CSV path |
| `DELAY_BETWEEN_CALLS` | `0.5` | Seconds between API calls (rate limiting) |

## Cost Notes

- Gemini 3 charges for Grounding with Google Search (billing started January 5, 2026)
- Each prompt makes one API call with search grounding enabled
- Check current pricing at [Google AI pricing](https://ai.google.dev/pricing)
- Start with a small `prompts.txt` to estimate costs before running at scale

## Background

Google's Gemini (powering AI Mode) averages ~9 fan-out queries per prompt. Understanding these queries lets SEOs identify content gaps — topics their site doesn't cover but AI engines are searching for.

Full context: [How to Create Content Mappings for Fan-Out Queries](https://nectivdigital.com/blog/seo-process-how-to-create-content-mappings-for-fan-out-queries/)
