import csv
import json
import os
import time

REQUIRED = ["date", "origin_city", "destination_city",
            "flight_duration_secs", "number_of_passengers_on_board"]

def is_dirty(record):
    return (not isinstance(record, dict) or
            any(field not in record or record[field] is None for field in REQUIRED))

def percentile(values, pct):
    ordered = sorted(values)
    if not ordered:
        return None
    if len(ordered) == 1:
        return float(ordered[0])
    position = (len(ordered) - 1) * pct / 100.0
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction

def analyze_flight_files(input_dir, output_dir, top_n=25):
    started = time.perf_counter()
    paths = []
    for root, _, names in os.walk(input_dir):
        paths.extend(os.path.join(root, name) for name in names if name.lower().endswith(".json"))
    paths.sort()
    if not paths:
        raise FileNotFoundError("No JSON files found under: {}".format(input_dir))

    total = dirty = clean = 0
    durations = {}
    arrivals = {}
    balances = {}

    for path in paths:
        with open(path, "r", encoding="utf-8") as source:
            records = json.load(source)
        if not isinstance(records, list):
            raise ValueError("Expected a JSON array in {}".format(path))
        for row in records:
            total += 1
            if is_dirty(row):
                dirty += 1
                continue
            try:
                duration = float(row["flight_duration_secs"])
                passengers = int(row["number_of_passengers_on_board"])
                origin = str(row["origin_city"]).strip()
                destination = str(row["destination_city"]).strip()
                # Validate ISO date format as part of record quality checks.
                from datetime import datetime
                datetime.strptime(row["date"], "%Y-%m-%d")
                if duration < 0 or passengers < 0 or not origin or not destination:
                    raise ValueError("Invalid field value")
            except (TypeError, ValueError):
                dirty += 1
                continue

            clean += 1
            durations.setdefault(destination, []).append(duration)
            arrivals[destination] = arrivals.get(destination, 0) + passengers
            balances[origin] = balances.get(origin, 0) - passengers
            balances[destination] = balances.get(destination, 0) + passengers

    top = sorted(arrivals.items(), key=lambda item: (-item[1], item[0]))[:top_n]
    destination_rows = []
    top_json = []
    for city, passenger_total in top:
        values = durations[city]
        avg = sum(values) / len(values)
        p95 = percentile(values, 95)
        destination_rows.append([city, passenger_total, len(values), round(avg, 2), round(p95, 2)])
        top_json.append({"destination_city": city, "total_arriving_passengers": passenger_total,
                         "flight_count": len(values), "average_flight_duration_secs": round(avg, 2),
                         "p95_flight_duration_secs": round(p95, 2)})

    if balances:
        maximum = min(balances.items(), key=lambda item: (-item[1], item[0]))
        minimum = min(balances.items(), key=lambda item: (item[1], item[0]))
    else:
        maximum = minimum = (None, None)

    elapsed = (time.perf_counter() - started) * 1000.0
    summary = {
        "input_directory": os.path.abspath(input_dir),
        "json_files_processed": len(paths),
        "total_records_processed": total,
        "clean_records": clean,
        "dirty_records": dirty,
        "analysis_runtime_ms": round(elapsed, 3),
        "top_destination_cities_by_arriving_passengers": top_json,
        "maximum_passenger_balance": {"city": maximum[0], "remaining_passengers": maximum[1]},
        "minimum_passenger_balance": {"city": minimum[0], "remaining_passengers": minimum[1]},
        "passenger_balance_definition": "arrivals minus departures, using clean records only",
        "p95_definition": "linear interpolation"
    }

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "analysis_summary.json"), "w", encoding="utf-8") as output:
        json.dump(summary, output, indent=2)
    with open(os.path.join(output_dir, "top_25_destinations.csv"), "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["destination_city", "total_arriving_passengers", "flight_count",
                         "avg_flight_duration_secs", "p95_flight_duration_secs"])
        writer.writerows(destination_rows)
    with open(os.path.join(output_dir, "passenger_balance_by_city.csv"), "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["city", "remaining_passengers"])
        writer.writerows(sorted(balances.items()))
    return summary
