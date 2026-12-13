"""Shared data, filters, and reactive data for every page (Eddy's part: the five widgets).

The widgets themselves are in app.py's sidebar. Every page gets the filtered data like this:

    import shared
    calcs = shared.get_calcs()      # call this inside load_page()
    calcs.budget_f()                # budget rows that match the filters (column 'value' is in the chosen dollars)
    calcs.wages_f()                 # wage rows for the selected department
    calcs.dept_summary()            # one row per department for the selected filters
    calcs.unit()                    # 'real 2018 dollars' or 'nominal dollars'

Use these in your outputs and all five widgets will change your tab too.
"""
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
from shiny import reactive
from shiny.express import input
from shiny.session import get_current_session

ALL_DEPTS = "All departments"
BASE_YEAR = 2018
HERE = Path(__file__).parent


def _find(name):
    for folder in (HERE / "data", HERE / ".." / "Data", HERE / ".." / ".." / "Data"):
        if (folder / name).exists():
            return folder / name
    raise FileNotFoundError(f"{name} not found. Put it in the 'data' folder next to app.py.")


# ---------------------------------------------------------------- data (loaded once)
budget = pd.read_csv(_find("Budget_CPI_Analysis_Set_Cleaned.csv"))
_base_cpi = budget.loc[budget["fiscal_year"] == BASE_YEAR, "seattle_cpi_u"].iloc[0]
budget["real_amount"] = budget["amount"] / budget["seattle_cpi_u"] * _base_cpi
wages = pd.read_csv(_find("Wage_Data_Cleaned.csv"))

dept_names = sorted(set(budget["dept_std"]) | set(wages["dept_std"]))
first_year, last_year = int(budget["fiscal_year"].min()), int(budget["fiscal_year"].max())


# ---------------------------------------------------------------- filtering used by the widgets
def filter_budget(years, dept, spend, dollars, include_forecast):
    d = budget[budget["fiscal_year"].between(years[0], years[1])]
    if not include_forecast:
        d = d[~d["cpi_is_forecast"]]
    if dept != ALL_DEPTS:
        d = d[d["dept_std"] == dept]
    if spend != "Both":
        d = d[d["description"] == spend]
    d = d.copy()
    d["value"] = d["real_amount"] if dollars.startswith("Real") else d["amount"]
    return d


def filter_wages(dept):
    return wages if dept == ALL_DEPTS else wages[wages["dept_std"] == dept]


def department_summary(budget_f):
    spend = budget_f.pivot_table(index="dept_std", columns="description", values="value", aggfunc="sum").fillna(0)
    for col in ("Labor", "Non-Labor"):
        if col not in spend:
            spend[col] = 0.0
    spend["Total ($M)"] = (spend["Labor"] + spend["Non-Labor"]) / 1e6
    spend["Labor ($M)"] = spend["Labor"] / 1e6
    spend["Labor share"] = (spend["Labor"] / (spend["Labor"] + spend["Non-Labor"])).round(3)
    pay = wages.groupby("dept_std")["hourly_rate"].agg(["mean", "count"])
    pay.columns = ["Mean hourly rate ($)", "Employees"]
    out = spend[["Total ($M)", "Labor ($M)", "Labor share"]].join(pay, how="left").round(2)
    return out.reset_index().rename(columns={"dept_std": "Department"}).sort_values("Total ($M)", ascending=False)


# ---------------------------------------------------------------- reactive data (one set per user session)
_per_session = {}


def get_calcs():
    session = get_current_session()
    key = session.id if session is not None else None
    if key not in _per_session:
        @reactive.calc
        def budget_f():
            return filter_budget(input.filter_years(), input.filter_dept(), input.filter_spend(), input.filter_dollars(), input.filter_forecast())

        @reactive.calc
        def wages_f():
            return filter_wages(input.filter_dept())

        @reactive.calc
        def dept_summary():
            return department_summary(budget_f())

        def unit():
            return "real 2018 dollars" if input.filter_dollars().startswith("Real") else "nominal dollars"

        _per_session[key] = SimpleNamespace(budget_f=budget_f, wages_f=wages_f, dept_summary=dept_summary, unit=unit)
    return _per_session[key]
