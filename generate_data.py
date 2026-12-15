"""AAI/CPE/EE 551 Smart Parking — reproducible AI-generated demo dataset."""

import csv
from datetime import datetime, timedelta
from pathlib import Path
from random import Random

LOTS = (("CAMPUS", 120, 350, 11), ("STATION", 80, 450, 9))
HOURS = range(7, 21)
DAYS = 42


def generate_data(output: Path) -> None:
    """Write fee schedules and six weeks of hourly synthetic counts."""
    rng = Random(551)
    start = datetime(2026, 10, 26)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "lots.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("lot_id", "capacity", "rate_cents"))
        writer.writerows((lot_id, capacity, rate) for lot_id, capacity, rate, _ in LOTS)
    with (output / "occupancy.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("lot_id", "timestamp", "occupied"))
        for offset in range(DAYS):
            date = start + timedelta(days=offset)
            for hour in HOURS:
                for lot_id, capacity, _, weekday_peak in LOTS:
                    weekend = date.weekday() >= 5
                    # Weekend demand is lower and peaks later in the morning.
                    peak = 12 if weekend else weekday_peak
                    daily_peak = 0.57 if weekend else 0.92
                    fraction = max(0.12, daily_peak - 0.105 * abs(hour - peak))
                    occupied = round(capacity * (fraction + rng.uniform(-0.055, 0.055)))
                    writer.writerow((lot_id, date.replace(hour=hour).strftime("%Y-%m-%d %H:%M"),
                                     max(0, min(capacity, occupied))))


if __name__ == "__main__":
    generate_data(Path(__file__).resolve().parent / "data")
