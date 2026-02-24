"""
Main module for the Minseo Festival-Week Visit Planner.

Provides the interactive command-line interface (CLI) that allows
users to generate, inspect, and export visit schedules.

Entry point: minseo-planner (installed via setup.py console_scripts)
"""

import sys
import os

from .models import Schedule
from .data_loader import load_relatives, load_transport_modes
from .scheduler import build_initial_schedule, optimize_schedule
from .scoring import score_schedule
from .visualizer import plot_timetable, plot_route_map, plot_convergence
from .exporter import export_schedule, export_schedule_json, append_history
from .decorators import register_dynamic_methods, timer
from .exceptions import (
    PlannerError,
    DataFileNotFoundError,
    InvalidMenuSelectionError,
    InvalidWeightError,
)


# ─── Application State ────────────────────────────────────────────────────────

class PlannerApp:
    """
    Main application class managing state and user interaction.

    Holds the current schedule, scoring weights, and data references
    across menu interactions.
    """

    def __init__(self):
        self.relatives = None
        self.transport_modes = None
        self.current_schedule = None
        self.score_history = None
        self.baseline_score = None
        self.alpha = 0.05
        self.beta = 0.02
        self.data_dir = self._find_data_dir()
        self.output_dir = "output"

    def _find_data_dir(self) -> str:
        """Locate the data directory relative to the package or current dir."""
        # Check common locations
        candidates = [
            os.path.join(os.path.dirname(__file__), "..", "data"),
            os.path.join(os.getcwd(), "data"),
            "data",
        ]
        for path in candidates:
            if os.path.isdir(path):
                return os.path.abspath(path)
        return "data"  # Default fallback

    def load_data(self):
        """Load relative and transport data from CSV files."""
        rel_path = os.path.join(self.data_dir, "relatives.csv")
        trans_path = os.path.join(self.data_dir, "transport.csv")

        print(f"\nLoading data from: {self.data_dir}")
        self.relatives = load_relatives(rel_path)
        self.transport_modes = load_transport_modes(trans_path)
        print(f"  Loaded {len(self.relatives)} relatives")
        print(f"  Loaded {len(self.transport_modes)} transport modes")

    @timer
    def generate_schedule(self):
        """Run the full two-phase optimization pipeline."""
        if self.relatives is None:
            self.load_data()

        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

        print("\n" + "=" * 60)
        print("PHASE 1: Constructive Heuristic")
        print("=" * 60)

        initial = build_initial_schedule(
            self.relatives,
            self.transport_modes,
            alpha=self.alpha,
            beta=self.beta,
        )
        self.baseline_score = initial.final_score
        print(f"\n  Baseline score: {initial.final_score:.2f}")
        print(f"  Happiness: {initial.total_happiness:.1f}")
        print(f"  Travel time: {initial.total_travel_time:.1f} min")

        print("\n" + "=" * 60)
        print("PHASE 2: Simulated Annealing Optimization")
        print("=" * 60)

        optimized, history = optimize_schedule(
            initial,
            self.relatives,
            self.transport_modes,
            alpha=self.alpha,
            beta=self.beta,
        )

        self.current_schedule = optimized
        self.score_history = history

        # Show improvement
        improvement = optimized.get_improvement_over(self.baseline_score)
        print(f"\n  Optimized score: {optimized.final_score:.2f}")
        print(f"  Improvement: {improvement:+.1f}% over baseline")

        # Print full schedule
        print("\n" + optimized.display_schedule())

        # Auto-append to history
        append_history(optimized, os.path.join(self.output_dir, "history.log"))

    def change_weights(self):
        """Let the user change alpha and beta scoring weights."""
        print(f"\nCurrent weights: α = {self.alpha}, β = {self.beta}")
        print("(α controls travel time penalty, β controls travel cost penalty)")

        try:
            alpha_input = input("\nEnter new α (or press Enter to keep current): ").strip()
            if alpha_input:
                alpha = float(alpha_input)
                if alpha < 0:
                    raise InvalidWeightError("alpha", alpha_input)
                self.alpha = alpha

            beta_input = input("Enter new β (or press Enter to keep current): ").strip()
            if beta_input:
                beta = float(beta_input)
                if beta < 0:
                    raise InvalidWeightError("beta", beta_input)
                self.beta = beta

            print(f"\n  Updated weights: α = {self.alpha}, β = {self.beta}")

        except ValueError:
            print("\n  Error: Please enter a valid number.")
        except InvalidWeightError as e:
            print(f"\n  Error: {e.message}")

    def show_schedule(self):
        """Display the last generated schedule."""
        if self.current_schedule is None:
            print("\n  No schedule generated yet. Use option 1 first.")
            return

        print("\n" + self.current_schedule.display_schedule())

        # Show statistics from dynamically-added method
        stats = self.current_schedule.get_statistics()
        print("\nSchedule Statistics:")
        print(f"  Weekday visits:    {stats['weekday_visits']}")
        print(f"  Weekend visits:    {stats['weekend_visits']}")
        print(f"  Preferred slots:   {stats['preferred_slot_visits']}/{stats['total_visits']} "
              f"({stats['preferred_percentage']:.0f}%)")
        print(f"  Avg travel time:   {stats['avg_travel_time']:.1f} min")
        print(f"  Avg happiness:     {stats['avg_happiness']:.1f}")

    def export_to_file(self):
        """Export the current schedule to files."""
        if self.current_schedule is None:
            print("\n  No schedule generated yet. Use option 1 first.")
            return

        os.makedirs(self.output_dir, exist_ok=True)

        export_schedule(
            self.current_schedule,
            os.path.join(self.output_dir, "schedule.txt"),
        )
        export_schedule_json(
            self.current_schedule,
            os.path.join(self.output_dir, "schedule.json"),
        )
        print(f"\n  Files saved to '{self.output_dir}/' directory.")

    def show_visualizations(self):
        """Generate and save visualization plots."""
        if self.current_schedule is None:
            print("\n  No schedule generated yet. Use option 1 first.")
            return

        os.makedirs(self.output_dir, exist_ok=True)

        plot_timetable(
            self.current_schedule,
            os.path.join(self.output_dir, "timetable.png"),
        )
        plot_route_map(
            self.current_schedule,
            os.path.join(self.output_dir, "route_map.png"),
        )
        if self.score_history:
            plot_convergence(
                self.score_history,
                baseline_score=self.baseline_score,
                output_path=os.path.join(self.output_dir, "convergence.png"),
            )

        print(f"\n  Visualizations saved to '{self.output_dir}/' directory.")


# ─── CLI Menu ─────────────────────────────────────────────────────────────────

MENU = """
========================================
   Minseo's Festival-Week Visit Planner
========================================
  1. Generate a weekly schedule
  2. Change scoring weights (α, β)
  3. Show last generated schedule
  4. Export schedule to file
  5. Show visualizations
  6. Exit
========================================"""


def main():
    """Main entry point for the minseo-planner CLI application."""
    # Register dynamic methods on Schedule class (metaprogramming)
    register_dynamic_methods(Schedule)

    app = PlannerApp()

    print("\nWelcome to Minseo's Festival-Week Visit Planner!")
    print("Optimizing visits to 10 relatives across Seoul.\n")

    while True:
        print(MENU)
        try:
            choice = input("Enter your choice (1-6): ").strip()

            if choice == "1":
                app.generate_schedule()
            elif choice == "2":
                app.change_weights()
            elif choice == "3":
                app.show_schedule()
            elif choice == "4":
                app.export_to_file()
            elif choice == "5":
                app.show_visualizations()
            elif choice == "6":
                print("\nGoodbye! Have a great festival week!")
                sys.exit(0)
            else:
                raise InvalidMenuSelectionError(choice)

        except InvalidMenuSelectionError as e:
            print(f"\n  {e.message}")
        except DataFileNotFoundError as e:
            print(f"\n  Error: {e.message}")
            print("  Please ensure data files are in the 'data/' directory.")
        except PlannerError as e:
            print(f"\n  Planner error: {e.message}")
        except KeyboardInterrupt:
            print("\n\nExiting... Goodbye!")
            sys.exit(0)
        except Exception as e:
            print(f"\n  Unexpected error: {e}")
            print("  Please try again or report this issue.")


if __name__ == "__main__":
    main()
