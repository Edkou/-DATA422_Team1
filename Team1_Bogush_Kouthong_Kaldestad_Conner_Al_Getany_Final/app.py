# Caelin Conner (page system) / Eddy Kouthong (sidebar widgets)
# app.py
# 12/7/2026
# This version of app.py loads each tab in a separate file labeled pg1 through pgX where X is the number of pages.
# The sidebar with the five filter widgets (shared by every page) is built below.

#basic shiny
from functools import partial

#import navbar
from shiny import ui as core_ui
from shiny.express import input, render, ui
from shiny.ui import navbar_options, page_navbar

import shared  # shared data and filters (Eddy)

import overview_pg, viz_pg, pg5, model_pg #insert new pages here and below in pages
pages = [overview_pg, viz_pg, pg5, model_pg]

# ---- Eddy: the five reactive widgets (one sidebar shared by every page) ----
filters = core_ui.sidebar(
    core_ui.h4("Filters"),
    # Widget 1: fiscal year range
    core_ui.input_slider("filter_years", "Fiscal years", min=shared.first_year, max=shared.last_year,
                         value=(shared.first_year, shared.last_year), step=1, sep=""),
    # Widget 2: department
    core_ui.input_selectize("filter_dept", "Department", choices=[shared.ALL_DEPTS] + list(shared.dept_names), #multiple=True,
                         selected=shared.ALL_DEPTS,
                        options={
                            'hideSelected':False
                        }),
    # Widget 3: spending type
    core_ui.input_radio_buttons("filter_spend", "Spending type", choices=["Labor", "Non-Labor", "Both"], selected="Both"),
    # Widget 4: real or nominal dollars
    core_ui.input_radio_buttons("filter_dollars", "Dollars", choices=["Real (2018 dollars)", "Nominal"],
                                selected="Real (2018 dollars)"),
    # Widget 5: include the forecast year
    core_ui.input_checkbox("filter_forecast", "Include FY2026 (inflation is a forecast)", value=True),
    core_ui.hr(),
    core_ui.p("These filters apply to every tab.", class_="text-muted small"),
    width=290,
)

#install options
ui.page_opts(
    title='Team1: Seattle Inflation Data',
    page_fn = partial(
        page_navbar,
        id='tab_menu',
        sidebar=filters,
        navbar_options=navbar_options(position='sticky-top')
        )
    )

#create each page
for page in pages:
    with ui.nav_panel(page.TAB_NAME):
        page.load_page()
