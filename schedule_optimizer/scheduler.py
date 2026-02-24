"""
Scheduler module for the Minseo Festival-Week Visit Planner.

Contains the two-phase optimization pipeline:
    Phase 1: Constructive heuristic — builds a valid initial schedule
    Phase 2: Simulated annealing — optimizes the schedule iteratively

This module is the heart of the project, implementing the core algorithms
that produce the optimized weekly visit plan.
"""

import random
import math
import copy
import time

from .models import (
    Relative, TransportMode, Visit, Schedule,
    VALID_DAYS, WEEKDAYS, WEEKEND_DAYS,
)
from .distance import haversine
from .scoring import score_schedule
from .decorators import timer, log_call
from .exceptions import ScheduleGenerationError


# ─── Constants ────────────────────────────────────────────────────────────────

# Availability windows (in minutes from midnight)
WEEKDAY_START = 18 * 60   # 18:00 = 1080
WEEKDAY_END = 21 * 60     # 21:00 = 1260
WEEKEND_START = 10 * 60   # 10:00 = 600
WEEKEND_END = 21 * 60     # 21:00 = 1260

# Daily visit limits
MAX_WEEKDAY_VISITS = 2
MAX_WEEKEND_VISITS = 3

# Time slot granularity (minutes)
TIME_SLOT_STEP = 15


# ─── Helper Functions ─────────────────────────────────────────────────────────

def get_day_window(day: str) -> tuple:
    """Return (start, end) availability window in minutes for a given day."""
    if day in WEEKEND_DAYS:
        return WEEKEND_START, WEEKEND_END
    return WEEKDAY_START, WEEKDAY_END


def get_max_visits(day: str) -> int:
    """Return the maximum number of visits allowed on a given day."""
    if day in WEEKEND_DAYS:
        return MAX_WEEKEND_VISITS
    return MAX_WEEKDAY_VISITS


def get_available_time_slots(day: str, existing_visits: list, duration: int) -> list:
    """
    Find all valid start times for a new visit on a given day.

    A start time is valid if:
    - It falls within the day's availability window
    - The visit (start_time + duration) doesn't overlap existing visits
    - The visit ends within the availability window

    Args:
        day: Day of the week.
        existing_visits: List of Visit objects already on this day.
        duration: Meeting duration in minutes.

    Returns:
        List of valid start times (minutes from midnight).
    """
    window_start, window_end = get_day_window(day)
    slots = []

    # Sort existing visits by start time
    sorted_visits = sorted(existing_visits, key=lambda v: v.start_time)

    for start in range(window_start, window_end, TIME_SLOT_STEP):
        end = start + duration

        # Visit must end within the availability window
        if end > window_end:
            continue

        # Check for overlap with existing visits
        overlap = False
        for visit in sorted_visits:
            if start < visit.end_time and end > visit.start_time:
                overlap = True
                break

        if not overlap:
            slots.append(start)

    return slots


def choose_transport(distance_km: float, transport_modes: list) -> TransportMode:
    """
    Choose the best transport mode for a given distance.

    Strategy: Minimize a combined metric of travel time and cost.
    For very short distances (< 0.5 km), prefer walking.
    For short distances (< 2 km), prefer bicycle.
    For longer distances, compare bus and train.

    Args:
        distance_km: Distance in kilometers.
        transport_modes: List of TransportMode objects.

    Returns:
        The best TransportMode for this distance.
    """
    if distance_km < 0.3:
        # Very short distance: walking is most efficient (no transfer time)
        walking = next((m for m in transport_modes if m.name == "Walking"), None)
        if walking:
            return walking

    # Evaluate all modes and pick the one with lowest combined penalty
    best_mode = None
    best_score = float("inf")

    for mode in transport_modes:
        travel_time = mode.compute_travel_time(distance_km)
        travel_cost = mode.compute_travel_cost(distance_km)
        # Combined score: time matters more than cost
        combined = travel_time + 0.5 * travel_cost
        if combined < best_score:
            best_score = combined
            best_mode = mode

    return best_mode


# ─── Phase 1: Constructive Heuristic ─────────────────────────────────────────

@log_call
@timer
def build_initial_schedule(
    relatives: list,
    transport_modes: list,
    alpha: float = 0.05,
    beta: float = 0.02,
) -> Schedule:
    """
    Phase 1: Build an initial valid schedule using a constructive heuristic.

    Strategy:
    1. Sort relatives by constraint level (fewest options first).
    2. For each relative, find the best valid day-time combination.
    3. Place them greedily to maximize immediate happiness minus travel cost.

    Args:
        relatives: List of Relative objects.
        transport_modes: List of TransportMode objects.
        alpha: Travel time weight.
        beta: Travel cost weight.

    Returns:
        A complete Schedule object with baseline score.

    Raises:
        ScheduleGenerationError: If a valid schedule cannot be built.
    """
    schedule = Schedule()
    day_visits = {day: [] for day in VALID_DAYS}

    # Sort relatives by constraint level:
    # 1. Fewest preferred days (most constrained first)
    # 2. Shortest preferred time window
    # 3. Highest bonus (prioritize valuable visits)
    sorted_relatives = sorted(
        relatives,
        key=lambda r: (
            len(r.preferred_days),
            r.preferred_time_end - r.preferred_time_start,
            -r.bonus,
        ),
    )

    for relative in sorted_relatives:
        best_option = None
        best_value = float("-inf")

        # Try all valid days
        for day in VALID_DAYS:
            # Check daily visit limit
            if len(day_visits[day]) >= get_max_visits(day):
                continue

            # Find available time slots
            available_slots = get_available_time_slots(
                day, day_visits[day], relative.meeting_duration
            )

            for start_time in available_slots:
                # Calculate happiness
                happiness = relative.get_happiness(day, start_time)

                # Calculate travel from last visit on this day (if any)
                travel_time = 0.0
                travel_cost = 0.0
                transport = None

                if day_visits[day]:
                    last_visit = max(day_visits[day], key=lambda v: v.end_time)
                    dist = haversine(
                        last_visit.relative.lat, last_visit.relative.lon,
                        relative.lat, relative.lon,
                    )
                    transport = choose_transport(dist, transport_modes)
                    travel_time = transport.compute_travel_time(dist)
                    travel_cost = transport.compute_travel_cost(dist)

                    # Check if travel time fits between visits
                    if last_visit.end_time + travel_time > start_time:
                        continue

                # Value = happiness gain minus travel penalty
                value = happiness - alpha * travel_time - beta * travel_cost

                # Prefer preferred days (tie-breaker)
                if relative.is_preferred_day(day):
                    value += 0.5

                if value > best_value:
                    best_value = value
                    best_option = {
                        "day": day,
                        "start_time": start_time,
                        "transport": transport,
                        "travel_time": travel_time,
                        "travel_cost": travel_cost,
                        "happiness": happiness,
                    }

        if best_option is None:
            raise ScheduleGenerationError(
                f"Could not find a valid slot for {relative.name}. "
                f"Schedule may be overconstrained."
            )

        # Create and add the visit
        visit = Visit(
            relative=relative,
            day=best_option["day"],
            start_time=best_option["start_time"],
            end_time=best_option["start_time"] + relative.meeting_duration,
            transport_mode=best_option["transport"],
            travel_time=best_option["travel_time"],
            travel_cost=best_option["travel_cost"],
            happiness=best_option["happiness"],
        )

        schedule.visits.append(visit)
        day_visits[best_option["day"]].append(visit)

    # Score the complete schedule
    score_schedule(schedule, alpha=alpha, beta=beta)

    return schedule


# ─── Phase 2: Simulated Annealing ────────────────────────────────────────────

def _generate_neighbor(
    schedule: Schedule,
    relatives: list,
    transport_modes: list,
) -> Schedule:
    """
    Generate a neighboring schedule by making one random modification.

    Randomly selects one of four operations:
    1. Swap days between two visits
    2. Change the start time of a visit
    3. Change the transport mode of a visit
    4. Move a visit to a different day

    Args:
        schedule: Current Schedule object.
        relatives: List of all Relative objects.
        transport_modes: List of TransportMode objects.

    Returns:
        A new Schedule object (deep copy with one modification).
    """
    neighbor = copy.deepcopy(schedule)
    operation = random.choice(["swap_days", "change_time", "change_transport", "move_day"])

    if operation == "swap_days" and len(neighbor.visits) >= 2:
        _swap_days(neighbor)
    elif operation == "change_time":
        _change_time(neighbor)
    elif operation == "change_transport":
        _change_transport(neighbor, transport_modes)
    else:
        _move_to_different_day(neighbor, transport_modes)

    # Recompute travel for affected days
    _recompute_travel(neighbor, transport_modes)

    return neighbor


def _swap_days(schedule: Schedule):
    """Swap the assigned days of two randomly chosen visits."""
    v1, v2 = random.sample(schedule.visits, 2)

    # Check if swap would violate daily limits
    day1_count = schedule.get_day_count(v1.day)
    day2_count = schedule.get_day_count(v2.day)

    # After swap: day1 loses v1 gains v2, day2 loses v2 gains v1
    # Net count doesn't change if both are on different days
    if v1.day == v2.day:
        return  # Same day, nothing to swap

    max1 = get_max_visits(v2.day)  # v1 goes to v2's day
    max2 = get_max_visits(v1.day)  # v2 goes to v1's day

    # Check limits (subtract the one leaving, add the one arriving)
    new_day1_count = day1_count - 1 + 1  # loses v1, gains v2
    new_day2_count = day2_count - 1 + 1  # loses v2, gains v1

    # Actually need to check the OTHER day's limit
    count_at_v2day_without_v2 = schedule.get_day_count(v2.day) - 1
    count_at_v1day_without_v1 = schedule.get_day_count(v1.day) - 1

    if count_at_v2day_without_v2 + 1 > max1:
        return
    if count_at_v1day_without_v1 + 1 > max2:
        return

    # Perform the swap
    v1.day, v2.day = v2.day, v1.day

    # Adjust times to fit new day's window
    _fit_time_to_day(v1)
    _fit_time_to_day(v2)


def _change_time(schedule: Schedule):
    """Change the start time of a randomly chosen visit."""
    visit = random.choice(schedule.visits)
    window_start, window_end = get_day_window(visit.day)

    # Generate a new random valid start time
    max_start = window_end - visit.relative.meeting_duration
    if max_start <= window_start:
        return

    # Pick a random time slot
    possible_starts = list(range(window_start, max_start + 1, TIME_SLOT_STEP))
    if possible_starts:
        new_start = random.choice(possible_starts)

        # Check for overlaps with other visits on the same day
        day_visits = [v for v in schedule.visits if v.day == visit.day and v is not visit]
        new_end = new_start + visit.relative.meeting_duration

        overlap = any(
            new_start < v.end_time and new_end > v.start_time
            for v in day_visits
        )

        if not overlap:
            visit.start_time = new_start
            visit.end_time = new_end


def _change_transport(schedule: Schedule, transport_modes: list):
    """Change the transport mode of a randomly chosen visit."""
    visits_with_transport = [v for v in schedule.visits if v.transport_mode is not None]
    if not visits_with_transport:
        return

    visit = random.choice(visits_with_transport)
    new_mode = random.choice(transport_modes)

    if visit.transport_mode and new_mode.name != visit.transport_mode.name:
        visit.transport_mode = new_mode


def _move_to_different_day(schedule: Schedule, transport_modes: list):
    """Move a randomly chosen visit to a different day entirely."""
    visit = random.choice(schedule.visits)

    # Find days with available capacity
    available_days = []
    for day in VALID_DAYS:
        if day == visit.day:
            continue
        if schedule.get_day_count(day) < get_max_visits(day):
            available_days.append(day)

    if not available_days:
        return

    new_day = random.choice(available_days)
    visit.day = new_day
    _fit_time_to_day(visit)

    # Check for time overlaps on the new day
    day_visits = [v for v in schedule.visits if v.day == new_day and v is not visit]
    overlap = any(
        visit.start_time < v.end_time and visit.end_time > v.start_time
        for v in day_visits
    )

    if overlap:
        # Try to find a non-overlapping slot
        slots = get_available_time_slots(new_day, day_visits, visit.relative.meeting_duration)
        if slots:
            visit.start_time = random.choice(slots)
            visit.end_time = visit.start_time + visit.relative.meeting_duration
        else:
            # Revert: can't fit on this day
            visit.day = new_day  # Already changed, need to find a slot or revert
            # This neighbor will just be scored lower


def _fit_time_to_day(visit: Visit):
    """Adjust a visit's start time to fit within its day's availability window."""
    window_start, window_end = get_day_window(visit.day)

    # Ensure start is within window
    if visit.start_time < window_start:
        visit.start_time = window_start
    if visit.start_time + visit.relative.meeting_duration > window_end:
        visit.start_time = max(
            window_start,
            window_end - visit.relative.meeting_duration
        )

    visit.end_time = visit.start_time + visit.relative.meeting_duration


def _recompute_travel(schedule: Schedule, transport_modes: list):
    """Recompute travel times and costs for all visits in the schedule."""
    for day in VALID_DAYS:
        day_visits = sorted(
            [v for v in schedule.visits if v.day == day],
            key=lambda v: v.start_time,
        )

        for i, visit in enumerate(day_visits):
            if i == 0:
                # First visit of the day: no travel
                visit.transport_mode = None
                visit.travel_time = 0.0
                visit.travel_cost = 0.0
            else:
                prev = day_visits[i - 1]
                dist = haversine(
                    prev.relative.lat, prev.relative.lon,
                    visit.relative.lat, visit.relative.lon,
                )
                if visit.transport_mode is None:
                    visit.transport_mode = choose_transport(dist, transport_modes)
                visit.travel_time = visit.transport_mode.compute_travel_time(dist)
                visit.travel_cost = visit.transport_mode.compute_travel_cost(dist)


@log_call
@timer
def optimize_schedule(
    initial_schedule: Schedule,
    relatives: list,
    transport_modes: list,
    alpha: float = 0.05,
    beta: float = 0.02,
    initial_temp: float = 1000.0,
    cooling_rate: float = 0.95,
    min_temp: float = 0.01,
    iterations_per_temp: int = 100,
) -> tuple:
    """
    Phase 2: Optimize a schedule using simulated annealing.

    Starts from the constructive heuristic's initial schedule and
    iteratively improves it by exploring neighboring solutions.

    Args:
        initial_schedule: Starting schedule from Phase 1.
        relatives: List of Relative objects.
        transport_modes: List of TransportMode objects.
        alpha: Travel time weight for scoring.
        beta: Travel cost weight for scoring.
        initial_temp: Starting temperature (default: 1000).
        cooling_rate: Temperature decay factor (default: 0.95).
        min_temp: Stopping temperature (default: 0.01).
        iterations_per_temp: Iterations at each temperature (default: 100).

    Returns:
        Tuple of (best_schedule, score_history) where score_history is
        a list of (iteration, best_score) tuples for convergence plotting.
    """
    current = copy.deepcopy(initial_schedule)
    score_schedule(current, alpha=alpha, beta=beta)
    best = copy.deepcopy(current)

    temperature = initial_temp
    total_iterations = 0
    score_history = [(0, best.final_score)]
    accepted_count = 0

    start_time = time.time()

    while temperature > min_temp:
        for _ in range(iterations_per_temp):
            total_iterations += 1

            # Generate a neighbor
            neighbor = _generate_neighbor(current, relatives, transport_modes)
            score_schedule(neighbor, alpha=alpha, beta=beta)

            # Calculate score difference
            delta = neighbor.final_score - current.final_score

            # Accept or reject
            if delta > 0:
                # Better solution: always accept
                current = neighbor
                accepted_count += 1
            else:
                # Worse solution: accept with probability based on temperature
                acceptance_prob = math.exp(delta / temperature) if temperature > 0 else 0
                if random.random() < acceptance_prob:
                    current = neighbor
                    accepted_count += 1

            # Track best solution found
            if current.final_score > best.final_score:
                best = copy.deepcopy(current)

            # Record history periodically
            if total_iterations % 50 == 0:
                score_history.append((total_iterations, best.final_score))

        # Cool down
        temperature *= cooling_rate

    elapsed = time.time() - start_time

    # Update best schedule metadata
    best.iterations = total_iterations
    best.runtime_seconds = elapsed

    # Final history point
    score_history.append((total_iterations, best.final_score))

    print(f"[SA] Completed: {total_iterations} iterations, "
          f"accepted {accepted_count} moves, "
          f"best score: {best.final_score:.2f}")

    return best, score_history
