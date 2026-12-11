# pg5.py - Interactive data table: department budgets, inflation & wages
from pathlib import Path

import pandas as pd
from shiny.express import expressify, input, render, ui

TAB_NAME = "Data Table"

# ---------------------------------------------------------------
# 1. LOAD DATA (runs once when app.py imports this file)
#    This file is in Code/Shiny App/, so go up two folders to the repo root
# ---------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "Data"
budget = pd.read_csv(DATA_DIR / "Budget_CPI_Analysis_Set_Cleaned.csv")
wage = pd.read_csv(DATA_DIR / "Wage_Data_Cleaned.csv")

# ---------------------------------------------------------------
# 2. BUILD THE DEPARTMENT-BY-YEAR SUMMARY
# ---------------------------------------------------------------
base_cpi = budget.loc[budget["fiscal_year"] == 2018, "seattle_cpi_u"].iloc[0]
summary = (
    budget
    .assign(
        real=budget["amount"] * base_cpi / budget["seattle_cpi_u"],
        labor=budget["amount"].where(budget["description"] == "Labor", 0),
    )
    .groupby(["fiscal_year", "dept_std", "service"], as_index=False)
    .agg(budget=("amount", "sum"), real=("real", "sum"),
         labor=("labor", "sum"), forecast=("cpi_is_forecast", "first"))
)
summary["labor_share"] = (summary["labor"] / summary["budget"] * 100).round(1)
wages = (wage.groupby("dept_std")
         .agg(median_wage=("hourly_rate", "median"),
              positions=("hourly_rate", "size"))
         .reset_index())
table_df = summary.merge(wages, on="dept_std", how="left")

service_choices = ["All"] + sorted(table_df["service"].unique().tolist())
min_year = int(table_df["fiscal_year"].min())
max_year = int(table_df["fiscal_year"].max())


def filter_table(service, years, dollars):
    """Filter and format table_df based on the widget values."""
    df = table_df
    if service != "All":
        df = df[df["service"] == service]
    start, end = years
    df = df[(df["fiscal_year"] >= start) & (df["fiscal_year"] <= end)]

    budget_col = "budget" if dollars == "nominal" else "real"
    budget_label = "Budget ($)" if dollars == "nominal" else "Budget (2018 $)"

    out = df[["fiscal_year", "dept_std", "service", budget_col,
              "labor_share", "median_wage", "positions", "forecast"]].copy()
    out[budget_col] = out[budget_col].round(0)
    return out.rename(columns={
        "fiscal_year": "Fiscal Year", "dept_std": "Department",
        "service": "Service Area", budget_col: budget_label,
        "labor_share": "Labor Share (%)",
        "median_wage": "Median Hourly Wage (current)",
        "positions": "Positions (current)", "forecast": "CPI Forecast?",
    })


# ---------------------------------------------------------------
# 3. THE PAGE (app.py calls this inside the "Data Table" tab)
# ---------------------------------------------------------------
@expressify   # needed so the widgets/table in this function show up on the page
def load_page():
      with ui.layout_sidebar():
        with ui.sidebar():
            ui.input_select("dt_service", "Service area:", choices=service_choices)
            ui.input_slider("dt_years", "Fiscal years:", min=min_year, max=max_year,
                            value=[min_year, max_year], sep="")
            ui.input_radio_buttons("dt_dollars", "Show budget in:", choices={
                "nominal": "Nominal dollars",
                "real": "2018 dollars (inflation-adjusted)"})

            @render.download_button(label="Download CSV", filename="seattle_budget_snapshot.csv")
            def dt_download():
                yield dt_table.data_view().to_csv(index=False)

        @render.data_frame
        def dt_table():
            # Re-runs automatically whenever one of the 3 widgets changes
            return render.DataGrid(
                filter_table(input.dt_service(), input.dt_years(), input.dt_dollars()),
                filters=True, height="600px")

        ui.p("Wage columns are a single current snapshot, so they repeat across years. "
             "2026 uses a forecasted CPI. Blank wage cells = department not in wage data.",
             style="font-size: 0.85em; color: gray;")
