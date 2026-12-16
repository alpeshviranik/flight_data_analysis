import json
import os
import random
from datetime import date, timedelta
from .cities import CITIES

FIELDS = ["date", "origin_city", "destination_city",
          "flight_duration_secs", "number_of_passengers_on_board"]

def generate_record(cities, dirty_probability, rng):
    origin = rng.choice(cities)
    destination = rng.choice([city for city in cities if city != origin])
    record = {
        "date": (date.today() - timedelta(days=rng.randint(0, 365))).isoformat(),
        "origin_city": origin,
        "destination_city": destination,
        "flight_duration_secs": rng.randint(1800, 64800),
        "number_of_passengers_on_board": rng.randint(1, 350)
    }
    if rng.random() < dirty_probability:
        for field in rng.sample(FIELDS, rng.randint(1, len(FIELDS))):
            record[field] = None
    return record

def generate_flight_files(output_dir, file_count=5000, min_records=50,
                          max_records=100, min_cities=100, max_cities=200,
                          dirty_min=0.005, dirty_max=0.01, seed=None):
    if file_count < 1 or min_records < 1 or max_records < min_records:
        raise ValueError("Invalid file or record count configuration")
    if min_cities < 2 or max_cities < min_cities:
        raise ValueError("Invalid city-count configuration")
    if not (0 <= dirty_min <= dirty_max <= 1):
        raise ValueError("Dirty probabilities must be between 0 and 1")

    rng = random.Random(seed)
    city_count = rng.randint(min_cities, min(max_cities, len(CITIES)))
    cities = rng.sample(CITIES, city_count)
    dirty_probability = rng.uniform(dirty_min, dirty_max)
    month = date.today().strftime("%m-%y")
    folder = os.path.join(output_dir, month)
    os.makedirs(folder, exist_ok=True)
    total_records = total_dirty = 0

    for number in range(1, file_count + 1):
        file_origin = rng.choice(cities)
        records = [generate_record(cities, dirty_probability, rng)
                   for _ in range(rng.randint(min_records, max_records))]
        total_records += len(records)
        total_dirty += sum(1 for row in records if any(row[f] is None for f in FIELDS))
        safe_city = file_origin.lower().replace(" ", "_")
        filename = "{}-{}-flights-{:05d}.json".format(month, safe_city, number)
        with open(os.path.join(folder, filename), "w", encoding="utf-8") as output:
            json.dump(records, output, indent=2)

    return {"output_directory": folder, "files_created": file_count,
            "cities_created": city_count, "dirty_probability_used": round(dirty_probability, 6),
            "records_created": total_records, "dirty_records_created": total_dirty}
