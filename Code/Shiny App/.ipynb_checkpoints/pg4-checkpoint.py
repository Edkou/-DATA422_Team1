# REMEMBER TO ADD THIS PAGE TO app.py!!!!
# Page needs to be imported, and added to pages

#shiny required
from shiny.express import expressify, input, render, ui

#Unique tab name for this tab
TAB_NAME = 'TAB 4 NAME HERE'

# Called when the page is loaded
# Note that this uses shiny express, not shiny core (legacy version of shiny)
@expressify
def load_page():
    pass
