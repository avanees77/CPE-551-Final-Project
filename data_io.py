"""AAI/CPE/EE 551 Smart Parking — input validation and CSV loading."""

from datetime import datetime
from pathlib import Path

import pandas as pd

from models import ParkingLot, ParkingSnapshot


class ParkingDataError(ValueError):
    """Describe a missing, unreadable, or invalid parking dataset."""


def read_required_csv(path: Path, columns: set[str]) -> pd.DataFrame:
    """Read a nonempty CSV and report file or schema errors with its name."""
    try:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ParkingDataError(f"Could not read {path}: {error}") from error
    missing = columns - set(frame.columns)
    if missing:
        raise ParkingDataError(f"{path}: missing columns {', '.join(sorted(missing))}.")
    if frame.empty:
        raise ParkingDataError(f"{path}: no data rows.")
    return frame


def load_parking_data(data_dir: Path) -> tuple[dict[str, ParkingLot], list[ParkingSnapshot]]:
    """Read and validate lot configuration and historical occupancy."""
    lots_path = data_dir / "lots.csv"
    snapshots_path = data_dir / "occupancy.csv"
    lot_rows = read_required_csv(lots_path, {"lot_id", "capacity", "rate_cents"})
    observations = read_required_csv(snapshots_path, {"lot_id", "timestamp", "occupied"})
    lots = {}
    for number, row in enumerate(lot_rows.itertuples(index=False), 2):
        try:
            lot = ParkingLot(row.lot_id.strip(), int(row.capacity), int(row.rate_cents))
            if lot.lot_id in lots:
                raise ValueError(f"duplicate lot ID {lot.lot_id}")
            lots[lot.lot_id] = lot
        except ValueError as error:
            raise ParkingDataError(f"{lots_path}, row {number}: {error}") from error

    snapshots = []
    seen = set()
    for number, row in enumerate(observations.itertuples(index=False), 2):
        try:
            lot = lots.get(row.lot_id.strip())
            if lot is None:
                raise ValueError(f"unknown lot ID {row.lot_id!r}")
            timestamp = datetime.strptime(row.timestamp, "%Y-%m-%d %H:%M")
            if timestamp.minute != 0:
                raise ValueError("occupancy snapshots must be taken on the hour")
            key = (lot.lot_id, timestamp)
            if key in seen:
                raise ValueError(f"duplicate snapshot for {lot.lot_id} at {timestamp}")
            # Validate before updating the duplicate index.
            snapshots.append(ParkingSnapshot(lot, timestamp, int(row.occupied)))
            seen.add(key)
        except ValueError as error:
            raise ParkingDataError(f"{snapshots_path}, row {number}: {error}") from error
    return lots, snapshots
