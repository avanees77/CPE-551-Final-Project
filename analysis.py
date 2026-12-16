"""AAI/CPE/EE 551 Smart Parking — availability and occupancy forecasting."""

import pandas as pd

from models import ParkingSnapshot

PROFILE_KEYS = ["lot_id", "weekday", "hour"]


def snapshots_to_frame(snapshots: list[ParkingSnapshot]) -> pd.DataFrame:
    """Convert validated snapshots to a time-ordered analytics table."""
    records = [
        {"lot_id": item.lot.lot_id, "timestamp": item.timestamp, "capacity": item.lot.capacity,
         "occupied": len(item), "available": item.available, "utilization": item.utilization}
        for item in snapshots
    ]
    frame = pd.DataFrame.from_records(records).sort_values(["timestamp", "lot_id"])
    return frame.assign(weekday=frame.timestamp.dt.day_of_week, hour=frame.timestamp.dt.hour)


def latest_availability(frame: pd.DataFrame) -> pd.DataFrame:
    """Return the latest observed occupancy for each lot and its timestamp."""
    columns = ["lot_id", "timestamp", "capacity", "occupied", "available", "utilization"]
    return (frame.sort_values("timestamp").drop_duplicates("lot_id", keep="last")
            .sort_values("lot_id")[columns].reset_index(drop=True))


def fit_hourly_profile(frame: pd.DataFrame) -> pd.DataFrame:
    """Estimate occupancy using historical means for each lot, weekday and hour."""
    return (frame.groupby(PROFILE_KEYS, as_index=False)
            .agg(predicted_utilization=("utilization", "mean"),
                 observations=("utilization", "size")))


def forecast_day(profile: pd.DataFrame, lot_id: str, weekday: int) -> pd.DataFrame:
    """Return the hourly forecast for one lot and weekday with recorded history."""
    selection = profile.loc[profile.lot_id.eq(lot_id) & profile.weekday.eq(weekday)]
    if selection.empty:
        raise ValueError("No observations for that lot and weekday.")
    return selection.sort_values("hour").reset_index(drop=True)


def validate_forecast(frame: pd.DataFrame) -> tuple[float, int, int]:
    """Hold out the last seven days and return MAE and forecast coverage."""
    cutoff = frame.timestamp.max().normalize() - pd.Timedelta(days=6)
    history = frame.loc[frame.timestamp.lt(cutoff)]
    holdout = frame.loc[frame.timestamp.ge(cutoff)]
    predictions = holdout.merge(fit_hourly_profile(history), on=PROFILE_KEYS, how="left")
    matched = predictions.dropna(subset=["predicted_utilization"])
    if matched.empty:
        raise ValueError("Historical coverage is insufficient for a week holdout.")
    errors = (matched.utilization - matched.predicted_utilization).abs()
    return float(errors.mean()), len(matched), len(holdout)
