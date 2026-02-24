"""
Scoring module for the Minseo Festival-Week Visit Planner.

Implements the schedule scoring function as defined in the assignment.
This is the fitness function used by both the constructive heuristic
and simulated annealing to evaluate schedule quality.

Scoring formula:
    Score = sum(happiness) - alpha * total_travel_time - beta * total_travel_cost - fatigue_penalty

Where:
    - happiness = full bonus if preferred day + preferred time, else 50% bonus
    - fatigue_penalty = 2 points for each weekend day with 3 visits
"""

from .models import Schedule, Visit, WEEKEND_DAYS
from .decorators import validate_positive_number


def compute_happiness(visit: Visit) -> float:
    """
    Compute the happiness points for a single visit.

    Full bonus if the visit is on a preferred day AND within the
    preferred time window. Otherwise, 50% of the bonus.

    Args:
        visit: A Visit object.

    Returns:
        Happiness points (float).
    """
    return visit.relative.get_happiness(visit.day, visit.start_time)


def compute_fatigue_penalty(schedule: Schedule) -> float:
    """
    Compute the fatigue penalty for a schedule.

    Subtracts 2 points for each weekend day (Sat, Sun) that
    contains exactly 3 visits.

    Args:
        schedule: A Schedule object.

    Returns:
        Total fatigue penalty (float, always >= 0).
    """
    penalty = 0.0
    for day in WEEKEND_DAYS:
        if schedule.get_day_count(day) == 3:
            penalty += 2.0
    return penalty


@validate_positive_number("alpha")
@validate_positive_number("beta")
def score_schedule(schedule: Schedule, alpha: float = 0.05, beta: float = 0.02) -> Schedule:
    """
    Calculate the final score for a complete schedule.

    Applies the full scoring formula:
        Score = sum(happiness) - alpha * travel_time - beta * travel_cost - fatigue

    Updates the schedule object in-place with computed totals and returns it.

    Args:
        schedule: A Schedule object with visits populated.
        alpha: Weight for travel time penalty (default: 0.05).
            Chosen so a 30-min travel leg costs 1.5 points, which is
            meaningful but doesn't overwhelm a 6-10 point happiness bonus.
        beta: Weight for travel cost penalty (default: 0.02).
            Chosen so a 5km bus ride (cost=10) costs 0.20 points,
            keeping cost proportional to the happiness scale.

    Returns:
        The same Schedule object with updated totals and final_score.

    Design note on alpha and beta:
        The happiness bonuses range from 6 to 10 points per visit.
        With alpha=0.05, every 20 minutes of travel costs 1 happiness point.
        With beta=0.02, every 50 units of travel cost equals 1 happiness point.
        This ensures travel penalties are significant enough to prefer
        closer/cheaper routes, but not so heavy that they dominate over
        the primary goal of maximizing happiness.
    """
    total_happiness = 0.0
    total_travel_time = 0.0
    total_travel_cost = 0.0

    for visit in schedule.visits:
        # Compute happiness for each visit
        visit.happiness = compute_happiness(visit)
        total_happiness += visit.happiness

        # Accumulate travel costs
        total_travel_time += visit.travel_time
        total_travel_cost += visit.travel_cost

    # Compute fatigue penalty
    fatigue_penalty = compute_fatigue_penalty(schedule)

    # Final score calculation
    final_score = (
        total_happiness
        - alpha * total_travel_time
        - beta * total_travel_cost
        - fatigue_penalty
    )

    # Update schedule totals
    schedule.total_happiness = total_happiness
    schedule.total_travel_time = total_travel_time
    schedule.total_travel_cost = total_travel_cost
    schedule.fatigue_penalty = fatigue_penalty
    schedule.final_score = final_score

    return schedule
