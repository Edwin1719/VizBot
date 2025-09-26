import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import io
from typing import Dict, Any, Optional
import streamlit as st

import dask.dataframe as dd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

class DataProcessor:
    """Handles data loading, processing, and sample data generation"""

    def __init__(self):
        self.supported_formats = ['csv', 'xlsx', 'xls']

    def get_database_tables(self, db_type, db_host, db_port, db_server, db_name, db_user, db_password):
        """Get list of tables from database for table selection."""
        try:
            connection_url = None

            if db_type == "PostgreSQL":
                if not all([db_host, db_port, db_name, db_user, db_password]):
                    return None
                connection_url = URL.create(
                    drivername="postgresql+psycopg2",
                    username=db_user,
                    password=db_password,
                    host=db_host,
                    port=db_port,
                    database=db_name,
                )
                tables_query = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"

            elif db_type == "SQL Server":
                if not all([db_server, db_name]):
                    return None

                query_params = {
                    "driver": "ODBC Driver 17 for SQL Server",
                    "TrustServerCertificate": "yes",
                }

                if db_user:
                    connection_url = URL.create(
                        drivername="mssql+pyodbc",
                        username=db_user,
                        password=db_password,
                        host=db_server,
                        database=db_name,
                        query=query_params,
                    )
                else:
                    query_params["Trusted_Connection"] = "yes"
                    connection_url = URL.create(
                        drivername="mssql+pyodbc",
                        host=db_server,
                        database=db_name,
                        query=query_params,
                    )
                tables_query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"

            else:
                return None

            # Get tables
            engine = create_engine(connection_url)
            with engine.connect() as connection:
                tables_df = pd.read_sql(text(tables_query), connection)

            # Return list of table names
            if db_type == "PostgreSQL":
                return tables_df['table_name'].tolist()
            else:  # SQL Server
                return tables_df['TABLE_NAME'].tolist()

        except Exception as e:
            st.error(f"Error al obtener las tablas: {e}")
            return None

    def load_from_db(self, db_type, db_host, db_port, db_server, db_name, db_user, db_password, db_query):
        """Load data from a selected database using SQLAlchemy's robust URL constructor."""
        try:
            # Validar que la consulta no esté vacía
            if not db_query or db_query.strip() == "":
                st.error("La consulta SQL no puede estar vacía.")
                return None

            connection_url = None

            if db_type == "PostgreSQL":
                if not all([db_host, db_port, db_name, db_user, db_password]):
                    st.error("Por favor, rellena todos los campos para la conexión a PostgreSQL.")
                    return None
                connection_url = URL.create(
                    drivername="postgresql+psycopg2",
                    username=db_user,
                    password=db_password,
                    host=db_host,
                    port=db_port,
                    database=db_name,
                )
            
            elif db_type == "SQL Server":
                if not all([db_server, db_name]):
                    st.error("Por favor, proporciona el nombre del servidor y de la base de datos.")
                    return None
                
                query_params = {
                    "driver": "ODBC Driver 17 for SQL Server",
                    "TrustServerCertificate": "yes",
                }

                if db_user:
                    # SQL Server Authentication
                    connection_url = URL.create(
                        drivername="mssql+pyodbc",
                        username=db_user,
                        password=db_password,
                        host=db_server,
                        database=db_name,
                        query=query_params,
                    )
                else:
                    # Windows Authentication
                    query_params["Trusted_Connection"] = "yes"
                    connection_url = URL.create(
                        drivername="mssql+pyodbc",
                        host=db_server,
                        database=db_name,
                        query=query_params,
                    )
            
            else:
                raise ValueError(f"Tipo de base de datos no soportado: {db_type}")

            # Create a SQLAlchemy engine
            engine = create_engine(connection_url)

            # Execute the query and load data into a pandas DataFrame
            with engine.connect() as connection:
                df = pd.read_sql(text(db_query), connection)
            
            if df.empty:
                st.warning("La consulta no devolvió resultados.")
                return None

            return df

        except Exception as e:
            st.error(f"❌ Error al conectar o consultar la base de datos: {e}")
            return None

    @st.cache_data
    def load_file(_self, uploaded_file, sheet_name=None, use_dask: bool = False):
        """
        Load data from uploaded file, dispatching to pandas or dask.
        """
        if use_dask:
            st.warning("🚀 Modo para datos grandes activado (usando Dask).")
            return _self._load_with_dask(uploaded_file)
        else:
            return _self._load_with_pandas(uploaded_file, sheet_name)

    def _load_with_pandas(self, uploaded_file, sheet_name=None) -> pd.DataFrame:
        """Load data using pandas (for small to medium datasets)."""
        try:
            file_extension = uploaded_file.name.split('.')[-1].lower()
            if file_extension not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_extension}")

            if file_extension == 'csv':
                df = pd.read_csv(uploaded_file)
            elif file_extension in ['xlsx', 'xls']:
                df = pd.read_excel(uploaded_file, sheet_name=sheet_name or 0)

            df = self._clean_data(df)
            return df
        except Exception as e:
            raise Exception(f"Error loading file with pandas: {str(e)}")

    def _load_with_dask(self, uploaded_file):
        """Load data using Dask (for large datasets)."""
        try:
            file_extension = uploaded_file.name.split('.')[-1].lower()
            if file_extension != 'csv':
                raise NotImplementedError("El modo para datos grandes actualmente solo soporta archivos CSV.")

            # Dask reads CSVs in chunks
            ddf = dd.read_csv(uploaded_file)
            
            # Basic cleaning for Dask (example)
            # Note: Dask operations are lazy, they are computed only when needed
            string_cols = ddf.select_dtypes(include=['object']).columns
            for col in string_cols:
                ddf[col] = ddf[col].astype(str).str.strip()

            return ddf
        except Exception as e:
            raise Exception(f"Error loading file with Dask: {str(e)}")

    def get_excel_sheets(self, uploaded_file) -> list:
        """
        Get available sheet names from Excel file

        Args:
            uploaded_file: Streamlit uploaded file object

        Returns:
            List of sheet names
        """
        try:
            file_extension = uploaded_file.name.split('.')[-1].lower()
            if file_extension in ['xlsx', 'xls']:
                excel_file = pd.ExcelFile(uploaded_file)
                return excel_file.sheet_names
            return []
        except Exception as e:
            print(f"Error getting Excel sheets: {e}")
            return []

    def get_dataset_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Get comprehensive dataset information using pandas

        Args:
            df: DataFrame to analyze

        Returns:
            Dict with complete dataset information
        """
        try:
            # Basic info
            info = {
                'shape': df.shape,
                'columns': list(df.columns),
                'dtypes': df.dtypes.to_dict(),
                'null_counts': df.isnull().sum().to_dict(),
                'memory_usage': df.memory_usage(deep=True).sum(),
            }

            # Column details
            column_details = {}
            for col in df.columns:
                col_info = {
                    'dtype': str(df[col].dtype),
                    'null_count': int(df[col].isnull().sum()),
                    'unique_count': int(df[col].nunique()),
                    'is_numeric': pd.api.types.is_numeric_dtype(df[col]),
                    'is_categorical': pd.api.types.is_categorical_dtype(df[col]) or df[col].dtype == 'object',
                    'is_datetime': pd.api.types.is_datetime64_any_dtype(df[col])
                }

                # Sample values
                if col_info['unique_count'] > 0:
                    sample_values = df[col].dropna().unique()[:5].tolist()
                    col_info['sample_values'] = [str(val) for val in sample_values]
                else:
                    col_info['sample_values'] = []

                # Statistics for numeric columns
                if col_info['is_numeric']:
                    stats = df[col].describe()
                    col_info['statistics'] = {
                        'min': float(stats['min']) if not pd.isna(stats['min']) else None,
                        'max': float(stats['max']) if not pd.isna(stats['max']) else None,
                        'mean': float(stats['mean']) if not pd.isna(stats['mean']) else None,
                        'median': float(stats['50%']) if not pd.isna(stats['50%']) else None
                    }

                column_details[col] = col_info

            info['column_details'] = column_details

            # First few rows
            info['head'] = df.head().to_dict('records')

            return info

        except Exception as e:
            print(f"Error getting dataset info: {e}")
            return {
                'shape': df.shape,
                'columns': list(df.columns),
                'error': str(e)
            }

    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Basic data cleaning operations

        Args:
            df: Input DataFrame

        Returns:
            pd.DataFrame: Cleaned DataFrame
        """
        # Remove completely empty rows and columns
        df = df.dropna(how='all').dropna(axis=1, how='all')

        # Strip whitespace from string columns
        string_cols = df.select_dtypes(include=['object']).columns
        for col in string_cols:
            df[col] = df[col].astype(str).str.strip()

        # Try to convert date columns
        df = self._auto_convert_dates(df)

        return df

    def _auto_convert_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Automatically detect and convert date columns

        Args:
            df: Input DataFrame

        Returns:
            pd.DataFrame: DataFrame with converted date columns
        """
        for col in df.columns:
            if df[col].dtype == 'object':
                # Try to convert to datetime
                try:
                    # Sample first few non-null values
                    sample_values = df[col].dropna().head(10)
                    if len(sample_values) > 0:
                        # Try parsing as dates
                        pd.to_datetime(sample_values)
                        # If successful, convert the entire column
                        df[col] = pd.to_datetime(df[col], errors='coerce')
                except:
                    # If conversion fails, keep as string
                    pass

        return df

    def get_column_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Get detailed information about DataFrame columns

        Args:
            df: Input DataFrame

        Returns:
            Dict: Column information
        """
        info = {}

        for col in df.columns:
            col_info = {
                'type': str(df[col].dtype),
                'non_null_count': int(df[col].notna().sum()),
                'null_count': int(df[col].isna().sum()),
                'unique_values': int(df[col].nunique()),
                'sample_values': df[col].dropna().head(3).tolist()
            }

            # Add specific info based on data type
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info['min'] = float(df[col].min()) if not pd.isna(df[col].min()) else None
                col_info['max'] = float(df[col].max()) if not pd.isna(df[col].max()) else None
                col_info['mean'] = float(df[col].mean()) if not pd.isna(df[col].mean()) else None

            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                col_info['min_date'] = str(df[col].min()) if not pd.isna(df[col].min()) else None
                col_info['max_date'] = str(df[col].max()) if not pd.isna(df[col].max()) else None

            info[col] = col_info

        return info

    def get_data_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Get a comprehensive summary of the dataset

        Args:
            df: Input DataFrame

        Returns:
            Dict: Data summary
        """
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()

        return {
            'shape': df.shape,
            'columns': df.columns.tolist(),
            'numeric_columns': numeric_cols,
            'categorical_columns': categorical_cols,
            'datetime_columns': datetime_cols,
            'memory_usage': df.memory_usage(deep=True).sum(),
            'missing_values': df.isnull().sum().to_dict()
        }

    def create_sample_sales_data(self) -> pd.DataFrame:
        """Create sample sales data for testing"""
        np.random.seed(42)

        # Generate date range
        start_date = datetime.now() - timedelta(days=365)
        dates = pd.date_range(start=start_date, periods=100, freq='D')

        # Generate sample data
        products = ['Product A', 'Product B', 'Product C', 'Product D', 'Product E']
        regions = ['North', 'South', 'East', 'West', 'Central']

        data = []
        for i in range(100):
            data.append({
                'Date': dates[i],
                'Product': np.random.choice(products),
                'Region': np.random.choice(regions),
                'Sales': np.random.normal(1000, 300),
                'Quantity': np.random.randint(10, 100),
                'Price': np.random.uniform(50, 200),
                'Profit_Margin': np.random.uniform(0.1, 0.4)
            })

        df = pd.DataFrame(data)
        df['Revenue'] = df['Sales'] * df['Price']
        df['Month'] = df['Date'].dt.strftime('%Y-%m')

        return df

    def create_sample_customer_data(self) -> pd.DataFrame:
        """Create sample customer data for testing"""
        np.random.seed(42)

        # Generate sample customer data
        age_groups = ['18-25', '26-35', '36-45', '46-55', '56+']
        segments = ['Premium', 'Standard', 'Basic']
        cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix']

        data = []
        for i in range(80):
            data.append({
                'Customer_ID': f'CUST_{i+1:04d}',
                'Age_Group': np.random.choice(age_groups),
                'Segment': np.random.choice(segments),
                'City': np.random.choice(cities),
                'Annual_Spend': np.random.normal(5000, 2000),
                'Visits_Per_Year': np.random.randint(1, 20),
                'Satisfaction_Score': np.random.uniform(1, 10),
                'Years_Active': np.random.randint(1, 10)
            })

        return pd.DataFrame(data)

    def create_sample_financial_data(self) -> pd.DataFrame:
        """Create sample financial data for testing"""
        np.random.seed(42)

        # Generate monthly financial data
        months = pd.date_range(start='2023-01-01', periods=12, freq='M')

        data = []
        revenue_base = 100000
        for i, month in enumerate(months):
            # Add some seasonality and trend
            seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * i / 12)
            trend_factor = 1 + 0.05 * i
            revenue = revenue_base * seasonal_factor * trend_factor + np.random.normal(0, 10000)

            data.append({
                'Month': month,
                'Revenue': max(0, revenue),
                'Expenses': max(0, revenue * 0.7 + np.random.normal(0, 5000)),
                'Marketing_Spend': max(0, revenue * 0.1 + np.random.normal(0, 2000)),
                'Customer_Acquisition': np.random.randint(500, 2000),
                'Churn_Rate': np.random.uniform(0.02, 0.08)
            })

        df = pd.DataFrame(data)
        df['Profit'] = df['Revenue'] - df['Expenses']
        df['Profit_Margin'] = df['Profit'] / df['Revenue']
        df['Quarter'] = df['Month'].dt.quarter

        return df

    def get_chart_suggestions(self, df: pd.DataFrame) -> list:
        """
        Analyze the dataframe and suggest relevant charts.

        Args:
            df: Input DataFrame.

        Returns:
            A list of dictionaries, each suggesting a chart.
        """
        suggestions = []
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()

        # Suggestion 1: Time series analysis
        if len(datetime_cols) > 0 and len(numeric_cols) > 0:
            suggestions.append({
                "type": "Line Chart",
                "description": f"Ver la tendencia de '{numeric_cols[0]}' a lo largo del tiempo.",
                "query": f"Crea un gráfico de líneas de {numeric_cols[0]} sobre {datetime_cols[0]}"
            })

        # Suggestion 2: Categorical comparison
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            suggestions.append({
                "type": "Bar Chart",
                "description": f"Comparar la suma de '{numeric_cols[0]}' para cada '{categorical_cols[0]}'.",
                "query": f"Crea un gráfico de barras de la suma de {numeric_cols[0]} por {categorical_cols[0]}"
            })

        # Suggestion 3: Correlation between two numeric variables
        if len(numeric_cols) >= 2:
            suggestions.append({
                "type": "Scatter Plot",
                "description": f"Explorar la relación entre '{numeric_cols[0]}' y '{numeric_cols[1]}'.",
                "query": f"Genera un gráfico de dispersión entre {numeric_cols[0]} y {numeric_cols[1]}"
            })
        
        # Suggestion 4: Distribution of a numeric variable
        if len(numeric_cols) > 0:
            suggestions.append({
                "type": "Histogram",
                "description": f"Entender la distribución de '{numeric_cols[0]}'.",
                "query": f"Muestra un histograma de la distribución de {numeric_cols[0]}"
            })

        # Suggestion 5: Correlation heatmap for all numeric variables
        if len(numeric_cols) > 1:
            suggestions.append({
                "type": "Heatmap",
                "description": "Visualizar la matriz de correlación de todas las variables numéricas.",
                "query": "Crea un mapa de calor de correlación"
            })

        return suggestions

    def get_missing_values_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Analyzes missing values in the DataFrame.

        Args:
            df: Input DataFrame.

        Returns:
            A DataFrame summarizing missing values per column.
        """
        missing_counts = df.isnull().sum()
        missing_percentages = (missing_counts / len(df)) * 100
        missing_df = pd.DataFrame({
            'Columna': df.columns,
            'Valores Nulos': missing_counts,
            'Porcentaje (%)': missing_percentages
        })
        # Filtrar solo columnas con valores nulos y ordenar
        missing_df = missing_df[missing_df['Valores Nulos'] > 0].sort_values(by='Porcentaje (%)', ascending=False).reset_index(drop=True)
        return missing_df

    def get_descriptive_statistics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generates descriptive statistics for numeric columns.

        Args:
            df: Input DataFrame.

        Returns:
            A DataFrame with descriptive statistics.
        """
        numeric_cols = df.select_dtypes(include=np.number).columns
        if len(numeric_cols) == 0:
            return pd.DataFrame() # Return empty df if no numeric columns
        return df[numeric_cols].describe().transpose()

    def profile_categorical_column(self, df: pd.DataFrame, column_name: str) -> Dict[str, Any]:
        """
        Profiles a single categorical column, adapting to its cardinality.

        Args:
            df: The input DataFrame.
            column_name: The name of the column to profile.

        Returns:
            A dictionary with analysis results.
        """
        if column_name not in df.columns:
            raise ValueError(f"La columna '{column_name}' no se encuentra en el DataFrame.")

        if not pd.api.types.is_categorical_dtype(df[column_name]) and df[column_name].dtype != 'object':
            raise TypeError(f"La columna '{column_name}' no es de tipo categórico o de texto.")

        unique_count = df[column_name].nunique()
        value_counts = df[column_name].value_counts()

        if unique_count < 30:
            # Low Cardinality
            profile_df = pd.DataFrame({
                'Category': value_counts.index,
                'Count': value_counts.values,
                'Percentage': (value_counts.values / len(df)) * 100
            })
            return {
                "mode": "low_cardinality",
                "data": profile_df
            }
        else:
            # High Cardinality
            top_10_df = value_counts.nlargest(10).reset_index()
            top_10_df.columns = ['Category', 'Count']

            bottom_10_df = value_counts.nsmallest(10).reset_index()
            bottom_10_df.columns = ['Category', 'Count']
            
            return {
                "mode": "high_cardinality",
                "top_10": top_10_df,
                "bottom_10": bottom_10_df,
                "unique_count": unique_count
            }






