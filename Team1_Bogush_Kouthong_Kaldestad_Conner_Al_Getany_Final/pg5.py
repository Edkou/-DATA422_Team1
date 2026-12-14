# pg5.py - Interactive data table: department budgets & inflation
from pathlib import Path

import pandas as pd
from shiny import reactive
from shiny import ui as core_ui   # core version of ui.tooltip, used for widget labels
from shiny.express import expressify, render, ui

import shared

TAB_NAME = "Data Table"

# ---------------------------------------------------------------
# 1. LOAD DATA (runs once when app.py imports this file)
#    Path is built from this file's location, so the app runs from any folder.
#    This file is in Code/Shiny App/, so go up three levels to the repo root.
# ---------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent / "Data"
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


def filter_rows(service, departments, years, labor_range):
    """Return the rows of table_df that match the widget values."""
    df = table_df
    if service != "All":
        df = df[df["service"] == service]
    if departments == shared.ALL_DEPTS:  # empty selection = show all departments
        df = df[df["dept_std"].isin(shared.dept_names)] #IN CASE OF CHANGE TO SELECTIZE: REMOVE SQUARE BRACKETS AROUND DEPARTMENTS TO WORK WITH LISTS
    else: #departemnt selected
        df = df[df["dept_std"].isin([departments])]
    start, end = years
    df = df[(df["fiscal_year"] >= start) & (df["fiscal_year"] <= end)]
    low, high = labor_range
    if (low, high) != (0, 100):  # full range = no filter, so rows with no labor share stay
        df = df[df["labor_share"].between(low, high)]
    return df


def format_table(df, dollars):
    """Pick and label the columns shown in the table. Budget is shown in millions."""
    budget_col = "budget" if dollars == "nominal" else "real"
    budget_label = "Budget ($M)" if dollars == "nominal" else "Budget (2018 $M)"

    out = df[["fiscal_year", "dept_std", "service", budget_col,
              "labor_share", "forecast"]].copy()
    out[budget_col] = (out[budget_col] / 1_000_000).round(1)
    out["forecast"] = out["forecast"].map({True: "Yes (estimate)", False: "No"})
    return out.rename(columns={
        "fiscal_year": "Fiscal Year", "dept_std": "Department",
        "service": "Service Area", budget_col: budget_label,
        "labor_share": "Labor Share (%)",
        "forecast": "CPI Forecast?",
    })


def money(x):
    """Format dollars as $1.2B or $345.6M for the summary cards."""
    return f"${x / 1e9:,.2f}B" if abs(x) >= 1e9 else f"${x / 1e6:,.1f}M"


def info(label, tip):
    """A widget label with a small hover tooltip."""
    return core_ui.tooltip(core_ui.span(label, " ⓘ"), tip)


# ---------------------------------------------------------------
# 3. THE PAGE (app.py calls this inside the "Data Table" tab)
# ---------------------------------------------------------------
@expressify   # needed so the widgets/table in this function show up on the page
def load_page():
    # Import input here so each visitor gets their own session's inputs
    from shiny.express import input

    with ui.layout_sidebar():
        # ---------------- Sidebar: the widgets ----------------
        with ui.sidebar(width=290):
            ui.input_select("dt_service", "Service area:", choices=service_choices)
            #ui.input_selectize(
            #    "dt_depts",
            #    info("Department(s):", "Pick one or more departments. The list narrows "
            #                           "to the service area chosen above. Leave empty for all."),
            #    choices=departments_for("All"), multiple=True,
            #    options={"placeholder": "All (type to search)"},
            #)
            #ui.input_slider("dt_years", "Fiscal years:", min=min_year, max=max_year,
            #                value=[min_year, max_year], sep="")
            ui.input_slider(
                "dt_labor",
                info("Labor share (%):", "Share of a department's budget that goes to "
                                         "labor (salaries and benefits)."),
                min=0, max=100, value=[0, 100], step=5, post="%",
            )
            #ui.input_radio_buttons(
            #    "dt_dollars",
            #    info("Show budget in:", "2018 dollars adjust every year's budget for "
            #                            "Seattle inflation (CPI-U), so years can be compared fairly."),
            #    choices={"nominal": "Nominal dollars",
            #             "real": "2018 dollars (inflation-adjusted)"},
            #)
            ui.input_action_button("dt_reset", "Reset filters", class_="btn-outline-secondary")

            @render.download_button(label="Download CSV", filename="seattle_budget_snapshot.csv")
            def dt_download():
                yield dt_table.data_view().to_csv(index=False)

        # ---------------- Reactive logic ----------------
        @reactive.calc
        def dt_rows():
            # Re-runs whenever one of the filter widgets changes
            return filter_rows(input.dt_service(), input.filter_dept(),
                               input.filter_years(), input.dt_labor())

        # Drill-down: when the service area changes, narrow the department list
        @reactive.effect
        @reactive.event(input.dt_service)
        def _update_departments():
            options = departments_for(input.dt_service())
            with reactive.isolate():
                keep = [d for d in input.filter_dept() if d in options]
            #ui.update_selectize("filter_dept", choices=options, selected=keep)

        # Reset button: put every widget back to its starting value
        @reactive.effect
        @reactive.event(input.dt_reset)
        def _reset_filters():
            ui.update_select("dt_service", selected="All")
            #ui.update_selectize("dt_depts", choices=departments_for("All"), selected=[])
            #ui.update_slider("dt_years", value=[min_year, max_year])
            ui.update_slider("dt_labor", value=[0, 100])
            #ui.update_radio_buttons("dt_dollars", selected="nominal")

        # ---------------- Main panel ----------------
        ui.h4("Seattle Department Budgets")
        ui.p("Each row is one department in a given fiscal year. Filters on the left can be applied, and the summary cards and table will update."
             "Column headers are clickable for sorting.",
             class_="text-muted")

        with ui.layout_columns(col_widths=[4, 4, 4]):
            with ui.value_box(theme="primary"):
                @render.text
                def vb_total_label():
                    return ("Total budget" if input.filter_dollars() == "Nominal"
                            else "Total budget (2018 $)")

                @render.text
                def vb_total():
                    df = dt_rows()
                    col = "budget" if input.filter_dollars() == "Nominal" else "real"
                    return money(df[col].sum())

                "Summed over the selected years"

            with ui.value_box(theme="bg-gradient-blue-indigo"):
                "Departments"

                @render.text
                def vb_depts():
                    return f"{dt_rows()['dept_std'].nunique()}"

                @render.text
                def vb_rows():
                    return f"{len(dt_rows())} department-years shown"

            with ui.value_box(theme="bg-gradient-indigo-purple"):
                "Labor share of budget"

                @render.text
                def vb_labor():
                    df = dt_rows()
                    total = df["budget"].sum()
                    return f"{df['labor'].sum() / total * 100:.1f}%" if total else "—"

                "Labor spending ÷ total budget"

        @render.data_frame
        def dt_table():
            return render.DataGrid(format_table(dt_rows(), input.filter_dollars()),
                                   height="520px")

        ui.p("Budget figures in millions of dollars. 2026 uses a forecasted CPI, "
             "so its inflation-adjusted values are estimates.",
             style="font-size: 0.85em; color: gray;")
