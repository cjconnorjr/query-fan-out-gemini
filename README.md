# Gemini Fan-Out Query Extractor

Python tool that extracts fan-out queries from Google's Gemini API at scale. Queries three Gemini models simultaneously, captures the `web_search_queries` from grounding metadata, and outputs a single CSV mapping every prompt to its fan-out queries across models.

## What It Does

- Reads prompts from a text file and sends each to three Gemini models with Google Search grounding enabled
- Extracts the fan-out queries from `grounding_metadata.web_search_queries` in each API response
- Outputs a CSV with every prompt mapped to its fan-out queries, broken down by model
- Includes a pre-flight health check script that verifies SDK versions, model availability, and deprecation status

## Multi-Model Approach

The script queries three models per prompt to capture how different Gemini variants decompose the same query:

| Model | Type | Free Tier |
|-------|------|-----------|
| `gemini-3.1-pro-preview` | Flagship reasoning model | No |
| `gemini-3-flash-preview` | Fast, cost-efficient | Yes |
| `gemini-3.1-flash-lite-preview` | Lightweight | Yes |

Different models produce different fan-outs for the same prompt. Comparing across all three shows which underlying queries are consistent versus model-specific.

## Health Check

Google's preview models deprecate frequently. Run this before any extraction job:

```bash
python check_updates.py
```

Runs all checks in parallel and verifies:
- `google-genai` SDK is up to date
- Each model is accessible and returning grounding data
- No deprecation notices have been posted for any active model

## Quick Start

**Prerequisites:** Python 3.9+ and a [Gemini API key](https://aistudio.google.com/apikey)

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env → GEMINI_API_KEY=your_key_here
# Edit prompts.txt → one prompt per line
python extract_fanout_queries.py
```

Output: `fanout_queries_multi_model.csv`

## Output Format

| Column | Description |
|--------|-------------|
| `prompt` | Original prompt sent to Gemini |
| `model` | Which Gemini model produced this fan-out |
| `query_index` | Index of the query within that prompt/model pair |
| `web_search_query` | The actual search query Gemini executed |

## Configuration

Top of `extract_fanout_queries.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_IDS` | 3 models listed above | Models to query |
| `PROMPTS_FILE` | `prompts.txt` | Input file |
| `OUTPUT_FILE` | `fanout_queries_multi_model.csv` | Output CSV |
| `DELAY_BETWEEN_CALLS` | `1.0` | Seconds between calls per model |

## Built With

- [Google Gemini API](https://ai.google.dev/gemini-api/docs) (google-genai SDK)
- Python 3
- Claude (Anthropic) for development and iteration
