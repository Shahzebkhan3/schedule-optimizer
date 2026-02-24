"""
Metaprogramming module for the Minseo Festival-Week Visit Planner.

Contains decorators for timing, logging, and input validation,
as well as dynamic class modification utilities.

Demonstrates Python metaprogramming techniques including:
- Function decorators with @wraps for metadata preservation
- Parameterized decorators
- Dynamic method injection on classes at runtime
"""

import time
import functools
import logging
from datetime import datetime

# Configure logging for the planner
LOG_FILE = "planner_runtime.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("schedule_optimizer")


def timer(func):
    """
    Decorator that measures and reports the execution time of a function.

    Applied to the scheduling algorithm and scoring function to provide
    the runtime log deliverable required by the assignment.

    Example:
        @timer
        def optimize_schedule(...):
            ...
        # Prints: "[TIMER] optimize_schedule executed in 2.34 seconds"
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed = end_time - start_time
        print(f"[TIMER] {func.__name__} executed in {elapsed:.4f} seconds")
        logger.info(f"{func.__name__} executed in {elapsed:.4f} seconds")
        return result

    return wrapper


def log_call(func):
    """
    Decorator that logs function calls with arguments and return info.

    Logs the function name, argument summary, and whether it completed
    successfully. Useful for debugging and generating the runtime log.

    Example:
        @log_call
        def load_relatives(filepath):
            ...
        # Logs: "CALL load_relatives(filepath='data/relatives.csv')"
        # Logs: "RETURN load_relatives -> completed successfully"
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Build a readable argument summary (truncate long args)
        arg_parts = []
        for i, arg in enumerate(args):
            arg_str = repr(arg)
            if len(arg_str) > 50:
                arg_str = arg_str[:50] + "..."
            arg_parts.append(arg_str)
        for key, val in kwargs.items():
            val_str = repr(val)
            if len(val_str) > 50:
                val_str = val_str[:50] + "..."
            arg_parts.append(f"{key}={val_str}")

        arg_summary = ", ".join(arg_parts)
        logger.info(f"CALL {func.__name__}({arg_summary})")

        try:
            result = func(*args, **kwargs)
            result_str = repr(result)
            if len(result_str) > 80:
                result_str = result_str[:80] + "..."
            logger.info(f"RETURN {func.__name__} -> {result_str}")
            return result
        except Exception as e:
            logger.error(f"ERROR in {func.__name__}: {type(e).__name__}: {e}")
            raise

    return wrapper


def validate_positive_number(param_name):
    """
    Parameterized decorator that validates a keyword argument is a positive number.

    Used to validate user input for alpha and beta scoring weights.

    Args:
        param_name: The name of the keyword argument to validate.

    Example:
        @validate_positive_number("alpha")
        def set_weights(alpha=0.05, beta=0.02):
            ...
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if param_name in kwargs:
                value = kwargs[param_name]
                if not isinstance(value, (int, float)):
                    raise TypeError(
                        f"Parameter '{param_name}' must be a number, "
                        f"got {type(value).__name__}."
                    )
                if value < 0:
                    raise ValueError(
                        f"Parameter '{param_name}' must be non-negative, "
                        f"got {value}."
                    )
            return func(*args, **kwargs)

        return wrapper

    return decorator


def add_method(cls):
    """
    Decorator for dynamically adding methods to a class at runtime.

    This is a class-level metaprogramming technique that allows
    extending classes without modifying their source code.

    Example:
        @add_method(Schedule)
        def to_dict(self):
            return {"visits": len(self.visits), "score": self.final_score}

        # Now Schedule instances have a .to_dict() method
    """

    def decorator(func):
        setattr(cls, func.__name__, func)
        return func

    return decorator


def register_dynamic_methods(schedule_class):
    """
    Dynamically add utility methods to the Schedule class at runtime.

    This demonstrates dynamic class modification — a metaprogramming
    technique where we extend a class's capabilities after its definition.

    Called once during application startup to enhance the Schedule class
    with export and analysis methods.
    """

    def to_dict(self):
        """Convert schedule to a dictionary for JSON export."""
        return {
            "visits": [
                {
                    "relative": v.relative.name,
                    "day": v.day,
                    "start_time": v.start_time_str(),
                    "end_time": v.end_time_str(),
                    "transport": v.transport_name(),
                    "happiness": v.happiness,
                    "travel_time": v.travel_time,
                    "travel_cost": v.travel_cost,
                }
                for v in self.visits
            ],
            "totals": {
                "total_happiness": self.total_happiness,
                "total_travel_time": self.total_travel_time,
                "total_travel_cost": self.total_travel_cost,
                "fatigue_penalty": self.fatigue_penalty,
                "final_score": self.final_score,
            },
            "metadata": {
                "iterations": self.iterations,
                "runtime_seconds": self.runtime_seconds,
                "generated_at": datetime.now().isoformat(),
            },
        }

    def get_improvement_over(self, baseline_score):
        """Calculate percentage improvement over a baseline score."""
        if baseline_score == 0:
            return 0.0
        return ((self.final_score - baseline_score) / abs(baseline_score)) * 100

    def get_statistics(self):
        """Return a dictionary of schedule statistics for analysis."""
        weekday_visits = [v for v in self.visits if v.day in ["Mon", "Tue", "Wed", "Thu", "Fri"]]
        weekend_visits = [v for v in self.visits if v.day in ["Sat", "Sun"]]
        preferred_visits = [
            v for v in self.visits
            if v.relative.is_preferred_day(v.day)
            and v.relative.is_preferred_time(v.start_time)
        ]

        return {
            "total_visits": len(self.visits),
            "weekday_visits": len(weekday_visits),
            "weekend_visits": len(weekend_visits),
            "preferred_slot_visits": len(preferred_visits),
            "preferred_percentage": (
                len(preferred_visits) / len(self.visits) * 100
                if self.visits else 0
            ),
            "avg_travel_time": (
                self.total_travel_time / len(self.visits)
                if self.visits else 0
            ),
            "avg_happiness": (
                self.total_happiness / len(self.visits)
                if self.visits else 0
            ),
        }

    # Inject methods into the class
    schedule_class.to_dict = to_dict
    schedule_class.get_improvement_over = get_improvement_over
    schedule_class.get_statistics = get_statistics

    logger.info(
        f"Dynamically registered methods on {schedule_class.__name__}: "
        f"to_dict, get_improvement_over, get_statistics"
    )
