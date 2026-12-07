import numpy as np
import pandas as pd
import scipy as sp
import matplotlib.pyplot as plt
import seaborn as sns

#basic shiny
from functools import partial
from shiny.express import input, render, ui

#import navbar
from shiny.ui import navbar_options, page_navbar


#install options
ui.page_opts(
    title='Team1 Shiny App',
    page_fn = partial(
        page_navbar,
        id='tab_menu',
        navbar_options=navbar_options(position='sticky-top')
        )
    )

with ui.nav_panel('1'):
    #import inflation data
    inflation_annual = pd.read_csv('../../Data/Hist_Inflation_Annual.csv')
    
    @render.plot(height=300)
    def plot1():
        return (
            sns.lineplot(x='year', y='Seattle CPI-U index', data=inflation_annual)
        )

with ui.nav_panel('2'):
    inflation_monthly = pd.read_csv('../../Data/Hist_Infaltion_Monthly.csv')
    
    @render.plot(height=300)
    def plot2():
        return (
            sns.lineplot(x='month', y='Seattle CPI-U index', data=inflation_monthly)
        )