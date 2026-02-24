"""
Data loader module for the Minseo Festival-Week Visit Planner.

Handles all file I/O operations: reading relative data and transport
mode data from CSV files, with regex-based validation of every field.

Demonstrates:
- File I/O operations (csv module)
- Regular expressions for data validation
- Custom error handling with specific exception types
"""

import csv
import re
import os

from .models import Relative, TransportMode
from .exceptions import (
    DataFileNotFoundError,
    InvalidDataFormatError,
    InvalidTimeFormatError,
)
from .decorators import log_call, timer

# ─── Regex patterns for data validation ───────────────────────────────────────

# Matches "HH:MM" format (e.g., "18:00", "21:00")
TIME_PATTERN = re.compile(r"^\d{2}:\d{2}$")

# Matches "HH:MM-HH:MM" time range (e.g., "18:00-20:00")
TIME_RANGE_PATTERN = re.compile(r"^(\d{2}:\d{2})-(\d{2}:\d{2})$")

# Matches valid day abbreviations, comma-separated (e.g., "Mon, Thu")
DAY_PATTERN = re.compile(
    r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
    r"(,\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun))*$"
)

# Matches latitude/longitude coordinates (e.g., "37.4979", "127.0276")
COORDINATE_PATTERN = re.compile(r"^-?\d+(\.\d+)?$")

# Matches relative names like "Relative_1", "Relative_10"
RELATIVE_NAME_PATTERN = re.compile(r"^Relative_\d+$")


def parse_time_to_minutes(time_str: str) -> int:
    """
    Convert a HH:MM time string to minutes from midnight.

    Args:
        time_str: Time string in HH:MM format.

    Returns:
        Integer minutes from midnight (e.g., "18:00" -> 1080).

    Raises:
        InvalidTimeFormatError: If the string doesn't match HH:MM.
    """
    time_str = time_str.strip()
    if not TIME_PATTERN.match(time_str):
        raise InvalidTimeFormatError(time_str)

    hours, minutes = time_str.split(":")
    return int(hours) * 60 + int(minutes)


def validate_time_range(time_range_str: str, filepath: str, row: int):
    """
    Validate and parse a time range string like "18:00-20:00".

    Args:
        time_range_str: The time range string to validate.
        filepath: Source file (for error messages).
        row: Row number (for error messages).

    Returns:
        Tuple of (start_minutes, end_minutes).

    Raises:
        InvalidDataFormatError: If the format is invalid.
    """
    time_range_str = time_range_str.strip()
    match = TIME_RANGE_PATTERN.match(time_range_str)
    if not match:
        raise InvalidDataFormatError(
            filepath, row,
            f"Invalid time range format: '{time_range_str}'. "
            f"Expected 'HH:MM-HH:MM'."
        )

    start_str, end_str = match.group(1), match.group(2)
    return parse_time_to_minutes(start_str), parse_time_to_minutes(end_str)


def validate_days(days_str: str, filepath: str, row: int) -> list:
    """
    Validate and parse a comma-separated day string.

    Args:
        days_str: Day string like "Mon, Thu".
        filepath: Source file (for error messages).
        row: Row number (for error messages).

    Returns:
        List of day abbreviations.

    Raises:
        InvalidDataFormatError: If the format is invalid.
    """
    days_str = days_str.strip()
    if not DAY_PATTERN.match(days_str):
        raise InvalidDataFormatError(
            filepath, row,
            f"Invalid day format: '{days_str}'. "
            f"Expected comma-separated days (Mon, Tue, Wed, Thu, Fri, Sat, Sun)."
        )

    return [d.strip() for d in days_str.split(",")]


def validate_coordinate(value: str, field_name: str, filepath: str, row: int) -> float:
    """
    Validate and parse a coordinate value.

    Args:
        value: The coordinate string to validate.
        field_name: Name of the field (for error messages).
        filepath: Source file (for error messages).
        row: Row number (for error messages).

    Returns:
        Float coordinate value.

    Raises:
        InvalidDataFormatError: If the format is invalid.
    """
    value = value.strip()
    if not COORDINATE_PATTERN.match(value):
        raise InvalidDataFormatError(
            filepath, row,
            f"Invalid {field_name}: '{value}'. Expected a numeric coordinate."
        )
    return float(value)


@log_call
@timer
def load_relatives(filepath: str) -> list:
    """
    Load relative data from a CSV file.

    Reads the CSV, validates every field using regex patterns,
    and returns a list of Relative objects.

    Args:
        filepath: Path to the relatives CSV file.

    Returns:
        List of Relative objects.

    Raises:
        DataFileNotFoundError: If the file doesn't exist.
        InvalidDataFormatError: If any field fails validation.
    """
    if not os.path.exists(filepath):
        raise DataFileNotFoundError(filepath)

    relatives = []

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Validate header fields
        required_fields = [
            "name", "district", "lat", "lon",
            "preferred_days", "preferred_time", "bonus", "meeting_duration"
        ]
        if reader.fieldnames is None:
            raise InvalidDataFormatError(filepath, detail="Empty file or missing header row.")

        missing = [field for field in required_fields if field not in reader.fieldnames]
        if missing:
            raise InvalidDataFormatError(
                filepath,
                detail=f"Missing columns: {', '.join(missing)}"
            )

        for row_num, row in enumerate(reader, start=2):
            # Validate relative name
            name = row["name"].strip()
            if not RELATIVE_NAME_PATTERN.match(name):
                raise InvalidDataFormatError(
                    filepath, row_num,
                    f"Invalid relative name: '{name}'. Expected 'Relative_N'."
                )

            # Validate coordinates
            lat = validate_coordinate(row["lat"], "latitude", filepath, row_num)
            lon = validate_coordinate(row["lon"], "longitude", filepath, row_num)

            # Validate and parse preferred days
            preferred_days = validate_days(row["preferred_days"], filepath, row_num)

            # Validate and parse preferred time range
            time_start, time_end = validate_time_range(
                row["preferred_time"], filepath, row_num
            )

            # Validate numeric fields
            try:
                bonus = int(row["bonus"].strip())
            except ValueError:
                raise InvalidDataFormatError(
                    filepath, row_num,
                    f"Invalid bonus: '{row['bonus']}'. Expected an integer."
                )

            try:
                meeting_duration = int(row["meeting_duration"].strip())
            except ValueError:
                raise InvalidDataFormatError(
                    filepath, row_num,
                    f"Invalid meeting duration: '{row['meeting_duration']}'. "
                    f"Expected an integer."
                )

            relative = Relative(
                name=name,
                district=row["district"].strip(),
                lat=lat,
                lon=lon,
                preferred_days=preferred_days,
                preferred_time_start=time_start,
                preferred_time_end=time_end,
                bonus=bonus,
                meeting_duration=meeting_duration,
            )
            relatives.append(relative)

    return relatives


@log_call
@timer
def load_transport_modes(filepath: str) -> list:
    """
    Load transport mode data from a CSV file.

    Args:
        filepath: Path to the transport CSV file.

    Returns:
        List of TransportMode objects.

    Raises:
        DataFileNotFoundError: If the file doesn't exist.
        InvalidDataFormatError: If any field fails validation.
    """
    if not os.path.exists(filepath):
        raise DataFileNotFoundError(filepath)

    transport_modes = []

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        required_fields = ["name", "speed_kmh", "cost_per_km", "transfer_time_min"]
        if reader.fieldnames is None:
            raise InvalidDataFormatError(filepath, detail="Empty file or missing header row.")

        missing = [field for field in required_fields if field not in reader.fieldnames]
        if missing:
            raise InvalidDataFormatError(
                filepath,
                detail=f"Missing columns: {', '.join(missing)}"
            )

        for row_num, row in enumerate(reader, start=2):
            name = row["name"].strip()

            try:
                speed = float(row["speed_kmh"].strip())
                cost = float(row["cost_per_km"].strip())
                transfer = int(row["transfer_time_min"].strip())
            except ValueError as e:
                raise InvalidDataFormatError(
                    filepath, row_num,
                    f"Invalid numeric value: {e}"
                )

            mode = TransportMode(
                name=name,
                speed_kmh=speed,
                cost_per_km=cost,
                transfer_time_min=transfer,
            )
            transport_modes.append(mode)

    return transport_modes
