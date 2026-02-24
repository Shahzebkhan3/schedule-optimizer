"""
Data model classes for the Minseo Festival-Week Visit Planner.

Contains all data structures used throughout the project:
- Relative: stores information about each relative to visit
- TransportMode: stores transport option details
- Visit: represents one scheduled visit with computed details
- Schedule: a complete weekly schedule with scoring totals
"""

from dataclasses import dataclass, field
from typing import List, Optional


# Valid days of the week (used for validation throughout the project)
VALID_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
WEEKEND_DAYS = ["Sat", "Sun"]


@dataclass
class Relative:
    """
    Stores all data about one relative (combines Table 1 and Table 2).

    Attributes:
        name: Identifier like 'Relative_1'
        district: Seoul district name (e.g., 'Gangnam-gu')
        lat: Latitude coordinate
        lon: Longitude coordinate
        preferred_days: List of preferred meeting days (e.g., ['Mon', 'Thu'])
        preferred_time_start: Start of preferred time window in minutes from midnight
        preferred_time_end: End of preferred time window in minutes from midnight
        bonus: Happiness bonus points for visiting this relative
        meeting_duration: Duration of the meeting in minutes
    """

    name: str
    district: str
    lat: float
    lon: float
    preferred_days: List[str]
    preferred_time_start: int  # minutes from midnight (e.g., 18:00 = 1080)
    preferred_time_end: int    # minutes from midnight (e.g., 20:00 = 1200)
    bonus: int
    meeting_duration: int

    def is_preferred_day(self, day: str) -> bool:
        """Check if a given day is one of this relative's preferred days."""
        return day in self.preferred_days

    def is_preferred_time(self, start_time: int) -> bool:
        """
        Check if a given start time falls within the preferred time window.

        Args:
            start_time: Visit start time in minutes from midnight.

        Returns:
            True if the start time is within [preferred_time_start, preferred_time_end).
        """
        return self.preferred_time_start <= start_time < self.preferred_time_end

    def get_happiness(self, day: str, start_time: int) -> float:
        """
        Calculate happiness earned for visiting on a given day and time.

        Full bonus if both preferred day AND preferred time window.
        Half bonus otherwise (but still within allowed hours).
        """
        if self.is_preferred_day(day) and self.is_preferred_time(start_time):
            return self.bonus
        return self.bonus * 0.5

    def __repr__(self):
        return (
            f"Relative(name='{self.name}', district='{self.district}', "
            f"bonus={self.bonus}, duration={self.meeting_duration}min)"
        )


@dataclass
class TransportMode:
    """
    Stores data for one transport mode (Table 3).

    Attributes:
        name: Transport mode name (e.g., 'Bus', 'Train')
        speed_kmh: Travel speed in km/h
        cost_per_km: Cost in currency units per km
        transfer_time_min: Fixed transfer/boarding time in minutes
    """

    name: str
    speed_kmh: float
    cost_per_km: float
    transfer_time_min: int

    def compute_travel_time(self, distance_km: float) -> float:
        """
        Compute total travel time for a given distance.

        Formula: TravelTime = TransferTime + (Distance / Speed) * 60

        Args:
            distance_km: Distance in kilometers.

        Returns:
            Total travel time in minutes.
        """
        if self.speed_kmh <= 0:
            return float('inf')
        return self.transfer_time_min + (distance_km / self.speed_kmh) * 60

    def compute_travel_cost(self, distance_km: float) -> float:
        """
        Compute travel cost for a given distance.

        Formula: TravelCost = Distance * CostPerKm

        Args:
            distance_km: Distance in kilometers.

        Returns:
            Travel cost in currency units.
        """
        return distance_km * self.cost_per_km

    def __repr__(self):
        return (
            f"TransportMode(name='{self.name}', speed={self.speed_kmh}km/h, "
            f"cost={self.cost_per_km}/km)"
        )


@dataclass
class Visit:
    """
    Represents one scheduled visit with all computed details.

    Attributes:
        relative: The Relative being visited
        day: Day of the week (e.g., 'Mon')
        start_time: Start time in minutes from midnight
        end_time: End time in minutes from midnight (start_time + meeting_duration)
        transport_mode: Transport mode used to reach this visit (None for first visit)
        travel_time: Travel time in minutes to reach this visit (0 for first)
        travel_cost: Travel cost to reach this visit (0 for first)
        happiness: Happiness points earned from this visit
    """

    relative: Relative
    day: str
    start_time: int
    end_time: int
    transport_mode: Optional[TransportMode] = None
    travel_time: float = 0.0
    travel_cost: float = 0.0
    happiness: float = 0.0

    def start_time_str(self) -> str:
        """Return start time as HH:MM string."""
        hours = self.start_time // 60
        minutes = self.start_time % 60
        return f"{hours:02d}:{minutes:02d}"

    def end_time_str(self) -> str:
        """Return end time as HH:MM string."""
        hours = self.end_time // 60
        minutes = self.end_time % 60
        return f"{hours:02d}:{minutes:02d}"

    def transport_name(self) -> str:
        """Return transport mode name, or 'Start' if first visit."""
        if self.transport_mode is None:
            return "Start"
        return self.transport_mode.name

    def __repr__(self):
        return (
            f"Visit({self.relative.name} on {self.day} "
            f"{self.start_time_str()}-{self.end_time_str()} "
            f"via {self.transport_name()}, happiness={self.happiness})"
        )


@dataclass
class Schedule:
    """
    A complete weekly schedule with scoring totals.

    Attributes:
        visits: List of all Visit objects in the schedule
        total_happiness: Sum of happiness from all visits
        total_travel_time: Sum of travel time in minutes
        total_travel_cost: Sum of travel costs
        fatigue_penalty: Penalty for weekend days with 3 visits
        final_score: The computed final score
        iterations: Number of iterations used to find this schedule
        runtime_seconds: Total runtime to generate this schedule
    """

    visits: List[Visit] = field(default_factory=list)
    total_happiness: float = 0.0
    total_travel_time: float = 0.0
    total_travel_cost: float = 0.0
    fatigue_penalty: float = 0.0
    final_score: float = 0.0
    iterations: int = 0
    runtime_seconds: float = 0.0

    def get_visits_by_day(self, day: str) -> List[Visit]:
        """Return all visits scheduled on a specific day."""
        return [v for v in self.visits if v.day == day]

    def get_day_count(self, day: str) -> int:
        """Return the number of visits on a specific day."""
        return len(self.get_visits_by_day(day))

    def get_all_scheduled_days(self) -> List[str]:
        """Return a sorted list of days that have at least one visit."""
        days_with_visits = set(v.day for v in self.visits)
        return [d for d in VALID_DAYS if d in days_with_visits]

    def get_scheduled_relative_names(self) -> List[str]:
        """Return list of all relative names in this schedule."""
        return [v.relative.name for v in self.visits]

    def is_relative_scheduled(self, relative_name: str) -> bool:
        """Check if a relative is already in the schedule."""
        return relative_name in self.get_scheduled_relative_names()

    def display_summary(self) -> str:
        """Return a formatted string summary of the schedule totals."""
        lines = [
            "=" * 50,
            "SCHEDULE SUMMARY",
            "=" * 50,
            f"  Total Happiness:    {self.total_happiness:.1f}",
            f"  Total Travel Time:  {self.total_travel_time:.1f} minutes",
            f"  Total Travel Cost:  {self.total_travel_cost:.2f}",
            f"  Fatigue Penalty:    {self.fatigue_penalty:.1f}",
            f"  Final Score:        {self.final_score:.2f}",
            "-" * 50,
            f"  Iterations:         {self.iterations}",
            f"  Runtime:            {self.runtime_seconds:.2f} seconds",
            "=" * 50,
        ]
        return "\n".join(lines)

    def display_schedule(self) -> str:
        """Return a formatted string of the full weekly schedule."""
        lines = [
            "=" * 80,
            "OPTIMIZED WEEKLY SCHEDULE",
            "=" * 80,
            f"{'Day':<6} {'Start':<7} {'End':<7} {'Relative':<14} "
            f"{'District':<16} {'Transport':<10} {'Happiness':<10}",
            "-" * 80,
        ]

        for day in VALID_DAYS:
            day_visits = sorted(
                self.get_visits_by_day(day), key=lambda v: v.start_time
            )
            for visit in day_visits:
                lines.append(
                    f"{visit.day:<6} {visit.start_time_str():<7} "
                    f"{visit.end_time_str():<7} {visit.relative.name:<14} "
                    f"{visit.relative.district:<16} {visit.transport_name():<10} "
                    f"{visit.happiness:<10.1f}"
                )
            if day_visits:
                lines.append("-" * 80)

        lines.append("")
        lines.append(self.display_summary())
        return "\n".join(lines)

    def __repr__(self):
        return (
            f"Schedule(visits={len(self.visits)}, "
            f"score={self.final_score:.2f})"
        )
