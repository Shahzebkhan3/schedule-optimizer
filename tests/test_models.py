"""Tests for the models module."""

import pytest
from schedule_optimizer.models import Relative, TransportMode, Visit, Schedule, VALID_DAYS


class TestRelative:
    """Test the Relative data class."""

    def setup_method(self):
        self.relative = Relative(
            name="Relative_1",
            district="Gangnam-gu",
            lat=37.4979,
            lon=127.0276,
            preferred_days=["Mon", "Thu"],
            preferred_time_start=1080,  # 18:00
            preferred_time_end=1200,    # 20:00
            bonus=10,
            meeting_duration=60,
        )

    def test_creation(self):
        assert self.relative.name == "Relative_1"
        assert self.relative.district == "Gangnam-gu"
        assert self.relative.bonus == 10
        assert self.relative.meeting_duration == 60

    def test_is_preferred_day_true(self):
        assert self.relative.is_preferred_day("Mon") is True
        assert self.relative.is_preferred_day("Thu") is True

    def test_is_preferred_day_false(self):
        assert self.relative.is_preferred_day("Tue") is False
        assert self.relative.is_preferred_day("Sun") is False

    def test_is_preferred_time_true(self):
        assert self.relative.is_preferred_time(1080) is True   # 18:00
        assert self.relative.is_preferred_time(1140) is True   # 19:00

    def test_is_preferred_time_false(self):
        assert self.relative.is_preferred_time(1200) is False  # 20:00 (end boundary)
        assert self.relative.is_preferred_time(1020) is False  # 17:00

    def test_get_happiness_full_bonus(self):
        # Preferred day + preferred time = full bonus
        assert self.relative.get_happiness("Mon", 1080) == 10

    def test_get_happiness_half_bonus(self):
        # Non-preferred day = half bonus
        assert self.relative.get_happiness("Tue", 1080) == 5.0
        # Preferred day but wrong time = half bonus
        assert self.relative.get_happiness("Mon", 1200) == 5.0


class TestTransportMode:
    """Test the TransportMode data class."""

    def setup_method(self):
        self.bus = TransportMode(name="Bus", speed_kmh=40, cost_per_km=2, transfer_time_min=5)
        self.walking = TransportMode(name="Walking", speed_kmh=5, cost_per_km=0, transfer_time_min=0)

    def test_compute_travel_time(self):
        # Bus: 5 + (10/40)*60 = 5 + 15 = 20 minutes
        assert self.bus.compute_travel_time(10.0) == pytest.approx(20.0)

    def test_compute_travel_cost(self):
        # Bus: 10 * 2 = 20
        assert self.bus.compute_travel_cost(10.0) == pytest.approx(20.0)

    def test_walking_no_cost(self):
        assert self.walking.compute_travel_cost(1.0) == 0.0

    def test_walking_travel_time(self):
        # Walking: 0 + (1/5)*60 = 12 minutes
        assert self.walking.compute_travel_time(1.0) == pytest.approx(12.0)


class TestVisit:
    """Test the Visit data class."""

    def test_time_strings(self):
        relative = Relative("R1", "D", 0, 0, ["Mon"], 1080, 1200, 10, 60)
        visit = Visit(relative=relative, day="Mon", start_time=1080, end_time=1140)
        assert visit.start_time_str() == "18:00"
        assert visit.end_time_str() == "19:00"

    def test_transport_name_none(self):
        relative = Relative("R1", "D", 0, 0, ["Mon"], 1080, 1200, 10, 60)
        visit = Visit(relative=relative, day="Mon", start_time=1080, end_time=1140)
        assert visit.transport_name() == "Start"


class TestSchedule:
    """Test the Schedule data class."""

    def setup_method(self):
        self.schedule = Schedule()
        r1 = Relative("Relative_1", "D1", 0, 0, ["Mon"], 1080, 1200, 10, 60)
        r2 = Relative("Relative_2", "D2", 0, 0, ["Mon"], 1080, 1200, 8, 60)
        self.schedule.visits = [
            Visit(relative=r1, day="Mon", start_time=1080, end_time=1140, happiness=10),
            Visit(relative=r2, day="Mon", start_time=1140, end_time=1200, happiness=8),
        ]

    def test_get_visits_by_day(self):
        assert len(self.schedule.get_visits_by_day("Mon")) == 2
        assert len(self.schedule.get_visits_by_day("Tue")) == 0

    def test_get_day_count(self):
        assert self.schedule.get_day_count("Mon") == 2
        assert self.schedule.get_day_count("Fri") == 0

    def test_is_relative_scheduled(self):
        assert self.schedule.is_relative_scheduled("Relative_1") is True
        assert self.schedule.is_relative_scheduled("Relative_5") is False

    def test_get_all_scheduled_days(self):
        assert self.schedule.get_all_scheduled_days() == ["Mon"]
