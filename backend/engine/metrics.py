from prometheus_client import Gauge, Counter, Histogram

"""
    Abstract out Prometheus metrics from engine/main.py
"""

# Energy metrics
session_energy_joules = Gauge(
    "user_session_energy_joules",
    "Total energy consumed in a user session",
    labelnames=["user_session"]
)

session_co2_grams = Gauge(
    "user_session_co2_grams",
    "Total CO2 produced in a user session",
    labelnames=["user_session"]
)

# Event metrics
event_counter = Counter(
    "user_session_events_total",
    "Total number of events processed per session",
    labelnames=["user_session", "event_type"]
)

# Energy distribution across sessions
energy_histogram = Histogram(
    "session_energy_distribution_joules",
    "Distribution of cumulative session energy values",
    buckets=[0.1, 0.5, 1, 5, 10, 50, 100, 500]
)

system_energy_counter = Counter(
    "system_energy_joules",
    "Cumulative energy consumed by the system across all sessions"
)

system_carbon_counter = Counter(
    "system_carbon_grams",
    "Cumulative carbon released by the system across all sessions"
)