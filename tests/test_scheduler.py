"""Tests for the scheduler module."""

import pytest
import os

from schedule_optimizer.data_loader import load_relatives, load_transport_modes
from schedule_optimizer.scheduler import (
    build_initial_schedule,
    get_day_window,
    get_max_visits,
    get_available_time_slots,
)
from schedule_optimizer.models import WEEKDAYS, WEEKEND_DAYS


class TestHelperFunctions:
    """Test scheduler helper functions."""

    def test_weekday_window(self):
        start, end = get_day_window("Mon")
        assert start == 1080  # 18:00
        assert end == 1260    # 21:00

    def test_weekend_window(self):
        start, end = get_day_window("Sat")
        assert start == 600   # 10:00
        assert end == 1260    # 21:00

    def test_max_weekday_visits(self):
        assert get_max_visits("Mon") == 2
        assert get_max_visits("Fri") == 2

    def test_max_weekend_visits(self):
        assert get_max_visits("Sat") == 3
        assert get_max_visits("Sun") == 3

    def test_available_time_slots_empty_day(self):
        slots = get_available_time_slots("Mon", [], 60)
        # Weekday: 18:00-21:00 with 60min meeting
        # Valid starts: 18:00, 18:15, ..., 20:00
        assert len(slots) > 0
        assert slots[0] == 1080  # 18:00
        assert all(s + 60 <= 1260 for s in slots)


class TestBuildInitialSchedule:
    """Test the constructive heuristic."""

    def setup_method(self):
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        rel_path = os.path.join(data_dir, "relatives.csv")
        trans_path = os.path.join(data_dir, "transport.csv")
        if os.path.exists(rel_path) and os.path.exists(trans_path):
            self.relatives = load_relatives(rel_path)
            self.transport_modes = load_transport_modes(trans_path)
            self.has_data = True
        else:
            self.has_data = False

    def test_all_relatives_scheduled(self):
        if not self.has_data:
            pytest.skip("Data files not found")
        schedule = build_initial_schedule(self.relatives, self.transport_modes)
        assert len(schedule.visits) == 10

    def test_unique_relatives(self):
        if not self.has_data:
            pytest.skip("Data files not found")
        schedule = build_initial_schedule(self.relatives, self.transport_modes)
        names = [v.relative.name for v in schedule.visits]
        assert len(set(names)) == 10  # All unique

    def test_daily_limits_respected(self):
        if not self.has_data:
            pytest.skip("Data files not found")
        schedule = build_initial_schedule(self.relatives, self.transport_modes)

        for day in WEEKDAYS:
            assert schedule.get_day_count(day) <= 2

        for day in WEEKEND_DAYS:
            assert schedule.get_day_count(day) <= 3

    def test_time_windows_respected(self):
        if not self.has_data:
            pytest.skip("Data files not found")
        schedule = build_initial_schedule(self.relatives, self.transport_modes)

        for visit in schedule.visits:
            window_start, window_end = get_day_window(visit.day)
            assert visit.start_time >= window_start
            assert visit.end_time <= window_end

    def test_positive_score(self):
        if not self.has_data:
            pytest.skip("Data files not found")
        schedule = build_initial_schedule(self.relatives, self.transport_modes)
        assert schedule.final_score > 0
