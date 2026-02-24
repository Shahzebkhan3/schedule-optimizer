"""Tests for the data_loader module."""

import pytest
import os
import tempfile

from schedule_optimizer.data_loader import (
    load_relatives, load_transport_modes,
    parse_time_to_minutes, validate_days,
)
from schedule_optimizer.exceptions import (
    DataFileNotFoundError,
    InvalidDataFormatError,
    InvalidTimeFormatError,
)


class TestParseTime:
    """Test time parsing with regex validation."""

    def test_valid_time(self):
        assert parse_time_to_minutes("18:00") == 1080
        assert parse_time_to_minutes("21:00") == 1260
        assert parse_time_to_minutes("00:00") == 0
        assert parse_time_to_minutes("10:30") == 630

    def test_invalid_time_format(self):
        with pytest.raises(InvalidTimeFormatError):
            parse_time_to_minutes("8:00")

        with pytest.raises(InvalidTimeFormatError):
            parse_time_to_minutes("abc")

        with pytest.raises(InvalidTimeFormatError):
            parse_time_to_minutes("18-00")


class TestValidateDays:
    """Test day validation with regex."""

    def test_valid_days(self):
        assert validate_days("Mon, Thu", "test.csv", 1) == ["Mon", "Thu"]
        assert validate_days("Sat", "test.csv", 1) == ["Sat"]

    def test_invalid_days(self):
        with pytest.raises(InvalidDataFormatError):
            validate_days("Monday, Thursday", "test.csv", 1)

        with pytest.raises(InvalidDataFormatError):
            validate_days("", "test.csv", 1)


class TestLoadRelatives:
    """Test CSV loading of relatives data."""

    def test_load_valid_file(self):
        # Use the actual project data file
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        filepath = os.path.join(data_dir, "relatives.csv")
        if os.path.exists(filepath):
            relatives = load_relatives(filepath)
            assert len(relatives) == 10
            assert relatives[0].name == "Relative_1"
            assert relatives[0].bonus == 10

    def test_file_not_found(self):
        with pytest.raises(DataFileNotFoundError):
            load_relatives("nonexistent_file.csv")

    def test_invalid_data(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("name,district,lat,lon,preferred_days,preferred_time,bonus,meeting_duration\n")
            f.write("BadName,Gangnam-gu,37.4979,127.0276,\"Mon, Thu\",18:00-20:00,10,60\n")
            temp_path = f.name

        try:
            with pytest.raises(InvalidDataFormatError):
                load_relatives(temp_path)
        finally:
            os.unlink(temp_path)


class TestLoadTransport:
    """Test CSV loading of transport data."""

    def test_load_valid_file(self):
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        filepath = os.path.join(data_dir, "transport.csv")
        if os.path.exists(filepath):
            modes = load_transport_modes(filepath)
            assert len(modes) == 4
            assert modes[0].name == "Bus"

    def test_file_not_found(self):
        with pytest.raises(DataFileNotFoundError):
            load_transport_modes("nonexistent_file.csv")
