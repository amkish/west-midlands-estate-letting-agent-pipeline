# Property Prospect Pipeline

A small Python data pipeline for scraping, cleaning, validating, and exporting property prospect data.

Right now this repo is centered on one active source:

- `OnTheMarket` branch listings for estate and letting agents in the `West Midlands`

The pipeline collects raw branch data, standardises contact fields, scores lead quality, flags likely duplicates, and exports the final dataset to CSV, Excel, SQLite, and a quality report.

## What This Repo Does

The workflow is:

1. Scrape branch records from OnTheMarket.
2. Enrich each branch from its detail page.
3. Save the raw output to `data/raw/`.
4. Clean and normalise the data.
5. Flag duplicate records.
6. Apply simple validation rules.
7. Export processed outputs to CSV, Excel, SQLite, and a quality report.

## Current Scope

The repo currently includes:

- one scraper: `src/scrape/scrape_onthemarket_agents.py`
- one active config: `config/onthemarket_agents.yaml`
- one pipeline entrypoint: `src/pipeline/run_pipeline.py`

Some generated outputs already exist in `data/`, but those folders are ignored by Git in `.gitignore`.

## Project Structure

```text
property-prospect-pipeline/
├── config/
│   └── onthemarket_agents.yaml
├── data/
│   ├── raw/
│   ├── processed/
│   └── database/
├── logs/
├── outputs/
├── src/
│   ├── scrape/
│   │   ├── helpers.py
│   │   └── scrape_onthemarket_agents.py
│   ├── transform/
│   │   ├── clean_data.py
│   │   └── deduplicate.py
│   ├── validate/
│   │   ├── quality_report.py
│   │   └── validate_data.py
│   ├── load/
│   │   ├── export_excel.py
│   │   └── load_sqlite.py
│   └── pipeline/
│       └── run_pipeline.py
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.11+ recommended
- `pip`
- internet access when running the scraper

Python dependencies are listed in `requirements.txt`:

- `requests`
- `beautifulsoup4`
- `pandas`
- `openpyxl`
- `PyYAML`
- `lxml`

## Quick Start

Create or activate a virtual environment:

```zsh
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```zsh
pip install -r requirements.txt
```

## Configuration

The active config file is:

```text
config/onthemarket_agents.yaml
```

It controls:

- the source name and target region
- the page range to scrape
- raw and processed output paths
- the SQLite table name used by the pipeline

Default outputs are:

- raw CSV: `data/raw/onthemarket_agents_raw.csv`
- clean CSV: `data/processed/clean_onthemarket_agents.csv`
- Excel: `data/processed/clean_onthemarket_agents.xlsx`
- SQLite DB: `data/database/property_prospect_pipeline.db`
- quality report: `data/processed/data_quality_report_onthemarket_agents.csv`

## Running The Scraper

Run the OnTheMarket scraper with the module path:

```zsh
python -m src.scrape.scrape_onthemarket_agents
```

This will:

- scrape the West Midlands branch directory pages
- open each branch detail page
- extract branch-level contact data such as phone, postcode, website redirect URL, and description
- write the raw dataset to `data/raw/onthemarket_agents_raw.csv`

Note:

- Use `python -m ...` rather than `python src/...`
- the scraper imports from `src`, so the module form is the reliable way to run it

## Running The Full Pipeline

After generating the raw CSV, run:

```zsh
python -m src.pipeline.run_pipeline config/onthemarket_agents.yaml
```

This will:

- load the raw CSV
- clean and normalise text, phone, website, email, city, and region fields
- assign lead quality scores and bands
- flag likely duplicates
- apply validation status labels
- export final outputs to CSV, Excel, SQLite, and a data quality report

## Data Flow

### 1. Scrape

`src/scrape/scrape_onthemarket_agents.py`

Key raw fields:

- `business_name`
- `business_type`
- `address_raw`
- `city`
- `region`
- `postcode`
- `phone`
- `email`
- `website`
- `listing_url`
- `source_name`
- `description`
- `scrape_date`

### 2. Clean

`src/transform/clean_data.py`

Adds:

- `business_name_clean`
- `phone_clean`
- `website_clean`
- `email_clean`
- `city_clean`
- `region_clean`
- `missing_contact_flag`
- `lead_quality_score`
- `lead_quality_band`
- `target_sector`
- `target_region`

### 3. Deduplicate

`src/transform/deduplicate.py`

Adds:

- `record_hash`
- `duplicate_flag`

The hash is based on:

- cleaned business name
- cleaned website
- postcode

### 4. Validate

`src/validate/validate_data.py`

Adds:

- `validation_status`

Validation statuses are:

- `Valid`
- `Review`
- `Weak`
- `Rejected`

## Quality Logic

Lead quality is currently score-based:

- `+2` if business name is present
- `+2` if phone is present
- `+2` if website is present
- `+2` if email is present
- `+1` if postcode is present
- `+1` if description is present

Lead quality bands:

- `High` for score `>= 8`
- `Medium` for score `>= 5`
- `Low` for score `< 5`

Duplicate detection is hash-based and validation works as follows:

- missing business name -> `Rejected`
- missing contact plus very low score -> `Weak`
- duplicate record -> `Review`
- otherwise -> `Valid`

## Outputs

When the full pipeline runs successfully, you should end up with:

- `data/raw/onthemarket_agents_raw.csv`
- `data/processed/clean_onthemarket_agents.csv`
- `data/processed/clean_onthemarket_agents.xlsx`
- `data/processed/data_quality_report_onthemarket_agents.csv`
- `data/database/property_prospect_pipeline.db`

The SQLite table name comes from the config and is currently:

```text
onthemarket_agents
```

## Example Current Dataset Snapshot

The existing processed output in this repo currently shows:

- `504` total rows
- `497` valid rows
- `7` review rows
- `7` duplicate rows
- `0` missing-phone rows
- `504` missing-email rows
- `1` missing-website row

These numbers will change whenever the scraper is rerun.

## Notes And Limitations

- The scraper is currently source-specific, not a generic framework for multiple portals.
- Public email addresses are often not exposed by the source, so `email` may remain blank for many rows.
- Website values from OnTheMarket are stored as redirect URLs exposed by the source site.
- Data folders are gitignored, so rerunning the pipeline will update local outputs without affecting version control.
- There are no automated tests in the repo yet.

## Useful Commands

Activate the virtual environment:

```zsh
source .venv/bin/activate
```

Run the scraper:

```zsh
python -m src.scrape.scrape_onthemarket_agents
```

Run the processing pipeline:

```zsh
python -m src.pipeline.run_pipeline config/onthemarket_agents.yaml
```

## Next Improvements

If you want to extend this repo, the most natural next steps are:

- add more source configs and scraper modules
- add automated tests for transform and validation logic
- resolve OnTheMarket redirect URLs to final domains if needed
- add logging around scraper failures and retries
- add a CLI wrapper for scrape and pipeline tasks
