"""
Setup configuration for Schedule Optimizer — Minseo's Festival-Week Visit Planner.

Install with: pip install .
Run with: minseo-planner
"""

from setuptools import setup, find_packages

setup(
    name="schedule-optimizer",
    version="1.0.0",
    description="Optimized weekly visit planner for Seoul festival week",
    author="Student",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "matplotlib>=3.5.0",
    ],
    entry_points={
        "console_scripts": [
            "minseo-planner=schedule_optimizer.main:main",
        ],
    },
    package_data={
        "": ["data/*.csv"],
    },
    data_files=[
        ("data", ["data/relatives.csv", "data/transport.csv"]),
    ],
)
