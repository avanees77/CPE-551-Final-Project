"""AAI/CPE/EE 551 Smart Parking — lot and snapshot models."""

from dataclasses import dataclass
from datetime import datetime, timedelta

HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class ParkingLot:
    """Describe a parking lot and calculate fees in integer cents."""

    lot_id: str
    capacity: int
    rate_cents: int

    def __post_init__(self):
        """Validate capacity and the hourly rate."""
        if not self.lot_id.strip() or self.capacity <= 0 or self.rate_cents < 0:
            raise ValueError("A lot requires an ID, positive capacity, and nonnegative rate.")

    def fee_cents(self, entry: datetime, exit_time: datetime) -> int:
        """Charge the hourly rate for each started hour of a positive stay."""
        duration = exit_time - entry
        if duration.total_seconds() <= 0:
            raise ValueError("Exit must be later than entry.")
        hours, remainder = divmod(duration, HOUR)
        return (hours + bool(remainder)) * self.rate_cents


@dataclass(frozen=True)
class ParkingSnapshot:
    """Pair a configured lot with its occupied spaces at one instant."""

    lot: ParkingLot
    timestamp: datetime
    occupied: int

    def __post_init__(self):
        """Reject occupancy counts outside the lot's physical capacity."""
        if not 0 <= self.occupied <= self.lot.capacity:
            raise ValueError(f"{self.lot.lot_id}: occupancy must be between zero and capacity.")

    def __len__(self) -> int:
        """Return the number of occupied spaces."""
        return self.occupied

    def __str__(self) -> str:
        """Return a readable availability summary."""
        return (f"{self.lot.lot_id}, {self.timestamp:%Y-%m-%d %H:%M}: "
                f"{self.available} available, {self.utilization:.1%} utilized")

    @property
    def available(self) -> int:
        """Return the number of free spaces at this observation."""
        return self.lot.capacity - len(self)

    @property
    def utilization(self) -> float:
        """Return the fraction of spaces occupied."""
        return len(self) / self.lot.capacity
