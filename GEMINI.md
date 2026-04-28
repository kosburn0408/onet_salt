# Georgia HDCL & O*NET Registry Project

This project focuses on building a CASE v1.0 compliant JSON registry (specifically for the Georgia 2026 High Demand Career List) by merging labor market metrics from Excel/CSV sources with O*NET occupational data.

## Project Overview

The system automates the lifecycle of occupational data:
1.  **Ingestion:** Fetches master occupational data from the O*NET API v2.0.
2.  **Transformation:** Converts raw CSV data into CASE-compliant JSON structures (`CFDocument`, `CFItem`, `CFAssociation`).
3.  **Enrichment:** Merges regional labor market metrics (wages, growth, education) from curated Excel files into the occupation fragments.
4.  **Visualization:** Provides a web-based dashboard (`viewer/`) to browse and audit the final High Demand Career Lists.

## Architecture & Key Components

### Core Data Flows
- **`fetch_onet_master.py`**: Connects to `api-v2.onetcenter.org` to retrieve the latest O*NET occupations and saves them to a master CSV with deterministic UUIDs.
- **`convert_to_case_json.py`**: Transforms the master occupational CSV into a baseline CASE JSON registry.
- **`HDCL/`**: Contains the logic for the High Demand Career List (HDCL).
    - `batch_link_regions.py`: The primary engine for processing 14 regional CSV files, linking them to the master registry, and injecting metrics from `hdcl_data_elements.xlsx`.
    - `create_statewide_links.py`: Generates the statewide aggregate CASE registry.
- **`viewer/`**: A React-based interactive dashboard for browsing the generated JSON fragments.

### Data Sources
- **`HDCL/hdcl_data_elements.xlsx`**: Contains 35+ labor market metrics for ~10,000 occupation/region combinations.
- **`HDCL/HDCL_data _descriptions.xlsx`**: Contains semantic definitions for all data columns, which are embedded into the JSON metadata.

## Building and Running

### Prerequisites
- Python 3.x
- Dependencies: `pandas`, `openpyxl`, `requests`

### Key Commands
- **Fetch Master Data:** `python3 fetch_onet_master.py` (Requires O*NET API Key in script)
- **Generate Master Registry:** `python3 convert_to_case_json.py`
- **Process Regional Lists:** `python3 HDCL/batch_link_regions.py`
- **Launch Dashboard:** `python3 viewer/serve.py` (Access at http://localhost:8000/viewer/)

## Development Conventions

### Identifier Strategy
- **Master Registry:** Uses `uuid.uuid5` with namespace `tcsg.georgiacase.org`.
- **HDCL Fragments:** Uses `uuid.uuid5` with regional namespaces (e.g., `atlanta.georgiacase.org`) to prevent collisions across years and regions.
- **Associations:** All regional items are linked to the master O*NET items via `exactMatchOf` associations.

### CASE v1.0 Compliance
All output JSON files in `HDCL/json_output/` follow the CASE (Competencies and Academic Standards Exchange) specification, utilizing `customFields` for non-standard labor market metrics.
