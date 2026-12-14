# viz_pg.py - Visualizations tab: five graphics that describe our project outcomes.
#
# Every graphic reacts to the five filter widgets in app.py's sidebar
# (fiscal years, department, spending type, dollars, include FY2026 forecast)
# through shared.py, so the whole tab updates together.
#
# Central question: are wage-related costs in Seattle's city government growing
# faster than the city's budget and faster than inflation?

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from shiny import reactive
from shiny.express import expressify, render, ui

import shared

TAB_NAME = "Visualizations"

# ---------------------------------------------------------------
# Colors (checked for color-blind safety). Blue = spending / growth,
# orange = prices / second category, red = decline, gray = neutral.
# ---------------------------------------------------------------
BLUE, ORANGE, RED, GRAY = "#257de0", "#f47230", "#ec4647", "#9c9c9c"
DIVERGING = LinearSegmentedColormap.from_list(
    "shrink_grow", ["#a8282a", RED, "#efefef", "#338ced", "#0f4a96"])

plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "font.size": 10,
})

MIN_DEPT_BUDGET = 10e6   # departments smaller than $10M in the first year are left out of Figure 4


# ---------------------------------------------------------------
# Helper functions (plain pandas, easy to test outside Shiny)
# ---------------------------------------------------------------
def yearly_totals(budget_f):
    """One row per fiscal year: nominal spending, real spending, Seattle CPI-U, forecast flag."""
    return budget_f.groupby("fiscal_year").agg(
        nominal=("amount", "sum"), real=("real_amount", "sum"), value=("value", "sum"),
        cpi=("seattle_cpi_u", "first"), forecast=("cpi_is_forecast", "first"))


def pct_change(first, last):
    return (last / first - 1) * 100 if first else np.nan


def money_scale(max_value):
    """Pick billions or millions so axis numbers stay short."""
    return (1e9, "billions") if max_value >= 1e9 else (1e6, "millions")


def new_figure():
    """Every figure uses dpi=100 so text is the same size on every computer.
    No layout engine is set: Shiny applies a tight layout after it resizes the plot
    to fit the card, which keeps long labels from being cut off."""
    return plt.subplots(dpi=100)


def empty_figure(message):
    fig, ax = new_figure()
    ax.axis("off")
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=11, color="#666666", wrap=True)
    return fig


def shade_forecast(ax, years, forecast):
    """Gray band over years that use the forecast CPI (FY2026)."""
    fc_years = [y for y, f in zip(years, forecast) if f]
    if fc_years:
        ax.axvspan(min(fc_years) - 0.5, max(fc_years) + 0.5, color="#f2f2f2", zorder=0)
        ax.text(max(fc_years), ax.get_ylim()[0], " forecast\n CPI", ha="center", va="bottom",
                fontsize=8, color="#666666")


def department_change(budget_all):
    """Percent change in each department's spending from the first to the last selected year."""
    by_year = budget_all.pivot_table(index="dept_std", columns="fiscal_year",
                                     values="value", aggfunc="sum")
    if by_year.shape[1] < 2:          # need two different years to measure a change
        return pd.DataFrame(), None, None
    first, last = by_year.columns.min(), by_year.columns.max()
    out = by_year[[first, last]].dropna()
    out = out[out[first] > 0]
    out["change"] = (out[last] / out[first] - 1) * 100
    return out, first, last


def department_profile(budget_real):
    """Labor share, median hourly pay, employee count, and real labor change for each department."""
    spend = budget_real.pivot_table(index="dept_std", columns="description",
                                    values="real_amount", aggfunc="sum").reindex(columns=["Labor", "Non-Labor"]).fillna(0)
    prof = pd.DataFrame({"labor_share": spend["Labor"] / spend.sum(axis=1) * 100})
    pay = shared.wages.groupby("dept_std")["hourly_rate"].agg(median_pay="median", employees="count")
    prof = prof.join(pay, how="inner").dropna(subset=["labor_share"])

    labor = budget_real[budget_real["description"] == "Labor"].pivot_table(
        index="dept_std", columns="fiscal_year", values="real_amount", aggfunc="sum")
    if labor.shape[1] >= 2:
        first, last = labor.columns.min(), labor.columns.max()
        start = labor[first].where(labor[first] > 0)
        prof["real_labor_change"] = ((labor[last] / start - 1) * 100).reindex(prof.index)
    else:
        prof["real_labor_change"] = np.nan
    prof["status"] = np.select(
        [prof["real_labor_change"] >= 0, prof["real_labor_change"] < 0],
        ["Labor spending kept pace with inflation", "Labor spending fell behind inflation"],
        default="Not enough years to compare")
    return prof


# ---------------------------------------------------------------
# THE PAGE (app.py calls this inside the "Visualizations" tab)
# ---------------------------------------------------------------
@expressify
def load_page():
    from shiny.express import input   # each visitor gets their own inputs

    # Filtered data built from the five sidebar widgets. This uses shared.filter_budget
    # with this visitor's own `input`, so the tab updates for every user.
    @reactive.calc
    def v_budget():
        return shared.filter_budget(input.filter_years(), input.filter_dept(), input.filter_spend(),
                                    input.filter_dollars(), input.filter_forecast())

    @reactive.calc
    def v_yearly():
        return yearly_totals(v_budget())

    @reactive.calc
    def v_all_depts():
        # Same filters, but every department, so Figure 4 can rank them
        # and highlight the department chosen in the sidebar.
        return shared.filter_budget(input.filter_years(), shared.ALL_DEPTS, input.filter_spend(),
                                    input.filter_dollars(), input.filter_forecast())

    def unit():
        return "real 2018 dollars" if input.filter_dollars().startswith("Real") else "nominal dollars"

    @reactive.calc
    def v_dept_profile():
        # One row per department: labor share, median pay, employees, and whether its labor
        # spending kept up with inflation. Labor share needs both spending types, so this
        # ignores the spending-type widget; the inflation test always uses real dollars.
        both = shared.filter_budget(input.filter_years(), shared.ALL_DEPTS, "Both",
                                    "Real 2018 dollars", input.filter_forecast())
        prof = department_profile(both)
        return prof

    def selected_dept():
        d = input.filter_dept()
        return None if d == shared.ALL_DEPTS else d

    def scope_label():
        return selected_dept() or "All departments"

    # ---------------- Sidebar ----------------
    with ui.layout_sidebar():
        with ui.sidebar(width=290):
              # Widget 3: spending type
            ui.input_radio_buttons("filter_spend", "Spending type", choices=["Labor", "Non-Labor", "Both"], selected="Both")
        
    
        # ---------------- Header ----------------
        ui.h4("Project Outcomes: Is City Spending Keeping Up With Inflation?")
        ui.p("These five graphics summarize what we found. Use the filters in the sidebar "
             "(years, department, spending type, dollars, and the FY2026 forecast) and every "
             "graphic and number on this page updates.", class_="text-muted")
    
        # ---------------- Headline numbers ----------------
        with ui.layout_columns(col_widths=[4, 4, 4]):
            with ui.value_box(theme="primary"):
                "Spending change (before inflation)"
    
                @render.text
                def v_vb_spend():
                    y = v_yearly()
                    return "—" if len(y) < 2 else f"{pct_change(y['nominal'].iloc[0], y['nominal'].iloc[-1]):+.1f}%"
    
                @render.text
                def v_vb_spend_sub():
                    y = v_yearly()
                    return f"{scope_label()}, FY{y.index.min()}–FY{y.index.max()}" if len(y) else ""
    
            with ui.value_box(theme="bg-gradient-orange-red"):
                "Seattle prices (CPI-U) change"
    
                @render.text
                def v_vb_cpi():
                    y = v_yearly()
                    return "—" if len(y) < 2 else f"{pct_change(y['cpi'].iloc[0], y['cpi'].iloc[-1]):+.1f}%"
    
                "Inflation over the same years"
    
            with ui.value_box(theme="bg-gradient-blue-indigo"):
                "Spending change after inflation"
    
                @render.text
                def v_vb_real():
                    y = v_yearly()
                    return "—" if len(y) < 2 else f"{pct_change(y['real'].iloc[0], y['real'].iloc[-1]):+.1f}%"
    
                @render.text
                def v_vb_verdict():
                    y = v_yearly()
                    if len(y) < 2:
                        return "Select at least two years"
                    return ("Kept pace with inflation" if y["real"].iloc[-1] >= y["real"].iloc[0]
                            else "Fell behind inflation")
    
        # ---------------- Figure 1 + Figure 2 ----------------
        with ui.layout_columns(col_widths=[6, 6]):
            with ui.card(full_screen=True):
                ui.card_header("Figure 1. Spending growth vs. inflation")
    
                @render.plot(alt="Line chart comparing growth in city spending with growth in Seattle prices, both indexed to 100 in the first selected year.")
                def v_fig1():
                    y = v_yearly()
                    if len(y) < 2:
                        return empty_figure("Select at least two fiscal years.")
                    fig, ax = new_figure()
                    spend_idx = y["nominal"] / y["nominal"].iloc[0] * 100
                    cpi_idx = y["cpi"] / y["cpi"].iloc[0] * 100
                    ax.plot(y.index, spend_idx, color=BLUE, lw=2, marker="o", ms=6, label="City spending")
                    ax.plot(y.index, cpi_idx, color=ORANGE, lw=2, marker="o", ms=6, label="Seattle prices (CPI-U)")
                    ax.axhline(100, color=GRAY, lw=0.8)
                    ax.set_xticks(y.index)
                    ax.set_xlabel("Fiscal year")
                    ax.set_ylabel(f"Index (FY{y.index.min()} = 100)")
                    ax.set_title(scope_label(), fontsize=10, loc="left", color="#444444")
                    ax.legend(frameon=False, loc="upper left")
                    shade_forecast(ax, y.index, y["forecast"])
                    return fig
    
                ui.card_footer("Both lines start at 100. When the blue line is above the orange line, "
                               "spending grew faster than prices; when it is below, spending lost "
                               "buying power. Spending is in nominal dollars here so it can be "
                               "compared with prices.")
    
            with ui.card(full_screen=True):
                ui.card_header("Figure 2. Labor vs. non-labor spending by year")
    
                @render.plot(alt="Stacked bar chart of labor and non-labor spending for each fiscal year, with the labor share labeled above each bar.")
                def v_fig2():
                    b = v_budget()
                    if b.empty:
                        return empty_figure("No spending matches these filters.")
                    split = b.pivot_table(index="fiscal_year", columns="description",
                                          values="value", aggfunc="sum").fillna(0)
                    div, word = money_scale(split.sum(axis=1).max())
                    fig, ax = new_figure()
                    bottom = np.zeros(len(split))
                    for col, color in (("Labor", BLUE), ("Non-Labor", ORANGE)):
                        if col in split:
                            ax.bar(split.index, split[col] / div, bottom=bottom, color=color,
                                   edgecolor="white", linewidth=1.5, width=0.7, label=col)
                            bottom += split[col].values / div
                    if {"Labor", "Non-Labor"} <= set(split.columns):
                        share = split["Labor"] / split.sum(axis=1) * 100
                        for x, top, s in zip(split.index, bottom, share):
                            ax.text(x, top, f"{s:.0f}%", ha="center", va="bottom", fontsize=8, color="#444444")
                    ax.set_ylim(0, bottom.max() * 1.12)
                    ax.set_xticks(split.index)
                    ax.set_xlabel("Fiscal year")
                    ax.set_ylabel(f"Spending ({word} of {unit()})")
                    ax.set_title(scope_label(), fontsize=10, loc="left", color="#444444")
                    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
                    return fig
    
                ui.card_footer("Labels above the bars show the share of spending that goes to labor "
                               "(salaries and benefits). A sudden jump in that share, as in FY2025, "
                               "can mean costs were moved between categories, not that pay rose.")
    
        # ---------------- Figure 3 ----------------
        with ui.card(full_screen=True):
            ui.card_header("Figure 3. Spending growth by service area")
    
            @render.plot(height=380, alt="Heatmap of spending for each service area and year, indexed to 100 in the first selected year.")
            def v_fig3():
                b = v_budget()
                grid = b.pivot_table(index="service", columns="fiscal_year", values="value", aggfunc="sum")
                if grid.shape[1] < 2:
                    return empty_figure("Select at least two fiscal years.")
                first = grid.columns.min()
                idx = grid.div(grid[first].where(grid[first] > 0), axis=0) * 100
                idx = idx.dropna(how="all").sort_values(grid.columns.max(), ascending=False)
                if idx.empty:
                    return empty_figure("No spending matches these filters.")
                fig, ax = new_figure()
                spread = float(np.clip(np.nanmax(np.abs(idx.values - 100)), 25, 60))
                im = ax.imshow(idx.values, cmap=DIVERGING, vmin=100 - spread, vmax=100 + spread, aspect="auto")
                for i in range(idx.shape[0]):
                    for j in range(idx.shape[1]):
                        v = idx.values[i, j]
                        if np.isfinite(v):
                            strong = abs(v - 100) > spread * 0.6
                            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=9,
                                    color="white" if strong else "#191919")
                ax.set_xticks(range(idx.shape[1]), [str(c) for c in idx.columns])
                ax.set_yticks(range(idx.shape[0]), idx.index)
                ax.grid(False)
                for s in ax.spines.values():
                    s.set_visible(False)
                ax.set_xlabel("Fiscal year")
                cbar = fig.colorbar(im, ax=ax, shrink=0.85)
                cbar.set_label(f"Index (FY{first} = 100)")
                return fig
    
            ui.card_footer("Each row starts at 100. Blue cells grew compared with the first year and "
                           "red cells shrank. With 'real 2018 dollars' selected, a value below 100 "
                           "means that service area lost buying power to inflation.")
    
        # ---------------- Figure 4 + Figure 5 ----------------
        with ui.layout_columns(col_widths=[6, 6]):
            with ui.card(full_screen=True):
                ui.card_header("Figure 4. Change in spending by department")
    
                @render.plot(height=620, alt="Horizontal bar chart ranking departments by the percent change in their spending between the first and last selected years.")
                def v_fig4():
                    change, first, last = department_change(v_all_depts())
                    if first is None or change.empty:
                        return empty_figure("Select at least two fiscal years.")
                    pick = selected_dept()
                    keep = (change[first] >= MIN_DEPT_BUDGET) | (change.index == pick)
                    change = change[keep].sort_values("change")
                    fig, ax = new_figure()
                    colors = [BLUE if v >= 0 else RED for v in change["change"]]
                    bars = ax.barh(change.index, change["change"], color=colors, height=0.7)
                    ax.axvline(0, color="#444444", lw=0.8)
                    ax.grid(axis="y", visible=False)
                    ax.tick_params(axis="y", labelsize=8)
                    if pick in change.index:
                        i = list(change.index).index(pick)
                        bars[i].set_edgecolor("#191919")
                        bars[i].set_linewidth(2)
                        ax.get_yticklabels()[i].set_fontweight("bold")
                    ax.set_xlabel(f"% change, FY{first}–FY{last}\n({unit()})")
                    return fig
    
                ui.card_footer("Departments with at least $10 million in the first selected year. "
                               "Blue bars grew and red bars shrank. The department chosen in the "
                               "sidebar is outlined in black.")
    
            with ui.card(full_screen=True):
                ui.card_header("Figure 5. Pay, labor share, and whether labor spending kept up with inflation")
    
                @render.plot(height=620, alt="Scatter plot of departments by labor share of spending and median hourly pay. Dot size shows employees; color and shape show whether labor spending kept pace with inflation.")
                def v_fig5():
                    prof = v_dept_profile()
                    if prof.empty:
                        return empty_figure("No departments with both budget and wage data.")
                    pick = selected_dept()
                    size = 25 + prof["employees"] / prof["employees"].max() * 650
                    fig, ax = new_figure()
                    styles = [  # color AND shape, so the groups can be told apart without color
                        ("Labor spending kept pace with inflation", BLUE, "o"),
                        ("Labor spending fell behind inflation", RED, "^"),
                        ("Not enough years to compare", GRAY, "s"),
                    ]
                    for label, color, marker in styles:
                        g = prof[prof["status"] == label]
                        if len(g):
                            ax.scatter(g["labor_share"], g["median_pay"], s=size[g.index], color=color,
                                       marker=marker, alpha=0.6, edgecolor="white", linewidth=1,
                                       label=f"{label} ({len(g)})")
                    # Label the largest employers, skipping any that would sit on top of another label
                    to_label, placed = [], []
                    for dept, r in prof.sort_values("employees", ascending=False).iterrows():
                        if len(to_label) == 5:
                            break
                        if all(abs(r["labor_share"] - qx) > 20 or abs(r["median_pay"] - qy) > 2.5 for qx, qy in placed):
                            to_label.append(dept)
                            placed.append((r["labor_share"], r["median_pay"]))
                    if pick in prof.index:
                        r = prof.loc[pick]
                        ax.scatter(r["labor_share"], r["median_pay"], s=size[pick] + 160,
                                   facecolors="none", edgecolors="#191919", linewidths=2)
                        if pick not in to_label:
                            to_label.append(pick)
                    for dept in to_label:
                        r = prof.loc[dept]
                        right = r["labor_share"] > 60
                        ax.annotate(dept, (r["labor_share"], r["median_pay"]),
                                    xytext=(-8 if right else 8, 5), textcoords="offset points", fontsize=8,
                                    ha="right" if right else "left",
                                    fontweight="bold" if dept == pick else "normal")
                    ax.set_xlim(0, 105)
                    ax.set_xlabel("Labor share of spending (%)")
                    ax.set_ylabel("Median hourly pay ($)")
                    legend = ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12),
                                       ncol=1, fontsize=8, markerscale=0.5)
                    for h in getattr(legend, "legend_handles", None) or legend.legendHandles:  # name differs by matplotlib version
                        h.set_sizes([60])
                    return fig
    
                ui.card_footer("Each dot is a department; larger dots have more employees. Departments "
                               "on the right spend most of their budget on pay, so wage increases affect "
                               "their costs the most. Blue circles: labor spending grew faster than "
                               "inflation over the selected years. Red triangles: it fell behind. The "
                               "selected department is circled. Pay comes from the wage data, a single "
                               "snapshot, so it shows current pay, not pay over time.")
    
        ui.p("Budget data: City of Seattle Operating Budget. Inflation: Seattle OERF CPI-U. "
             "Pay: City of Seattle Wage Data. FY2026 uses a forecast CPI, so its inflation-adjusted "
             "values are estimates.", style="font-size: 0.85em; color: gray;")
