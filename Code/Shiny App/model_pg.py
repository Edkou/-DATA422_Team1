from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from shiny import reactive, req
from shiny import ui as core_ui   # core version of ui.tooltip, used for widget labels
from shiny.express import expressify, render, ui

TAB_NAME = "Models"

# ---------------------------------------------------------------
# 1. LOAD DATA AND BUILD THE DEPARTMENT-LEVEL SUMMARY
# ---------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "Data"
budget = pd.read_csv(DATA_DIR / "Budget_CPI_Analysis_Set_Cleaned.csv")


def growth(x):
    """Total change from the first to the last fiscal year (0.5 = +50%)."""
    return (x.iloc[-1] / x.iloc[0]) - 1 if len(x) > 1 and x.iloc[0] > 0 else 0


dept_yearly = budget.pivot_table(
    index=["fiscal_year", "department", "seattle_cpi_u"],
    columns="description",
    values="amount",
    aggfunc="sum",
    fill_value=0,
).reset_index()

dept_yearly["total_budget"] = dept_yearly["Labor"] + dept_yearly["Non-Labor"]
dept_yearly["labor_share"] = dept_yearly["Labor"] / dept_yearly["total_budget"]

dept_summary = dept_yearly.groupby("department").agg(
    budget_mean=("total_budget", "mean"),
    budget_std=("total_budget", "std"),
    budget_growth=("total_budget", growth),
    labor_mean=("Labor", "mean"),
    labor_std=("Labor", "std"),
    labor_growth=("Labor", growth),
    share_mean=("labor_share", "mean"),
    share_std=("labor_share", "std"),
).fillna(0)

# Feature labels shown in the widgets, tables and plots
FEATURE_LABELS = {
    "budget_mean": "Average total budget",
    "budget_growth": "Total budget growth",
    "labor_mean": "Average labor budget",
    "labor_growth": "Labor budget growth",
    "share_mean": "Average labor share",
    "share_std": "Labor share volatility",
}
ALL_FEATURES = list(FEATURE_LABELS)

COLOR_LABELS = {
    "share_mean": "Average labor share",
    "budget_growth": "Total budget growth",
    "labor_growth": "Labor budget growth",
    "budget_mean": "Average total budget (log10 $)",
}

dept_choices = sorted(dept_summary.index.tolist())
n_years = dept_yearly["fiscal_year"].nunique()


# ---------------------------------------------------------------
# 2. MODEL HELPERS
# ---------------------------------------------------------------
def fit_pca(features, excluded):
    """Standardize the chosen features, fit PCA, and return everything the page needs."""
    df = dept_summary.drop(index=list(excluded), errors="ignore")
    X_scaled = StandardScaler().fit_transform(df[features])

    k = len(features)
    pca = PCA(n_components=k)
    scores = pca.fit_transform(X_scaled)
    pc_cols = [f"PC{i + 1}" for i in range(k)]

    scores_df = df.copy()
    for i, col in enumerate(pc_cols):
        scores_df[col] = scores[:, i]
    scores_df["distance"] = np.sqrt(scores_df["PC1"] ** 2 + scores_df["PC2"] ** 2)

    loadings = pd.DataFrame(pca.components_.T, index=features, columns=pc_cols)
    explained = pd.DataFrame({
        "Component": pc_cols,
        "Variance explained (%)": pca.explained_variance_ratio_ * 100,
    })
    explained["Cumulative (%)"] = explained["Variance explained (%)"].cumsum()
    return {"scores": scores_df, "loadings": loadings, "explained": explained,
            "features": features}


def describe_pc(loadings, pc, n=2):
    """Plain-English description of what drives a component."""
    top = loadings[pc].abs().sort_values(ascending=False).head(n).index
    parts = [f"{FEATURE_LABELS[f].lower()} ({'+' if loadings.loc[f, pc] > 0 else '−'})"
             for f in top]
    return ", ".join(parts)


def info(label, tip):
    """A widget label with a small hover tooltip."""
    return core_ui.tooltip(core_ui.span(label, " ⓘ"), tip)


MODEL_SUMMARY = """
**Goal.** Seattle city departments differ a lot in size, in how much of their budget
goes to labor, and in how fast their budgets have grown. This model uses
**Principal Component Analysis (PCA)** to compress those differences into two
dimensions so that departments with similar budget behavior sit close together.

**Data.** The inflation-linked budget file (`Budget_CPI_Analysis_Set_Cleaned.csv`),
pivoted to one row per department per fiscal year, split into *Labor* and *Non-Labor*
spending.

**Features (one row per department).**
- *Average total budget* and *average labor budget* across all fiscal years
- *Total budget growth* and *labor budget growth*: change from the first to the last year
- *Average labor share*: labor spending ÷ total budget, averaged over years
- *Labor share volatility*: standard deviation of that share over the years

**Method.**
1. Summarize each department with the six features above (missing values set to 0).
2. Standardize every feature (mean 0, standard deviation 1) so large-dollar features
   do not dominate.
3. Fit PCA. Each component is a weighted blend of the features, ordered by how much
   of the variation it captures.
4. Plot every department by its PC1 and PC2 scores.

**How to read the results.** Departments close together behave similarly. A department
far from the center is unusual. The *loadings* show which features drive each
component. The signs of a component are arbitrary, so focus on which features move
together and which move in opposition.

**Limits.** PCA is descriptive, not predictive. It is sensitive to extreme departments,
because standardizing does not remove outliers, and growth rates for tiny budgets can
be very large. Use the widgets to remove features or departments and see how the picture changes.
"""


# ---------------------------------------------------------------
# 3. THE PAGE (app.py calls this inside the "Models" tab)
# ---------------------------------------------------------------
@expressify   # needed so the widgets/plots in this function show up on the page
def load_page():
    # Import input here so each visitor gets their own session's inputs
    from shiny.express import input

    with ui.layout_sidebar():
        # ---------------- Sidebar: the widgets ----------------
        with ui.sidebar(width=290):
            ui.input_checkbox_group(
                "m_features",
                info("Model features:", "Choose which summary features go into the PCA. "
                                        "At least two are needed. The model refits instantly."),
                choices=FEATURE_LABELS,
                selected=ALL_FEATURES,
            )
            ui.input_selectize(
                "m_exclude",
                info("Exclude from model:", "Remove departments before fitting, for example "
                                            "extreme outliers, and see how the components change."),
                choices=dept_choices, multiple=True,
                options={"placeholder": "None (type to search)"},
            )
            ui.input_selectize(
                "m_highlight",
                info("Highlight department(s):", "Circle these departments on the PCA map."),
                choices=dept_choices, multiple=True,
                options={"placeholder": "None (type to search)"},
            )
            ui.input_select("m_color", "Color points by:", choices=COLOR_LABELS)
            ui.input_slider(
                "m_labels",
                info("Label most extreme:", "Number of departments labeled on the map, "
                                            "chosen by distance from the center."),
                min=0, max=20, value=8, step=1,
            )
            ui.input_switch("m_arrows", "Show feature arrows (biplot)", value=True)
            ui.input_action_button("m_reset", "Reset filters", class_="btn-outline-secondary")

            @render.download_button(label="Download scores CSV", filename="seattle_pca_scores.csv")
            def m_download():
                yield m_table_df().to_csv(index=False)

        # ---------------- Reactive logic ----------------
        @reactive.calc
        def m_features():
            feats = list(input.m_features())
            req(len(feats) >= 2)   # PCA map needs at least two components
            return feats

        @reactive.calc
        def m_model():
            # Re-runs whenever the feature or exclusion widgets change
            feats = m_features()
            excluded = list(input.m_exclude())
            req(len(dept_summary) - len(excluded) > len(feats))
            return fit_pca(feats, excluded)

        @reactive.calc
        def m_table_df():
            s = m_model()["scores"].reset_index()
            out = pd.DataFrame({
                "Department": s["department"],
                "Avg Budget ($M)": (s["budget_mean"] / 1e6).round(1),
                "Budget Growth (%)": (s["budget_growth"] * 100).round(1),
                "Labor Growth (%)": (s["labor_growth"] * 100).round(1),
                "Avg Labor Share (%)": (s["share_mean"] * 100).round(1),
                "PC1": s["PC1"].round(3),
                "PC2": s["PC2"].round(3),
                "Distance from Center": s["distance"].round(3),
            })
            return out.sort_values("PC2", ascending=False).reset_index(drop=True)

        # Reset button: put every widget back to its starting value
        @reactive.effect
        @reactive.event(input.m_reset)
        def _reset_filters():
            ui.update_checkbox_group("m_features", selected=ALL_FEATURES)
            ui.update_selectize("m_exclude", selected=[])
            ui.update_selectize("m_highlight", selected=[])
            ui.update_select("m_color", selected="share_mean")
            ui.update_slider("m_labels", value=8)
            ui.update_switch("m_arrows", value=True)

        # ---------------- Main panel ----------------
        ui.h4("Model: PCA of Seattle Department Budgets")
        ui.p("Principal Component Analysis groups departments by how large their budgets are, "
             "how fast they grew, and how much goes to labor. Change the model features, exclude "
             "departments, or highlight departments on the left and every result will update.",
             class_="text-muted")

        with ui.layout_columns(col_widths=[3, 3, 3, 3]):
            with ui.value_box(theme="primary"):
                "PC1 variance explained"

                @render.text
                def vb_pc1():
                    return f"{m_model()['explained'].iloc[0, 1]:.1f}%"

                "Largest single pattern"

            with ui.value_box(theme="bg-gradient-blue-indigo"):
                "PC2 variance explained"

                @render.text
                def vb_pc2():
                    return f"{m_model()['explained'].iloc[1, 1]:.1f}%"

                "Second pattern"

            with ui.value_box(theme="bg-gradient-indigo-purple"):
                "PC1 + PC2 combined"

                @render.text
                def vb_cum():
                    return f"{m_model()['explained'].iloc[1, 2]:.1f}%"

                "Shown on the PCA map"

            with ui.value_box(theme="bg-gradient-purple-red"):
                "Departments modeled"

                @render.text
                def vb_n():
                    return f"{len(m_model()['scores'])}"

                @render.text
                def vb_n_sub():
                    return f"{len(m_model()['features'])} features, {n_years} fiscal years"

        with ui.navset_card_tab(id="m_tabs"):

            # ---------- Tab 1: model summary ----------
            with ui.nav_panel("Model Summary"):
                ui.markdown(MODEL_SUMMARY)

                ui.h5("Results for the current settings")

                @render.ui
                def m_results_summary():
                    model = m_model()
                    ex, ld, sc = model["explained"], model["loadings"], model["scores"]
                    top = sc.sort_values("distance", ascending=False).head(3).index.tolist()
                    return core_ui.tags.ul(
                        core_ui.tags.li(
                            f"PC1 explains {ex.iloc[0, 1]:.1f}% of the variation and is driven mostly by "
                            f"{describe_pc(ld, 'PC1')}."),
                        core_ui.tags.li(
                            f"PC2 explains {ex.iloc[1, 1]:.1f}% and is driven mostly by "
                            f"{describe_pc(ld, 'PC2')}."),
                        core_ui.tags.li(
                            f"Together the two components capture {ex.iloc[1, 2]:.1f}% of the variation "
                            f"across {len(sc)} departments."),
                        core_ui.tags.li(
                            f"Most unusual departments (farthest from the center): {', '.join(top)}."),
                    )

                ui.h5("Variance explained")

                @render.data_frame
                def m_explained_table():
                    df = m_model()["explained"].round(2)
                    return render.DataGrid(df, width="100%")

            # ---------- Tab 2: PCA map ----------
            with ui.nav_panel("PCA Map"):
                ui.p("Each point is a department. Departments close together have similar budget "
                     "patterns. Use the sidebar to color, label, and highlight.",
                     class_="text-muted")

                @render.plot(height=620)
                def m_map():
                    model = m_model()
                    sc, ld, ex = model["scores"], model["loadings"], model["explained"]
                    color_col = input.m_color()
                    vals = sc[color_col]
                    if color_col == "budget_mean":
                        vals = np.log10(vals.clip(lower=1))

                    with sns.axes_style("whitegrid"):
                        fig, ax = plt.subplots()
                    pts = ax.scatter(sc["PC1"], sc["PC2"], c=vals, cmap="viridis",
                                     s=70, alpha=0.85, edgecolor="white", linewidth=0.6)
                    cbar = fig.colorbar(pts, ax=ax)
                    cbar.set_label(COLOR_LABELS[color_col])
                    ax.axhline(0, color="gray", lw=0.8, ls="--")
                    ax.axvline(0, color="gray", lw=0.8, ls="--")

                    # Highlighted departments get a red ring and a bold label
                    hl = [d for d in input.m_highlight() if d in sc.index]
                    if hl:
                        ax.scatter(sc.loc[hl, "PC1"], sc.loc[hl, "PC2"], s=260,
                                   facecolors="none", edgecolors="red", linewidths=2)

                    # Label the most extreme departments plus the highlighted ones
                    n_lab = input.m_labels()
                    to_label = list(sc.sort_values("distance", ascending=False).head(n_lab).index)
                    to_label += [d for d in hl if d not in to_label]
                    for dept in to_label:
                        ax.annotate(dept, (sc.loc[dept, "PC1"], sc.loc[dept, "PC2"]),
                                    xytext=(5, 5), textcoords="offset points", fontsize=8,
                                    fontweight="bold" if dept in hl else "normal",
                                    color="red" if dept in hl else "black")

                    # Biplot arrows: how each feature pulls on PC1 and PC2
                    if input.m_arrows():
                        scale = np.abs(sc[["PC1", "PC2"]].values).max() * 0.8
                        for feat in ld.index:
                            dx, dy = ld.loc[feat, "PC1"] * scale, ld.loc[feat, "PC2"] * scale
                            ax.annotate("", xy=(dx, dy), xytext=(0, 0),
                                        arrowprops=dict(arrowstyle="->", color="firebrick", lw=1.3))
                            ax.text(dx * 1.07, dy * 1.07, FEATURE_LABELS[feat], color="firebrick",
                                    fontsize=8, ha="center", va="center")

                    ax.set_xlabel(f"PC1 ({ex.iloc[0, 1]:.1f}% of variance)")
                    ax.set_ylabel(f"PC2 ({ex.iloc[1, 1]:.1f}% of variance)")
                    ax.set_title("Seattle departments in principal component space")
                    fig.tight_layout()
                    return fig

            # ---------- Tab 3: scree plot ----------
            with ui.nav_panel("Variance Explained"):
                ui.p("How much of the variation each component captures. A steep drop after the "
                     "first components means a few dimensions describe most of the differences.",
                     class_="text-muted")

                @render.plot(height=420)
                def m_scree():
                    ex = m_model()["explained"]
                    with sns.axes_style("whitegrid"):
                        fig, ax = plt.subplots()
                    ax.bar(ex["Component"], ex["Variance explained (%)"], color="steelblue",
                           label="Per component")
                    ax.plot(ex["Component"], ex["Cumulative (%)"], color="firebrick",
                            marker="o", label="Cumulative")
                    for i, v in enumerate(ex["Variance explained (%)"]):
                        ax.text(i, v + 1, f"{v:.1f}%", ha="center", fontsize=9)
                    ax.set_ylim(0, 105)
                    ax.set_ylabel("Variance explained (%)")
                    ax.set_title("Scree plot")
                    ax.legend(loc="center right")
                    fig.tight_layout()
                    return fig

            # ---------- Tab 4: loadings ----------
            with ui.nav_panel("Feature Loadings"):
                ui.p("Loadings show how strongly each feature contributes to each component. "
                     "Dark red or blue means a strong pull. Features with the same sign move together.",
                     class_="text-muted")

                @render.plot(height=420)
                def m_loadings():
                    ld = m_model()["loadings"].copy()
                    ld.index = [FEATURE_LABELS[f] for f in ld.index]
                    with sns.axes_style("white"):
                        fig, ax = plt.subplots()
                    sns.heatmap(ld, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                                vmin=-1, vmax=1, linewidths=0.5, ax=ax,
                                cbar_kws={"label": "Loading"})
                    ax.set_title("Feature loadings by component")
                    ax.set_ylabel("")
                    fig.tight_layout()
                    return fig

            # ---------- Tab 5: distribution of scores ----------
            with ui.nav_panel("Rankings"):
                ui.input_radio_buttons(
                    "m_rank_pc", "Rank departments by:",
                    choices={"PC1": "PC1 score", "PC2": "PC2 score"},
                    inline=True,
                )
                ui.input_slider("m_rank_n", "Departments to show (each end):",
                                min=3, max=15, value=8, step=1)

                @render.plot(height=520)
                def m_rank():
                    sc = m_model()["scores"]
                    pc = input.m_rank_pc()
                    n = input.m_rank_n()
                    s = sc[pc].sort_values()
                    picked = pd.concat([s.head(n), s.tail(n)])
                    picked = picked[~picked.index.duplicated()]
                    colors = ["firebrick" if v > 0 else "steelblue" for v in picked.values]
                    with sns.axes_style("whitegrid"):
                        fig, ax = plt.subplots()
                    ax.barh(picked.index, picked.values, color=colors)
                    ax.axvline(0, color="black", lw=0.8)
                    ax.set_xlabel(f"{pc} score")
                    ax.set_title(f"Departments with the lowest and highest {pc} scores")
                    fig.tight_layout()
                    return fig

            # ---------- Tab 6: results table ----------
            with ui.nav_panel("Results Table"):
                ui.p("Model inputs and scores for every department. Column headers are clickable "
                     "for sorting, and each column has a filter box.",
                     class_="text-muted")

                @render.data_frame
                def m_table():
                    return render.DataGrid(m_table_df(), filters=True, height="520px")

                @render.data_frame
                def m_loadings_table():
                    ld = m_model()["loadings"].round(3).copy()
                    ld.insert(0, "Feature", [FEATURE_LABELS[f] for f in ld.index])
                    return render.DataGrid(ld.reset_index(drop=True), width="100%")

        ui.p("Growth is the change from each department's first to last fiscal year in the data. "
             "Budget figures are nominal dollars, in millions where noted.",
             style="font-size: 0.85em; color: gray;")
