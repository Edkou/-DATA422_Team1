# Caelin Conner
# app.py
# 12/7/2026
# This version of app.py that loads each tab in a seperate file labeled pg1 through pgX where X is the number of pages you have 

#basic shiny
from functools import partial

#import navbar
from shiny.express import input, render, ui
from shiny.ui import navbar_options, page_navbar

#load each page
import pg1, pg2, pg3, pg4 #insert new pages here and below in pages

pages = [pg1, pg2, pg3, pg4]

# INSERT MORE PAGES HERE
# Remember to also add the page to the page creation process below

#install options
ui.page_opts(
    title='Team1: Seattle Inflation Data',
    page_fn = partial(
        page_navbar,
        id='tab_menu',
        navbar_options=navbar_options(position='sticky-top')
        )
    )

#create each page
for page in pages:
    with ui.nav_panel(page.TAB_NAME):
        page.load_page()