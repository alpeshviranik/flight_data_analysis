# Alpesh Virani
# Flight Data Generation, Cleaning and Analysis

A dependency-free Python 3.7+ project that creates synthetic flight JSON files, injects NULL values, cleans records during analysis, and generates destination and passenger-balance reports.

## Project structure

```text
flight_data_project/
├── main.py
├── requirements.txt
├── README.md
└── flight_pipeline/
    ├── __init__.py
    ├── cities.py
    ├── generator.py
    └── analyzer.py
```

## Requirements

- Python 3.7 or newer.
- No external packages. `requirements.txt` is included, but the project uses only the Python standard library.

## Data generation

The default run creates 5,000 JSON files. Each file contains 50–100 flight records. A random pool of 100–150 cities is selected from `flight_pipeline/cities.py` (150 cities are provided).

Each flight record contains:

| Field | Meaning |
|---|---|
| `date` | Flight date in ISO `YYYY-MM-DD` format |
| `origin_city` | Departure city |
| `destination_city` | Arrival city, different from origin |
| `flight_duration_secs` | Duration in seconds |
| `number_of_passengers_on_board` | Passengers carried |

A record has a randomly selected probability between 0.5% and 1% of being dirty. Dirty records have one or more required fields set to JSON `null`.

Output path pattern:

```text
/tmp/flights/<MM-YY>/<MM-YY>-<origin_city>-flights-00001.json
```

A sequence number is added so files for the same origin do not overwrite one another. The city in the filename is a file label; records in the file are independently generated and can have different origins.

## Setup

```bash
python3 --version
python3 -m venv .venv
```

Activate:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Optional dependency installation:

```bash
pip install -r requirements.txt
```

There are no third-party dependencies to install.

## Run the complete pipeline

From the project root:

```bash
python main.py run
```

Defaults:
- Generated JSON input: `/tmp/flights/<MM-YY>/`
- Reports: `./output/`
- Files: 5,000
- Records per file: 50–100
- City pool: 100–150
- Dirty record probability: 0.5%–1%

## Run generation and analysis separately

Generate JSON files:

```bash
# generate json files
python main.py generate

DATA GENERATION RESULT
{
  "output_directory": "/tmp/flights/12-26",
  "files_created": 5000,
  "cities_created": 159,
  "dirty_probability_used": 0.009868,
  "records_created": 376163,
  "dirty_records_created": 3801
}

```

Analyze existing files:

```bash
python main.py analyze --input-dir /tmp/flights --output-dir output
```

The analyzer searches recursively for all `.json` files beneath the input directory.

## Quick test

Before generating all 5,000 files, run a small test:

```bash
python main.py run --files 10 --min-records 5 --max-records 10 --min-cities 10 --max-cities 20 --seed 42 --input-dir ./sample_flights --output-dir ./sample_output
```

## Output reports

The analyzer writes three files:

1. `analysis_summary.json`
   - JSON file count
   - Total, clean, and dirty record counts
   - Analysis runtime in milliseconds
   - Top 25 destinations by arriving passenger count
   - AVG and P95 flight duration for each top destination
   - City with maximum and minimum passenger balance

2. `top_25_destinations.csv`
   - Destination city
   - Total arriving passengers
   - Flight count
   - Average flight duration in seconds
   - P95 flight duration in seconds

3. `passenger_balance_by_city.csv`
   - City
   - Net remaining passenger balance

## Cleaning and metric definitions

A record is dirty if it is not a JSON object, has a missing or NULL required field, has an invalid ISO date, has a nonnumeric duration/passenger count, has a negative duration/passenger count, or has an empty origin/destination. Dirty records are counted but excluded from calculations.

`total_records_processed = clean_records + dirty_records`.

Top destinations are ranked by the **sum of passengers arriving** at each destination, descending. AVG and P95 are calculated from valid flight durations for those destinations. P95 uses linear interpolation: sort the durations and calculate the 95th percentile at index `(N - 1) * 0.95`.

Passenger balance is:

```text
remaining_passengers = arriving_passengers - departing_passengers
```

For each clean flight, subtract its passenger count from the origin and add it to the destination. Positive means net arrivals; negative means net departures. Dirty records are excluded because required values may be missing.

Runtime uses `time.perf_counter()` around the analysis phase. It excludes data generation.

## Example result shape

Exact numbers vary by random generation and machine speed. Example only:

```json
{
  "json_files_processed": 5000,
  "total_records_processed": 375000,
  "clean_records": 372200,
  "dirty_records": 2800,
  "analysis_runtime_ms": 4200.123,
  "maximum_passenger_balance": {
    "city": "Example City A",
    "remaining_passengers": 12500
  },
  "minimum_passenger_balance": {
    "city": "Example City B",
    "remaining_passengers": -11800
  }
}
```

Use the actual `analysis_summary.json` produced by your run for real results.

## Code flow

1. `main.py` reads command-line arguments and chooses `generate`, `analyze`, or `run`.
2. `generator.py` selects the city pool, generates records, injects NULL values, and writes one JSON array per file.
3. `analyzer.py` recursively finds JSON files and reads one file at a time (rather than loading all 5,000 files into memory).
4. It counts dirty records and aggregates valid records by destination and city.
5. It calculates AVG/P95, ranks destinations, finds maximum/minimum passenger balance, and writes JSON/CSV outputs.

## Note about zero-passenger cities

The generator chooses the city pool once per generation run. The current analyzer reports cities that occur in at least one valid flight record. A city with no valid movement is not included in the balance CSV. If the requirement is to list every city in the original pool including cities with zero movements, the city pool should also be saved as a metadata file and loaded by the analyzer.
