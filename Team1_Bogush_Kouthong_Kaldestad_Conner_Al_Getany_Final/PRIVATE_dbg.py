import shared

DATA_DIR = Path(__file__).resolve().parent.parent / "Data"
budget = pd.read_csv(DATA_DIR / "Budget_CPI_Analysis_Set_Cleaned.csv")

display(shared.ALL_DEPTS.unique())
display(budget.service.unique())