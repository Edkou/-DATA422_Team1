# REMEMBER TO ADD THIS PAGE TO app.py!!!!
# Page needs to be imported, and added to pages

#shiny required
from shiny.express import expressify, input, render, ui

#Unique tab name for this tab
TAB_NAME = 'TAB NAME HERE'

# Called when the page is loaded
@expressify
def load_page():
    #page content goes here
    #This page utilizes shiny express to create it's apps
