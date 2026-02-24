"""
Exporter module for the Minseo Festival-Week Visit Planner.

Handles writing the optimized schedule to output files and
maintaining a history log of generated schedules.
"""

import json
import os
from datetime import datetime

from .models import Schedule, VALID_DAYS
from .decorators import log_call


@log_call
def export_schedule(schedule: Schedule, filepath: str = "output/schedule.txt"):
    """
    Export the optimized schedule to a text file.

    Writes a clean, readable format including day, start time,
    end time, relative, transport mode, and all totals.

    Args:
        schedule: The Schedule object to export.
        filepath: Output file path.
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("MINSEO'S OPTIMIZED WEEKLY VISIT SCHEDULE\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")

        # Header
        f.write(
            f"{'Day':<6} {'Start':<7} {'End':<7} {'Relative':<14} "
            f"{'District':<16} {'Transport':<10} {'Travel(min)':<12} "
            f"{'Cost':<8} {'Happiness':<10}\n"
        )
        f.write("-" * 90 + "\n")

        # Visits by day
        for day in VALID_DAYS:
            day_visits = sorted(
                schedule.get_visits_by_day(day),
                key=lambda v: v.start_time,
            )
            for visit in day_visits:
                f.write(
                    f"{visit.day:<6} {visit.start_time_str():<7} "
                    f"{visit.end_time_str():<7} {visit.relative.name:<14} "
                    f"{visit.relative.district:<16} {visit.transport_name():<10} "
                    f"{visit.travel_time:<12.1f} {visit.travel_cost:<8.2f} "
                    f"{visit.happiness:<10.1f}\n"
                )
            if day_visits:
                f.write("-" * 90 + "\n")

        # Totals
        f.write("\n")
        f.write("=" * 50 + "\n")
        f.write("SCHEDULE SUMMARY\n")
        f.write("=" * 50 + "\n")
        f.write(f"  Total Happiness:    {schedule.total_happiness:.1f}\n")
        f.write(f"  Total Travel Time:  {schedule.total_travel_time:.1f} minutes\n")
        f.write(f"  Total Travel Cost:  {schedule.total_travel_cost:.2f}\n")
        f.write(f"  Fatigue Penalty:    {schedule.fatigue_penalty:.1f}\n")
        f.write(f"  Final Score:        {schedule.final_score:.2f}\n")
        f.write("-" * 50 + "\n")
        f.write(f"  Iterations:         {schedule.iterations}\n")
        f.write(f"  Runtime:            {schedule.runtime_seconds:.2f} seconds\n")
        f.write("=" * 50 + "\n")

    print(f"[EXPORT] Schedule saved to {filepath}")


@log_call
def export_schedule_json(schedule: Schedule, filepath: str = "output/schedule.json"):
    """
    Export the schedule as a JSON file.

    Uses the dynamically-added to_dict() method from the
    metaprogramming module.

    Args:
        schedule: The Schedule object to export.
        filepath: Output file path.
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

    data = schedule.to_dict()

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"[EXPORT] Schedule JSON saved to {filepath}")


@log_call
def append_history(schedule: Schedule, filepath: str = "output/history.log"):
    """
    Append a schedule summary to the history log file.

    Each entry includes a timestamp and key metrics, allowing
    the user to track schedule improvements over multiple runs.

    Args:
        schedule: The Schedule object to log.
        filepath: History log file path.
    """
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)

    with open(filepath, "a", encoding="utf-8") as f:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(
            f"[{timestamp}] Score: {schedule.final_score:.2f} | "
            f"Happiness: {schedule.total_happiness:.1f} | "
            f"Travel: {schedule.total_travel_time:.1f}min / "
            f"Cost: {schedule.total_travel_cost:.2f} | "
            f"Fatigue: {schedule.fatigue_penalty:.1f} | "
            f"Iterations: {schedule.iterations}\n"
        )

    print(f"[EXPORT] History appended to {filepath}")
