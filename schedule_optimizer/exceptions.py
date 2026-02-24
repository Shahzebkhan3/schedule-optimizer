"""
Custom exception classes for the Minseo Festival-Week Visit Planner.

Provides specific, descriptive error types for every failure scenario
in the application, enabling precise error handling and clear user feedback.
"""


class PlannerError(Exception):
    """Base exception for all planner-specific errors."""

    def __init__(self, message="An error occurred in the planner."):
        self.message = message
        super().__init__(self.message)


class DataFileNotFoundError(PlannerError):
    """Raised when a required CSV data file is missing."""

    def __init__(self, filepath):
        self.filepath = filepath
        message = f"Data file not found: '{filepath}'. Please ensure the file exists."
        super().__init__(message)


class InvalidDataFormatError(PlannerError):
    """Raised when CSV data fails validation (missing fields, bad format)."""

    def __init__(self, filepath, row_number=None, detail=""):
        self.filepath = filepath
        self.row_number = row_number
        location = f" at row {row_number}" if row_number else ""
        message = f"Invalid data format in '{filepath}'{location}: {detail}"
        super().__init__(message)


class InvalidTimeFormatError(PlannerError):
    """Raised when a time string does not match HH:MM pattern."""

    def __init__(self, time_string):
        self.time_string = time_string
        message = (
            f"Invalid time format: '{time_string}'. "
            f"Expected HH:MM format (e.g., '18:00')."
        )
        super().__init__(message)


class ScheduleGenerationError(PlannerError):
    """Raised when the scheduler cannot produce a valid schedule."""

    def __init__(self, detail=""):
        message = f"Failed to generate a valid schedule: {detail}"
        super().__init__(message)


class InvalidMenuSelectionError(PlannerError):
    """Raised when user enters an invalid menu option."""

    def __init__(self, selection, valid_range="1-6"):
        self.selection = selection
        message = (
            f"Invalid menu selection: '{selection}'. "
            f"Please enter a number between {valid_range}."
        )
        super().__init__(message)


class InvalidWeightError(PlannerError):
    """Raised when user provides non-numeric or negative alpha/beta values."""

    def __init__(self, weight_name, value):
        self.weight_name = weight_name
        self.value = value
        message = (
            f"Invalid value for {weight_name}: '{value}'. "
            f"Must be a non-negative number."
        )
        super().__init__(message)
