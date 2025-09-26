import pyodbc

print("--- Drivers ODBC Encontrados ---")
# pyodbc.drivers() returns a list of available driver names
drivers = pyodbc.drivers()

if not drivers:
    print("No se encontró ningún driver ODBC.")
else:
    for driver in drivers:
        print(driver)
print("---------------------------------")
