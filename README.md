# Schedule Optimizer — Minseo's Festival-Week Visit Planner

An optimization tool for scheduling visits to 10 relatives across Seoul during a festival week. Uses a two-phase approach: **constructive heuristic** for initial schedule building, followed by **simulated annealing** for optimization.

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup with Virtual Environment (Recommended)

```bash
# Clone or extract the project
cd schedule-optimizer

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install .
```

### Quick Install (Without Virtual Environment)

```bash
cd schedule-optimizer
pip install .
```

## Usage

After installation, run this on your terminal:

```bash

minseo-planner
```

This will launch an interactive menu:

```
========================================
   Minseo's Festival-Week Visit Planner
========================================
  1. Generate a weekly schedule
  2. Change scoring weights (α, β)
  3. Show last generated schedule
  4. Export schedule to file
  5. Show visualizations
  6. Exit
========================================
```

### Menu Options

1. **Generate a weekly schedule** — Runs the full optimization pipeline (heuristic + simulated annealing) and displays the result
2. **Change scoring weights** — Adjust α (travel time penalty) and β (travel cost penalty)
3. **Show last generated schedule** — Display the most recently generated schedule with statistics
4. **Export schedule to file** — Save the schedule to `output/schedule.txt` and `output/schedule.json`
5. **Show visualizations** — Generate timetable, route map, and convergence charts in `output/`
6. **Exit** — Quit the program

## Project Structure

```
schedule-optimizer/
├── setup.py                    # Package installer
├── README.md                   # This file
├── requirements.txt            # Dependencies
│
├── data/                       # Input data files
│   ├── relatives.csv           # Relative profiles (name, location, priority, etc.)
│   └── transport.csv           # Transport modes (speed, cost per km)
│
├── schedule_optimizer/         # Main package
│   ├── __init__.py             # Package marker
│   ├── main.py                 # CLI menu and entry point
│   ├── models.py               # Data classes (Relative, Visit, Schedule)
│   ├── data_loader.py          # CSV reading with regex validation
│   ├── distance.py             # Haversine distance calculation
│   ├── scheduler.py            # Constructive heuristic + simulated annealing
│   ├── scoring.py              # Schedule scoring function
│   ├── visualizer.py           # Timetable and route map plots
│   ├── exporter.py             # Export schedule to file
│   ├── decorators.py           # Metaprogramming: timing, logging, validation
│   └── exceptions.py           # Custom error classes
│
├── tests/                      # Unit tests
│   ├── test_models.py
│   ├── test_data_loader.py
│   ├── test_distance.py
│   ├── test_scoring.py
│   └── test_scheduler.py
│
└── output/                     # Generated outputs (created at runtime)
    ├── schedule.txt            # Exported text schedule
    ├── timetable.png           # Weekly timetable visualization
    ├── route_map.png           # Geographic route map
    └── convergence.png         # Simulated annealing convergence chart
```

## Running Tests
Run this on your terminal
```bash
pytest tests/ -v
```

## Algorithm Overview

### Phase 1: Constructive Heuristic
Builds an initial valid schedule by greedily assigning the most constrained relatives first to their optimal day/time slots.

### Phase 2: Simulated Annealing
Optimizes the initial schedule through iterative neighborhood exploration with probabilistic acceptance of worse solutions to escape local optima.

**Parameters:**
- Initial temperature: 1000
- Cooling rate: 0.95
- Minimum temperature: 0.01
- Iterations per temperature: 100

## Scoring Formula

```
Score = Σ(happiness) − α × total_travel_time − β × total_travel_cost − fatigue_penalty
```

- **α = 0.05**: Every 20 minutes of travel costs 1 happiness point
- **β = 0.02**: Every 50 units of travel cost equals 1 happiness point
- **Fatigue**: −2 points for each weekend day with 3 visits
