# pg5.py - Interactive data table: department budgets & inflation
from pathlib import Path

import pandas as pd
from shiny import reactive
from shiny.express import expressify, render, ui

TAB_NAME = "Data Table"

# ---------------------------------------------------------------
# 1. LOAD DATA (runs once when app.py imports this file)
#    Path is built from this file's location, so the app runs from any folder.
#    This file is in Code/Shiny App/, so go up three levels to the repo root.
# ---------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "Data"
budget = pd.read_csv(DATA_DIR / "Budget_CPI_Analysis_Set_Cleaned.csv")

# ---------------------------------------------------------------
# 2. BUILD THE DEPARTMENT-BY-YEAR SUMMARY
# ---------------------------------------------------------------
base_cpi = budget.loc[budget["fiscal_year"] == 2018, "seattle_cpi_u"].iloc[0]
table_df = (
    budget
    .assign(
        real=budget["amount"] * base_cpi / budget["seattle_cpi_u"],
        labor=budget["amount"].where(budget["description"] == "Labor", 0),
    )
    .groupby(["fiscal_year", "dept_std", "service"], as_index=False)
    .agg(budget=("amount", "sum"), real=("real", "sum"),
         labor=("labor", "sum"), forecast=("cpi_is_forecast", "first"))
)
table_df["labor_share"] = (table_df["labor"] / table_df["budget"] * 100).round(1)

service_choices = ["All"] + sorted(table_df["service"].unique().tolist())
min_year = int(table_df["fiscal_year"].min())
max_year = int(table_df["fiscal_year"].max())


def departments_for(service):
    """Department list for the drill-down: all of them, or only those in one service area."""
    df = table_df if service == "All" else table_df[table_df["service"] == service]
    return sorted(df["dept_std"].unique().tolist())


def filter_table(service, departments, years, labor_range, dollars):
    """Filter and format table_df based on the widget values."""
    df = table_df
    if service != "All":
        df = df[df["service"] == service]
    if departments:  # empty selection = show all departments
        df = df[df["dept_std"].isin(departments)]
    start, end = years
    df = df[(df["fiscal_year"] >= start) & (df["fiscal_year"] <= end)]
    low, high = labor_range
    if (low, high) != (0, 100):  # full range = no filter, so rows with no labor share stay
        df = df[df["labor_share"].between(low, high)]

    budget_col = "budget" if dollars == "nominal" else "real"
    budget_label = "Budget ($)" if dollars == "nominal" else "Budget (2018 $)"

    out = df[["fiscal_year", "dept_std", "service", budget_col,
              "labor_share", "forecast"]].copy()
    out[budget_col] = out[budget_col].round(0)
    return out.rename(columns={
        "fiscal_year": "Fiscal Year", "dept_std": "Department",
        "service": "Service Area", budget_col: budget_label,
        "labor_share": "Labor Share (%)",
        "forecast": "CPI Forecast?",
    })


# ---------------------------------------------------------------
# 3. THE PAGE (app.py calls this inside the "Data Table" tab)
# ---------------------------------------------------------------
@expressify   # needed so the widgets/table in this function show up on the page
def load_page():
    # Import input here so each visitor gets their own session's inputs
    from shiny.express import input

    with ui.layout_sidebar():
        with ui.sidebar():
            ui.input_select("dt_service", "Service area:", choices=service_choices)
            ui.input_selectize(
                "dt_depts", "Department(s):",
                choices=departments_for("All"), multiple=True,
                options={"placeholder": "All (type to search)"},
            )
            ui.input_slider("dt_years", "Fiscal years:", min=min_year, max=max_year,
                            value=[min_year, max_year], sep="")
            ui.input_slider("dt_labor", "Labor share (%):", min=0, max=100,
                            value=[0, 100], step=5, post="%")
            ui.input_radio_buttons("dt_dollars", "Show budget in:", choices={
                "nominal": "Nominal dollars",
                "real": "2018 dollars (inflation-adjusted)"})

            @render.download_button(label="Download CSV", filename="seattle_budget_snapshot.csv")
            def dt_download():
                yield dt_table.data_view().to_csv(index=False)

        # Drill-down: when the service area changes, narrow the department list
        @reactive.effect
        @reactive.event(input.dt_service)
        def _update_departments():
            options = departments_for(input.dt_service())
            with reactive.isolate():
                keep = [d for d in input.dt_depts() if d in options]
            ui.update_selectize("dt_depts", choices=options, selected=keep)

        @render.data_frame
        def dt_table():
            # Re-runs automatically whenever one of the 5 widgets changes
            return render.DataGrid(
                filter_table(input.dt_service(), input.dt_depts(),
                             input.dt_years(), input.dt_labor(), input.dt_dollars()),
                height="600px")

        ui.p("2026 uses a forecasted CPI.",
             style="font-size: 0.85em; color: gray;")
