"""Unit conversions used across the project.

Only exact, definitional constants live here. Anything measured or assumed is a model parameter
and belongs in data/processed/parameters.csv with a source.
"""
import calendar

MJ_PER_KWH = 3.6                 # exact: 1 kWh = 3.6 MJ
MJ_PER_TJ = 1e6
KJ_PER_KCAL_IT = 4.1868          # exact: International Table calorie
KWH_PER_GWH = 1e6
KW_PER_MW = 1e3
G_PER_KG = 1e3


def hours_in_year(year: int) -> int:
    """Calendar hours in a year (8784 in leap years, 8760 otherwise)."""
    return 8784 if calendar.isleap(year) else 8760
