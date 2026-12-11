# Caelin Conner
# A simple demo for how to add plots to page 1 in the shiny app
# If you wish to add another page, you will need to modify app.py to include it as a tab

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

#shiny required
from shiny.express import expressify, input, render, ui

#Unique tab name for this tab
TAB_NAME = 'Annual Inflation'

# Called when the page is loaded
@expressify
def load_page():
    from shiny.express import input
    
    #import inflation data
    inflation_annual = pd.read_csv('../../Data/Hist_Inflation_Annual.csv')

    #REMEMBER: This must be a unique name
    @render.plot(height=300)
    def plot_inflation():
        return (
            sns.lineplot(x='year', y='Seattle CPI-U index', data=inflation_annual)
        )