import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import DataProcessor

def test_sql_connection():
    """Probar conexión SQL Server con los datos específicos del usuario"""

    print("=== PRUEBA DE CONEXIÓN SQL SERVER ===")

    # Parámetros de conexión
    db_type = "SQL Server"
    db_server = "Edwin-Quintero\\SQLEXPRESS"
    db_name = "Stage"
    db_user = None  # Autenticación de Windows
    db_password = None

    # Primero probamos si hay tablas
    db_query_tables = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"

    print(f"Servidor: {db_server}")
    print(f"Base de datos: {db_name}")
    print(f"Tipo de autenticación: Windows")
    print(f"Consulta de prueba: {db_query_tables}")
    print("-" * 50)

    # Crear instancia del procesador de datos
    processor = DataProcessor()

    try:
        # Intentar obtener lista de tablas
        print("Intentando conectar y obtener lista de tablas...")
        result = processor.load_from_db(
            db_type=db_type,
            db_host=None,
            db_port=None,
            db_server=db_server,
            db_name=db_name,
            db_user=db_user,
            db_password=db_password,
            db_query=db_query_tables
        )

        if result is not None and not result.empty:
            print("CONEXION EXITOSA!")
            print(f"Tablas encontradas en la base de datos '{db_name}':")
            for idx, row in result.iterrows():
                print(f"  - {row['TABLE_NAME']}")

            # Si hay tablas, probar con la primera
            if len(result) > 0:
                first_table = result.iloc[0]['TABLE_NAME']
                print(f"\nProbando consulta SELECT con la tabla '{first_table}'...")

                test_query = f"SELECT TOP 5 * FROM [{first_table}]"
                print(f"Consulta: {test_query}")

                test_result = processor.load_from_db(
                    db_type=db_type,
                    db_host=None,
                    db_port=None,
                    db_server=db_server,
                    db_name=db_name,
                    db_user=db_user,
                    db_password=db_password,
                    db_query=test_query
                )

                if test_result is not None:
                    print("CONSULTA SELECT EXITOSA!")
                    print(f"Filas obtenidas: {len(test_result)}")
                    print(f"Columnas: {list(test_result.columns)}")
                    print("\nPrimeras filas:")
                    print(test_result.head())
                else:
                    print("Error en la consulta SELECT")

        else:
            print("No se encontraron tablas o error en la conexion")

    except Exception as e:
        print(f"ERROR DE CONEXION: {e}")
        print(f"Tipo de error: {type(e).__name__}")

if __name__ == "__main__":
    test_sql_connection()