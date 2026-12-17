"""AAI/CPE/EE 551 Smart Parking — model, CSV and forecast regression tests."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from analysis import fit_hourly_profile, forecast_day, latest_availability, snapshots_to_frame
from analysis import validate_forecast
from data_io import ParkingDataError, load_parking_data
from models import ParkingLot, ParkingSnapshot

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize(("minutes", "fee"), [(1, 350), (60, 350), (61, 700), (0, None), (-1, None)])
def test_fee_boundaries(minutes, fee):
    """Verify started-hour billing and rejection of nonpositive stays."""
    lot = ParkingLot("A", 10, 350)
    start = datetime(2026, 12, 12, 23, 30)
    end = start + timedelta(minutes=minutes)
    if fee is None:
        with pytest.raises(ValueError, match="later than entry"):
            lot.fee_cents(start, end)
    else:
        assert lot.fee_cents(start, end) == fee


def test_latest_snapshot_and_full_capacity():
    """Select the newest observation and verify full-lot calculations."""
    lot = ParkingLot("A", 10, 350)
    morning = datetime(2026, 12, 12, 9)
    full = ParkingSnapshot(lot, morning + timedelta(hours=1), 10)
    frame = snapshots_to_frame([full, ParkingSnapshot(lot, morning, 3)])
    latest = latest_availability(frame).iloc[0]
    assert len(full) == 10
    assert latest.available == 0
    assert latest.utilization == 1


def test_missing_csv(tmp_path):
    """Explain which required file cannot be read."""
    with pytest.raises(ParkingDataError, match=r"lots\.csv"):
        load_parking_data(tmp_path)


@pytest.mark.parametrize(("timeline", "message"), [
    ("A,2026-12-12 09:00,11\n", "capacity"),
    ("A,2026-12-12 09:00,2\nA,2026-12-12 09:00,3\n", "duplicate snapshot"),
    ("B,2026-12-12 09:00,2\n", "unknown lot ID"),
    ("A,2026-12-12 09:30,2\n", "taken on the hour"),
    ("A,12/12/2026 9:00,2\n", "does not match format"),
])
def test_invalid_csv_records(tmp_path, timeline, message):
    """Reject invalid observation rows and describe their issue."""
    (tmp_path / "lots.csv").write_text("lot_id,capacity,rate_cents\nA,10,350\n")
    (tmp_path / "occupancy.csv").write_text("lot_id,timestamp,occupied\n" + timeline)
    with pytest.raises(ParkingDataError, match=message):
        load_parking_data(tmp_path)


def test_profile_and_holdout():
    """Verify hourly mean, peak hour, chronology and bundled-data coverage."""
    lot = ParkingLot("A", 10, 350)
    start = datetime(2026, 11, 2, 9)
    frame = snapshots_to_frame([
        ParkingSnapshot(lot, start, 2),
        ParkingSnapshot(lot, start + timedelta(days=7), 4),
        ParkingSnapshot(lot, start + timedelta(hours=1), 8),
    ])
    forecast = forecast_day(fit_hourly_profile(frame), "A", 0)
    assert forecast.predicted_utilization.tolist() == pytest.approx([0.3, 0.8])
    assert forecast.loc[forecast.predicted_utilization.idxmax(), "hour"] == 10
    with pytest.raises(ValueError, match="No observations"):
        forecast_day(fit_hourly_profile(frame), "A", 1)

    _, snapshots = load_parking_data(DATA)
    errors, covered, total = validate_forecast(snapshots_to_frame(snapshots))
    assert covered == total == 196
    assert 0 <= errors < 0.08

@pytest.mark.parametrize("minutes, expected_fee", [
    (120, 700),
    (121, 1050),
    (1440, 8400),
    (1500, 8750)
])
def test_extended_parking_fee(minutes, expected_fee):
    lot = ParkingLot("A", 10, 350)
    start = datetime(2026, 12, 12, 9)
    end = start + timedelta(minutes=minutes)

    assert lot.fee_cents(start, end) == expected_fee

@pytest.mark.parametrize("occupied, available, utilization", [
    (0, 10, 0.0),
    (5, 5, 0.5),
    (9, 1, 0.9)
])
def test_parking_availability(occupied, available, utilization):
    lot = ParkingLot("A", 10, 350)
    time = datetime(2026, 12, 12, 9)
    snapshot = ParkingSnapshot(lot, time, occupied)
    frame = snapshots_to_frame([snapshot])
    latest = latest_availability(frame).iloc[0]

    assert latest.available == available
    assert latest.utilization == pytest.approx(utilization)

@pytest.mark.parametrize("occupied", [-1, 11])
def test_invalid_occupancy(occupied):
    lot = ParkingLot("A", 10, 350)
    time = datetime(2026, 12, 12, 9)

    with pytest.raises(ValueError):
        ParkingSnapshot(lot, time, occupied)


@pytest.mark.parametrize(("lot_file", "message"), [
    ("lot_id,capacity\nA,10\n", "missing columns"),
    ("lot_id,capacity,rate_cents\n", "no data rows"),
    ("lot_id,capacity,rate_cents\nA,10,350\nA,20,400\n", "duplicate lot ID"),
])
def test_invalid_lot_file(tmp_path, lot_file, message):
    """Reject lots.csv files with missing columns, no rows or a repeated lot ID."""
    (tmp_path / "lots.csv").write_text(lot_file)
    (tmp_path / "occupancy.csv").write_text("lot_id,timestamp,occupied\nA,2026-12-12 09:00,2\n")
    with pytest.raises(ParkingDataError, match=message):
        load_parking_data(tmp_path)


@pytest.mark.parametrize(("lot_id", "capacity", "rate"), [("", 10, 350), ("A", 0, 350), ("A", 10, -1)])
def test_lot_rules(lot_id, capacity, rate):
    """Refuse a lot with an empty ID, zero capacity or a negative rate."""
    with pytest.raises(ValueError, match="requires an ID"):
        ParkingLot(lot_id, capacity, rate)

def test_multiple_lot_availability():
    """Check the latest availability for two parking lots."""
    campus = ParkingLot("CAMPUS", 120, 350)
    station = ParkingLot("STATION", 80, 450)
    time = datetime(2026, 12, 12, 9)

    snapshots = [
        ParkingSnapshot(campus, time, 60),
        ParkingSnapshot(station, time, 30),
        ParkingSnapshot(campus, time + timedelta(hours=1), 90)
    ]

    frame = snapshots_to_frame(snapshots)
    latest = latest_availability(frame)

    assert latest.lot_id.tolist() == ["CAMPUS", "STATION"]
    assert latest.available.tolist() == [30, 50]

def test_forecast_by_lot_and_weekday():
    """Check forecasts separately for each lot and weekday."""
    lot_a = ParkingLot("A", 10, 350)
    lot_b = ParkingLot("B", 10, 450)
    monday = datetime(2026, 11, 2, 9)

    snapshots = [
        ParkingSnapshot(lot_a, monday, 2),
        ParkingSnapshot(lot_b, monday, 8),
        ParkingSnapshot(lot_a, monday + timedelta(days=1), 6)
    ]

    frame = snapshots_to_frame(snapshots)
    profile = fit_hourly_profile(frame)

    assert forecast_day(profile, "A", 0).predicted_utilization.iloc[0] == pytest.approx(0.2)
    assert forecast_day(profile, "B", 0).predicted_utilization.iloc[0] == pytest.approx(0.8)
    assert forecast_day(profile, "A", 1).predicted_utilization.iloc[0] == pytest.approx(0.6)

def test_partial_forecast_coverage():
    """Check forecast accuracy when some hours have no history."""
    lot = ParkingLot("A", 10, 350)
    start = datetime(2026, 11, 2, 9)

    snapshots = [
        ParkingSnapshot(lot, start, 2),
        ParkingSnapshot(lot, start + timedelta(days=7), 5),
        ParkingSnapshot(lot, start + timedelta(days=7, hours=1), 8)
    ]

    frame = snapshots_to_frame(snapshots)
    error, covered, total = validate_forecast(frame)

    assert covered == 1
    assert total == 2
    assert error == pytest.approx(0.3)

def test_invalid_numeric_csv_value(tmp_path):
    """Check whether invalid occupancy reports the correct row."""
    (tmp_path / "lots.csv").write_text(
        "lot_id,capacity,rate_cents\nA,10,350\n"
    )

    (tmp_path / "occupancy.csv").write_text(
        "lot_id,timestamp,occupied\n"
        "A,2026-12-12 09:00,2\n"
        "A,2026-12-12 10:00,abc\n"
    )

    with pytest.raises(ParkingDataError, match=r"occupancy\.csv, row 3"):
        load_parking_data(tmp_path)