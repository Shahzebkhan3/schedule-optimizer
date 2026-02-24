"""Tests for the scoring module."""

import pytest
from schedule_optimizer.models import Relative, TransportMode, Visit, Schedule
from schedule_optimizer.scoring import score_schedule, compute_happiness, compute_fatigue_penalty


class TestComputeHappiness:
    """Test individual visit happiness calculation."""

    def setup_method(self):
        self.relative = Relative(
            "Relative_1", "Gangnam-gu", 37.4979, 127.0276,
            ["Mon", "Thu"], 1080, 1200, 10, 60,
        )

    def test_full_bonus(self):
        visit = Visit(relative=self.relative, day="Mon", start_time=1080, end_time=1140)
        assert compute_happiness(visit) == 10.0

    def test_half_bonus_wrong_day(self):
        visit = Visit(relative=self.relative, day="Tue", start_time=1080, end_time=1140)
        assert compute_happiness(visit) == 5.0

    def test_half_bonus_wrong_time(self):
        visit = Visit(relative=self.relative, day="Mon", start_time=1200, end_time=1260)
        assert compute_happiness(visit) == 5.0


class TestFatiguePenalty:
    """Test weekend fatigue penalty calculation."""

    def test_no_penalty(self):
        schedule = Schedule()
        r = Relative("R1", "D", 0, 0, ["Sat"], 1080, 1200, 10, 60)
        schedule.visits = [
            Visit(relative=r, day="Sat", start_time=600, end_time=660),
            Visit(relative=r, day="Sat", start_time=720, end_time=780),
        ]
        assert compute_fatigue_penalty(schedule) == 0.0

    def test_penalty_three_saturday_visits(self):
        schedule = Schedule()
        r = Relative("R1", "D", 0, 0, ["Sat"], 1080, 1200, 10, 60)
        schedule.visits = [
            Visit(relative=r, day="Sat", start_time=600, end_time=660),
            Visit(relative=r, day="Sat", start_time=720, end_time=780),
            Visit(relative=r, day="Sat", start_time=840, end_time=900),
        ]
        assert compute_fatigue_penalty(schedule) == 2.0

    def test_penalty_both_weekend_days(self):
        schedule = Schedule()
        r = Relative("R1", "D", 0, 0, ["Sat", "Sun"], 1080, 1200, 10, 60)
        schedule.visits = [
            Visit(relative=r, day="Sat", start_time=600, end_time=660),
            Visit(relative=r, day="Sat", start_time=720, end_time=780),
            Visit(relative=r, day="Sat", start_time=840, end_time=900),
            Visit(relative=r, day="Sun", start_time=600, end_time=660),
            Visit(relative=r, day="Sun", start_time=720, end_time=780),
            Visit(relative=r, day="Sun", start_time=840, end_time=900),
        ]
        assert compute_fatigue_penalty(schedule) == 4.0


class TestScoreSchedule:
    """Test the complete scoring function."""

    def test_basic_scoring(self):
        schedule = Schedule()
        r = Relative("R1", "Gangnam-gu", 37.4979, 127.0276, ["Mon"], 1080, 1200, 10, 60)
        schedule.visits = [
            Visit(relative=r, day="Mon", start_time=1080, end_time=1140,
                  travel_time=0, travel_cost=0),
        ]

        scored = score_schedule(schedule, alpha=0.05, beta=0.02)
        # Full bonus: 10, no travel, no fatigue
        assert scored.final_score == pytest.approx(10.0)
        assert scored.total_happiness == pytest.approx(10.0)

    def test_scoring_with_travel(self):
        schedule = Schedule()
        r = Relative("R1", "Gangnam-gu", 37.4979, 127.0276, ["Mon"], 1080, 1200, 10, 60)
        schedule.visits = [
            Visit(relative=r, day="Mon", start_time=1080, end_time=1140,
                  travel_time=20.0, travel_cost=10.0),
        ]

        scored = score_schedule(schedule, alpha=0.05, beta=0.02)
        # 10 - 0.05*20 - 0.02*10 = 10 - 1.0 - 0.2 = 8.8
        assert scored.final_score == pytest.approx(8.8)

    def test_negative_weights_rejected(self):
        schedule = Schedule()
        with pytest.raises(ValueError):
            score_schedule(schedule, alpha=-0.05, beta=0.02)
