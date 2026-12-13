from shiny.express import expressify, ui

TAB_NAME = "Overview"

# ---------------------------------------------------------------
# Styling: mirrors the project overview PDF (plain document look:
# sans-serif section headings, serif body text, italic blue links).
# ---------------------------------------------------------------
PAGE_CSS = """
.ov-doc { max-width: 820px; margin: 0 auto; padding: 1.5rem 1rem 3rem 1rem;
          font-family: 'Times New Roman', Times, serif; font-size: 1.05rem;
          line-height: 1.5; color: #000; }
.ov-doc h2 { font-family: Arial, Helvetica, sans-serif; font-weight: 400;
             font-size: 1.9rem; margin: 2rem 0 1.2rem 0; color: #000; }
.ov-doc p  { margin: 0 0 1.3rem 0; }
.ov-doc .ov-question { font-weight: bold; }
.ov-doc .ov-followups p { margin-bottom: 0; }
.ov-doc .ov-followups { margin-bottom: 1.3rem; }
.ov-doc .ov-link { font-style: italic; }
.ov-doc .ov-link a { color: #1155cc; word-break: break-all; }
"""


def dataset_link(url):
    """An italic 'Link: <url>' line, styled like the PDF."""
    return ui.p("Link: ", ui.a(url, href=url, target="_blank"), class_="ov-link")


# ---------------------------------------------------------------
# THE PAGE (app.py calls this inside the "Overview" tab)
# ---------------------------------------------------------------
@expressify
def load_page():
    ui.tags.style(PAGE_CSS)

    with ui.div(class_="ov-doc"):

        # ---------------- Problem ----------------
        ui.h2("Problem:")

        ui.p("Inflation has been affecting everyone in one way or another. Something that was "
             "easily accessible now requires savings. Governments around the world are taking "
             "actions to fight back, but that brings about a question; are all of the "
             "techniques used to fight back actually helping the situation?")

        ui.p("A common method used to help citizens move forward is wage increases. But is "
             "this method helping? Is the budget that wages are coming from increasing at the "
             "same rate? If not, won’t this hurt the economy even more in the long-run? "
             "In other words, the purpose of this project is analyzing the rate at which wages "
             "increased and comparing that to the budget data. This leads to the big picture "
             "question:")

        ui.p("\tIs the approach of increasing wages to fight back against inflation helping?",
             class_="ov-question")

        ui.h2("Follow Up Questions:")
        with ui.div(class_="ov-followups"):
            ui.p("In the long-run what will be the effects of this method?")
            ui.p("Is the budget increasing at the same rate?")
            ui.p("Which departments are experiencing the biggest changes?")

        # ---------------- Data ----------------
        ui.h2("Data:")

        ui.p("This project is focused solely on the area of Seattle with data on Seattle "
             "wages and budget. All datasets were found on websites available for public usage.")

        ui.h3(ui.p("Dataset #1:"))
        ui.p("The first dataset is Seattle’s Operating Budget. Contains entries from 2018 "
             "to 2028, with a total 51,799 rows and 9 columns. Each column is a feature of the "
             "entry, which includes; fiscal year, department, program, fund, and expense "
             "description.")
        dataset_link("https://data.seattle.gov/City-Administration/City-of-Seattle-Operating-Budget/8u2j-imqx/about_data")

        ui.h3(ui.p("Dataset #2:"))
        ui.p("This is Seattle's Wage data. Contains 14,820 entries and 5 columns as a single "
             "snapshot, meaning there is no date provided. Each entry is an employee, their "
             "department of employment, and wage. (Employee names will not be shared).")
        dataset_link("https://data.seattle.gov/City-Administration/City-of-Seattle-Wage-Data/2khk-5ukd/about_data")

        ui.h3(ui.p("Dataset #3:"))
        ui.p("This dataset comes from the Seattle Office of Economic and Revenue Forecasts "
             "(U.S. BLS CPI data). It contains four sheets (annual, monthly, quarterly "
             "forecast, and yearly forecast). It contained the percentage of change for the "
             "Consumer Price Index for all Urban Consumers (CPU-U) and for all Urban Wage "
             "earners (CPI-W) over the years and months. The data was dated from January 1980 "
             "to June 2026. Additionally, it contained forecasted CPI’s up until 2031.")
        dataset_link("https://www.seattle.gov/documents/Departments/OERF/Inflation%20-%20historic%20data%20and%20forecasts/CPI_historical_data_up_to_202606.xlsx")