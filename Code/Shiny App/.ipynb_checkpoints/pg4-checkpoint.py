# Caelin Conner
# A simple demo for how to add plots to page 1 in the shiny app
# If you wish to add another page, you will need to modify app.py to include it as a tab

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

#shiny required
from shiny.express import expressify, input, render, ui

#general consts for each page.  Used by app.py when loading
TAB_NAME = 'EXAMPLE PAGE 4'

# Called when the page is loaded
@expressify
def load_page():
    #import inflation data
    inflation_annual = pd.read_csv('../../Data/Hist_Inflation_Monthly.csv')
        
    @render.plot(height=300)
    def plot4():
        return (
            sns.lineplot(x='month', y='Seattle CPI-U index', data=inflation_annual)
        )