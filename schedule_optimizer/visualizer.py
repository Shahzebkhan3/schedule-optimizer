"""
Visualization module for the Minseo Festival-Week Visit Planner.

Generates three types of visualizations:
1. Timetable: A color-coded weekly schedule grid
2. Route map: Geographic plot of visit locations and travel routes
3. Convergence chart: Score improvement over SA iterations
"""

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for file output
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from .models import Schedule, VALID_DAYS
from .decorators import log_call

# Color palette for relatives (10 distinct colors)
COLORS = [
    "#E74C3C", "#3498DB", "#2ECC71", "#F39C12", "#9B59B6",
    "#1ABC9C", "#E67E22", "#34495E", "#E91E63", "#00BCD4",
]


@log_call
def plot_timetable(schedule: Schedule, output_path: str = "output/timetable.png"):
    """
    Create a color-coded weekly timetable visualization.

    Displays each visit as a colored block on a day/time grid,
    showing the relative name and time range.

    Args:
        schedule: The Schedule object to visualize.
        output_path: File path to save the plot.
    """
    fig, ax = plt.subplots(figsize=(14, 8))

    # Build a color map for relatives
    relative_names = list(set(v.relative.name for v in schedule.visits))
    relative_names.sort(key=lambda x: int(x.split("_")[1]))
    color_map = {name: COLORS[i % len(COLORS)] for i, name in enumerate(relative_names)}

    day_positions = {day: i for i, day in enumerate(VALID_DAYS)}

    for visit in schedule.visits:
        x = day_positions[visit.day]
        y_start = visit.start_time / 60  # Convert to hours
        height = visit.relative.meeting_duration / 60
        color = color_map[visit.relative.name]

        # Draw the visit block
        rect = mpatches.FancyBboxPatch(
            (x - 0.4, y_start),
            0.8,
            height,
            boxstyle="round,pad=0.02",
            facecolor=color,
            edgecolor="white",
            linewidth=2,
            alpha=0.85,
        )
        ax.add_patch(rect)

        # Add text label
        ax.text(
            x, y_start + height / 2,
            f"{visit.relative.name}\n{visit.start_time_str()}-{visit.end_time_str()}",
            ha="center", va="center",
            fontsize=7, fontweight="bold", color="white",
        )

    # Configure axes
    ax.set_xlim(-0.6, len(VALID_DAYS) - 0.4)
    ax.set_ylim(22, 9)  # Reversed: early times at top
    ax.set_xticks(range(len(VALID_DAYS)))
    ax.set_xticklabels(VALID_DAYS, fontsize=12, fontweight="bold")
    ax.set_ylabel("Time of Day", fontsize=12)
    ax.set_yticks(range(10, 23))
    ax.set_yticklabels([f"{h:02d}:00" for h in range(10, 23)], fontsize=9)

    # Add grid
    ax.grid(True, axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

    # Title
    ax.set_title(
        f"Minseo's Weekly Visit Schedule  |  Score: {schedule.final_score:.2f}",
        fontsize=14, fontweight="bold", pad=15,
    )

    # Legend
    legend_patches = [
        mpatches.Patch(color=color_map[name], label=name)
        for name in relative_names
    ]
    ax.legend(
        handles=legend_patches,
        loc="upper right",
        fontsize=8,
        ncol=2,
        framealpha=0.9,
    )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIZ] Timetable saved to {output_path}")


@log_call
def plot_route_map(schedule: Schedule, output_path: str = "output/route_map.png"):
    """
    Plot visit locations on a coordinate map with travel routes.

    Shows all relative locations with connecting lines for
    consecutive visits on the same day.

    Args:
        schedule: The Schedule object to visualize.
        output_path: File path to save the plot.
    """
    fig, ax = plt.subplots(figsize=(12, 10))

    # Build color map
    relative_names = list(set(v.relative.name for v in schedule.visits))
    relative_names.sort(key=lambda x: int(x.split("_")[1]))
    color_map = {name: COLORS[i % len(COLORS)] for i, name in enumerate(relative_names)}

    # Transport line styles
    transport_styles = {
        "Bus": {"linestyle": "-", "linewidth": 2, "color": "#3498DB"},
        "Train": {"linestyle": "--", "linewidth": 2.5, "color": "#E74C3C"},
        "Bicycle": {"linestyle": ":", "linewidth": 2, "color": "#2ECC71"},
        "Walking": {"linestyle": "-", "linewidth": 1, "color": "#95A5A6"},
    }

    # Plot routes for each day
    for day in VALID_DAYS:
        day_visits = sorted(
            schedule.get_visits_by_day(day),
            key=lambda v: v.start_time,
        )

        for i in range(1, len(day_visits)):
            prev = day_visits[i - 1]
            curr = day_visits[i]

            transport_name = curr.transport_name()
            style = transport_styles.get(
                transport_name,
                {"linestyle": "-", "linewidth": 1, "color": "#CCCCCC"}
            )

            ax.plot(
                [prev.relative.lon, curr.relative.lon],
                [prev.relative.lat, curr.relative.lat],
                **style, alpha=0.6, zorder=1,
            )

    # Plot location points
    for visit in schedule.visits:
        color = color_map[visit.relative.name]
        ax.scatter(
            visit.relative.lon, visit.relative.lat,
            c=color, s=200, zorder=3, edgecolors="white", linewidth=2,
        )
        ax.annotate(
            f"{visit.relative.name}\n({visit.day} {visit.start_time_str()})",
            (visit.relative.lon, visit.relative.lat),
            textcoords="offset points", xytext=(10, 10),
            fontsize=7, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor=color, alpha=0.7, edgecolor="none"),
            color="white",
        )

    # Labels and title
    ax.set_xlabel("Longitude", fontsize=12)
    ax.set_ylabel("Latitude", fontsize=12)
    ax.set_title(
        "Minseo's Visit Route Map  |  Seoul Districts",
        fontsize=14, fontweight="bold", pad=15,
    )

    # Transport legend
    transport_legend = [
        plt.Line2D([0], [0], **transport_styles[mode], label=mode)
        for mode in transport_styles
    ]
    ax.legend(handles=transport_legend, loc="lower right", fontsize=9, framealpha=0.9)

    ax.grid(True, alpha=0.2)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIZ] Route map saved to {output_path}")


@log_call
def plot_convergence(
    score_history: list,
    baseline_score: float = None,
    output_path: str = "output/convergence.png",
):
    """
    Plot the convergence of simulated annealing over iterations.

    Shows how the best score improved during the optimization process.

    Args:
        score_history: List of (iteration, best_score) tuples.
        baseline_score: Optional baseline score from constructive heuristic.
        output_path: File path to save the plot.
    """
    if not score_history:
        print("[VIZ] No score history to plot.")
        return

    iterations = [h[0] for h in score_history]
    scores = [h[1] for h in score_history]

    fig, ax = plt.subplots(figsize=(12, 6))

    # Plot score progression
    ax.plot(iterations, scores, color="#2E75B6", linewidth=2, label="Best Score (SA)")

    # Plot baseline if provided
    if baseline_score is not None:
        ax.axhline(
            y=baseline_score, color="#E74C3C", linestyle="--",
            linewidth=1.5, label=f"Baseline (Heuristic): {baseline_score:.2f}",
        )

    # Mark final score
    ax.scatter(
        [iterations[-1]], [scores[-1]],
        color="#2ECC71", s=100, zorder=5,
        label=f"Final Score: {scores[-1]:.2f}",
    )

    ax.set_xlabel("Iteration", fontsize=12)
    ax.set_ylabel("Best Score", fontsize=12)
    ax.set_title(
        "Simulated Annealing Convergence",
        fontsize=14, fontweight="bold", pad=15,
    )
    ax.legend(fontsize=10, framealpha=0.9)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[VIZ] Convergence chart saved to {output_path}")
