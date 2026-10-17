# Data Readme: Seattle Budget, Wages, and Inflation

**Course:** DATA 422 | **Team:** Team 1 | **Authors:** Bogush, Conner, Kaldestad, Kouthong, Al Getany

## Summary

Our project looks at how increases in Seattle's minimum wage relate to the city budget and to inflation in Seattle. We combine three datasets and use Python for all analysis.

## Data and sources

| Dataset | Source | Size | Grain |
|---|---|---|---|
| City of Seattle Operating Budget (`City_of_Seattle_Operating_Budget_20261013.csv`) | data.seattle.gov, ID `8u2j-imqx` | 51,799 rows, 9 columns | One row per fiscal year, department, program, fund, and expense description |
| City of Seattle Wage Data (`City_of_Seattle_Wage_Data_20261014.csv`) | data.seattle.gov, ID `2khk-5ukd` | 14,820 rows, 5 columns | One row per employee |
| Seattle OERF CPI Historical Data (`CPI_historical_data_up_to_202606.xlsx`) | Seattle Office of Economic and Revenue Forecasts (U.S. BLS CPI data) | 4 sheets (monthly, annual, quarterly forecast, yearly forecast), split into CSV files | One row per month, quarter, or year |

**Key columns:** Budget: `Fiscal Year`, `Department`, `Program`, `Fund`, `Description`, `Approved Amount`. Wages: `Department`, `Job Title`, `Hourly Rate`. CPI: index and year-over-year change for CPI-U and CPI-W, for the U.S. and the Seattle area (base 1982-84 = 100).

## Special properties

- **Budget:** covers fiscal years 2018 to 2028, and 2027 and 2028 are planned amounts. `Approved Amount` has 31 blanks plus zero and negative values. `Expense Type` has a single value, so it carries no information.
- **Wages:** a single snapshot with no date column, and it may exclude some employees. It has no minimum wage history, which limits what we can say about wage increases over time. It contains employee names, which we will not show in charts or shared tables.
- **CPI:** Seattle CPI is published every two months, so other months are blank. The CSV files have messy headers and note rows. Forecast values are not observed data.

## Wrangling and join plan

1. **Clean:** strip whitespace (the wage file's `Hourly Rate ` header has a trailing space), fix data types, remove header and note rows from the CPI files, and turn blank cells into missing values.
2. **Budget to CPI:** match `Fiscal Year` to the CPI `Year` and join on year using the annual CPI data. This lets us adjust budget amounts for inflation.
3. **Wages to Budget:** department names differ between the datasets, so we will build a small mapping table and join on the mapped department. This lets us compare pay to spending by department.
4. **Wages to CPI:** wages have no date, so we can only compare them to the CPI for the year the data was pulled.
5. **Checks:** compare row counts and summary statistics before and after each join to confirm nothing was lost or duplicated.

## Storage

All raw files, cleaned data, and scripts are stored in our team's GitHub repository: raw and cleaned data in `Data`, scripts in `Code`, and documents in `Documentation`. Variable definitions are in `Team1_Bogush_Conner_Kaldestad_Kouthong_Data_Dictionary.xlsx`.
