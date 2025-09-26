import pandas as pd

# Check Excel file structure
excel_file = pd.ExcelFile('data/ExpertoBI_Ventas.xlsx')
print(f'Available sheets: {excel_file.sheet_names}')

for sheet in excel_file.sheet_names:
    df = pd.read_excel('data/ExpertoBI_Ventas.xlsx', sheet_name=sheet)
    print(f'\nSheet "{sheet}":')
    print(f'  Shape: {df.shape[0]} rows × {df.shape[1]} columns')
    print(f'  Columns: {list(df.columns)}')