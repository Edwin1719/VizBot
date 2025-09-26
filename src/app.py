"""
VizBot - AI-Powered Data Visualization Assistant
Main Streamlit application for interactive data visualization and analysis
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os

# Add src directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_processor import DataProcessor
from llm_engine import LLMEngine
from visualizer import Visualizer
from theme_manager import ThemeManager

# Set page configuration
st.set_page_config(
    page_title="VizBot - AI Data Visualization",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

def initialize_session_state():
    """Initialize session state variables"""
    if 'uploaded_data' not in st.session_state:
        st.session_state.uploaded_data = None
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'current_chart' not in st.session_state:
        st.session_state.current_chart = None
    if 'data_processor' not in st.session_state:
        st.session_state.data_processor = DataProcessor()
    if 'llm_engine' not in st.session_state:
        st.session_state.llm_engine = LLMEngine()
    if 'visualizer' not in st.session_state:
        st.session_state.visualizer = Visualizer()
    if 'theme_manager' not in st.session_state:
        st.session_state.theme_manager = ThemeManager()
    if 'selected_sheet' not in st.session_state:
        st.session_state.selected_sheet = 0

def main():
    """Main application function"""
    initialize_session_state()

    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .upload-area {
        text-align: center;
        padding: 3rem;
        border: 2px dashed #cccccc;
        border-radius: 10px;
        margin: 2rem 0;
        background-color: #f8f9fa;
    }
    .feature-box {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)

    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🤖 VizBot - AI Data Visualization Assistant</h1>
        <p>Transform your data into insights with natural language</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar for data upload and settings
    with st.sidebar:
        st.header("📁 Data Source")

        # File upload section
        st.subheader("📄 Upload File")
        uploaded_file = st.file_uploader(
            "Choose a CSV or Excel file",
            type=['csv', 'xlsx', 'xls'],
            help="Upload your data file to start creating visualizations"
        )

        # Handle Excel files with multiple sheets
        if uploaded_file is not None and uploaded_file.name.endswith(('.xlsx', '.xls')):
            try:
                # Get sheet names
                excel_file = pd.ExcelFile(uploaded_file)
                sheet_names = excel_file.sheet_names

                if len(sheet_names) > 1:
                    st.session_state.selected_sheet = st.selectbox(
                        "📋 Select Sheet:",
                        range(len(sheet_names)),
                        format_func=lambda x: sheet_names[x],
                        help="Choose which sheet to load from your Excel file"
                    )
                else:
                    st.session_state.selected_sheet = 0
            except Exception as e:
                st.error(f"Error reading Excel file: {e}")
                st.session_state.selected_sheet = 0

        # Database connection section
        st.subheader("🗄️ Database Connection")

        # Database type selection
        db_type = st.selectbox(
            "Database Type:",
            ["SQL Server", "PostgreSQL"],
            help="Select your database type"
        )

        if db_type == "SQL Server":
            # SQL Server specific fields
            db_server = st.text_input("Server:", help="e.g., localhost or server_name\instance_name")
            db_name = st.text_input("Database Name:")

            # Authentication method
            auth_method = st.radio(
                "Authentication:",
                ["Windows Authentication", "SQL Server Authentication"]
            )

            if auth_method == "SQL Server Authentication":
                db_user = st.text_input("Username:")
                db_password = st.text_input("Password:", type="password")
            else:
                db_user = None
                db_password = None

            # Set default values for PostgreSQL fields (not used)
            db_host = db_server
            db_port = 1433
        else:
            # PostgreSQL specific fields
            db_host = st.text_input("Host:", value="localhost")
            db_port = st.number_input("Port:", value=5432, min_value=1, max_value=65535)
            db_name = st.text_input("Database Name:")
            db_user = st.text_input("Username:")
            db_password = st.text_input("Password:", type="password")

            # Set default values for SQL Server fields (not used)
            db_server = db_host

        # Database table detection
        if st.button("🔍 Detect Tables", help="Auto-discover available tables in the database"):
            if db_name:  # Only try if database name is provided
                with st.spinner("Detecting tables..."):
                    try:
                        tables = st.session_state.data_processor.get_database_tables(
                            db_type=db_type,
                            db_host=db_host,
                            db_port=db_port,
                            db_server=db_server,
                            db_name=db_name,
                            db_user=db_user,
                            db_password=db_password
                        )

                        if tables:
                            st.success(f"✅ Found {len(tables)} tables")
                            for table in tables[:10]:  # Show first 10 tables
                                st.write(f"📋 {table}")
                            if len(tables) > 10:
                                st.write(f"... and {len(tables) - 10} more tables")
                        else:
                            st.warning("⚠️ No tables found or insufficient permissions")

                    except Exception as e:
                        st.error(f"❌ Error detecting tables: {e}")
            else:
                st.warning("⚠️ Please enter database name first")

        # Initialize variables
        selected_table = None
        auto_query = ""

        # Table selection and query generation
        if db_name:
            # Manual table name input or selection
            table_names_input = st.text_input(
                "Table Name:",
                help="Enter the table name you want to query"
            )

            selected_table = table_names_input.strip() if table_names_input else None

            # Query type selection
            if selected_table:
                query_type = st.selectbox(
                    "Tipo de consulta:",
                    ["Ver primeras 100 filas", "Ver estructura de la tabla", "Contar filas", "Consulta personalizada"],
                    key="query_type"
                )

                # Auto-generate query based on selection
                if query_type == "Ver primeras 100 filas":
                    if db_type == "SQL Server":
                        auto_query = f"SELECT TOP 100 * FROM [{selected_table}]"
                    else:  # PostgreSQL
                        auto_query = f"SELECT * FROM {selected_table} LIMIT 100"
                elif query_type == "Ver estructura de la tabla":
                    if db_type == "SQL Server":
                        auto_query = f"SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{selected_table}'"
                    else:  # PostgreSQL
                        auto_query = f"SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = '{selected_table}'"
                elif query_type == "Contar filas":
                    auto_query = f"SELECT COUNT(*) as total_rows FROM [{selected_table}]" if db_type == "SQL Server" else f"SELECT COUNT(*) as total_rows FROM {selected_table}"
                else:  # Consulta personalizada
                    auto_query = f"SELECT TOP 10 * FROM [{selected_table}]" if db_type == "SQL Server" else f"SELECT * FROM {selected_table} LIMIT 10"

        # Query text area
        if selected_table and auto_query:
            db_query = st.text_area("Consulta SQL", auto_query, key="db_query", height=100)
        else:
            db_query = st.text_area("Consulta SQL", "-- Primero detecta las tablas y selecciona una", key="db_query", height=100)

        if st.button("📊 Cargar Datos", key="load_from_db"):
            with st.spinner("Conectando a la base de datos y ejecutando consulta..."):
                try:
                    # Clear any previously uploaded file
                    st.session_state.uploaded_data = None
                    # Attempt to load data from the database
                    db_df = st.session_state.data_processor.load_from_db(
                        db_type=db_type,
                        db_host=db_host,
                        db_port=db_port,
                        db_server=db_server,
                        db_name=db_name,
                        db_user=db_user,
                        db_password=db_password,
                        db_query=db_query
                    )

                    if db_df is not None:
                        st.session_state.uploaded_data = db_df
                        st.rerun()

                except Exception as e:
                    st.error(f"❌ Error al cargar los datos: {e}")

        # Settings
        st.header("⚙️ Settings")

        # Theme Selection
        st.subheader("🎨 Tema de Gráficos")
        available_themes = st.session_state.theme_manager.get_available_themes()

        current_theme = st.session_state.theme_manager.get_current_theme()
        selected_theme = st.selectbox(
            "Selecciona el tema visual:",
            options=list(available_themes.keys()),
            format_func=lambda x: available_themes[x],
            index=list(available_themes.keys()).index(current_theme),
            help="Cambia la apariencia y colores de todos los gráficos"
        )

        # Update theme if changed
        if selected_theme != current_theme:
            st.session_state.theme_manager.set_theme(selected_theme)

            # Re-apply theme to existing charts in chat history
            if st.session_state.chat_history:
                for message in st.session_state.chat_history:
                    if "chart" in message and message["chart"]:
                        try:
                            message["chart"] = st.session_state.theme_manager.apply_theme_to_figure(
                                message["chart"], selected_theme
                            )
                        except Exception as e:
                            print(f"Warning: Could not re-apply theme to existing chart: {e}")

            # Re-apply theme to current chart if exists
            if st.session_state.current_chart:
                try:
                    st.session_state.current_chart = st.session_state.theme_manager.apply_theme_to_figure(
                        st.session_state.current_chart, selected_theme
                    )
                except Exception as e:
                    print(f"Warning: Could not re-apply theme to current chart: {e}")

            st.rerun()

        # Show theme preview
        theme_info = st.session_state.theme_manager.get_theme_info(selected_theme)
        with st.expander("👀 Vista previa del tema", expanded=True):
            st.markdown(f"**{theme_info['name']}**")
            st.write(theme_info['description'])

            # Show color palette with better visibility and interactivity
            st.write("**Paleta de colores:**")
            color_cols = st.columns(min(len(theme_info['colors']), 5))
            for i, color in enumerate(theme_info['colors'][:5]):
                with color_cols[i]:
                    st.markdown(
                        f'<div style="width: 100%; height: 30px; background-color: {color}; ' 
                        f'border-radius: 5px; border: 1px solid #ddd; margin: 2px 0;"></div>'
                        f'<small style="font-family: monospace;">{color}</small>',
                        unsafe_allow_html=True
                    )

            # Show example of theme applied with mini chart
            st.write("**Vista previa en gráfico:**")

            # Create a mini demo chart with the theme
            import plotly.express as px
            demo_data = {
                'Categorías': ['A', 'B', 'C', 'D'],
                'Valores': [10, 15, 12, 8]
            }
            demo_df = pd.DataFrame(demo_data)

            demo_fig = px.bar(
                demo_df,
                x='Categorías',
                y='Valores',
                title=f'Vista previa - {theme_info["name"]}',
                height=200
            )

            # Apply the current theme to the demo chart
            demo_fig = st.session_state.theme_manager.apply_theme_to_figure(demo_fig, selected_theme)

            # Make it smaller and cleaner
            demo_fig.update_layout(
                margin=dict(l=20, r=20, t=40, b=20),
                showlegend=False,
                title_font_size=12
            )

            st.plotly_chart(demo_fig, use_container_width=True, key=f"demo_chart_{selected_theme}")

        st.divider()

        # Big Data Mode Toggle
        use_dask = st.checkbox(
            "🚀 Activar modo para datos grandes",
            help="Usa Dask para procesar archivos muy grandes que no caben en memoria. Puede ser más lento para archivos pequeños."
        )

        # LLM Provider selection
        llm_provider = st.selectbox(
            "LLM Provider",
            ["openai", "anthropic"],
            help="Choose your preferred LLM provider"
        )

        # Model selection
        if llm_provider == "openai":
            model_options = ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
        else:
            model_options = ["claude-3-haiku", "claude-3-sonnet", "claude-3-opus"]

        selected_model = st.selectbox("Model", model_options)

        # Update LLM engine settings
        st.session_state.llm_engine.set_provider(llm_provider, selected_model)

        # Process uploaded file (selected_sheet is defined above in file upload section)
        if uploaded_file is not None:
            try:
                # Process uploaded file with selected sheet
                df = st.session_state.data_processor.load_file(
                    uploaded_file,
                    sheet_name=st.session_state.selected_sheet,
                    use_dask=use_dask
                )
                st.session_state.uploaded_data = df

                st.success(f"✅ File loaded successfully!")
                st.info(f"📊 Shape: {df.shape[0]} rows × {df.shape[1]} columns")

                # Show data preview
                with st.expander("📋 Data Preview"):
                    st.dataframe(df.head(), use_container_width=True)

                # Show column info
                with st.expander("📈 Column Information"):
                    col_info = st.session_state.data_processor.get_column_info(df)
                    st.json(col_info)

            except Exception as e:
                st.error(f"❌ Error loading file: {str(e)}")

        # Update LLM engine settings
        st.session_state.llm_engine.set_provider(llm_provider, selected_model)

    # Main content area
    if st.session_state.uploaded_data is not None:
        # Chat interface
        st.header("💬 Chat with your data")

        # Chat input
        user_input = st.chat_input("Ask me to create a visualization... (e.g., 'Create a bar chart of sales by month')")

        if user_input:
            # Add user message to chat history
            st.session_state.chat_history.append({"role": "user", "content": user_input})

            try:
                # Generate visualization code
                with st.spinner("🤖 VizBot is thinking..."):
                    result = st.session_state.llm_engine.generate_visualization_code(
                        user_input,
                        st.session_state.uploaded_data
                    )

                # Handle suggestion requests
                if result.get('chart_type') == 'suggestion':
                    response_content = result.get('message', 'Here are some suggestions:')
                    chat_message = {
                        "role": "assistant",
                        "content": response_content,
                        "suggestions": result['suggestions']
                    }
                    st.session_state.chat_history.append(chat_message)

                # Handle data exploration requests
                elif result.get('chart_type') in ['data_display', 'columns_info']:
                    # Add assistant response to chat history for data exploration
                    response_content = result.get('message', 'Here is your data information:')

                    chat_message = {
                        "role": "assistant",
                        "content": response_content,
                        "code": result['code']
                    }

                    # Add data preview or columns info
                    if 'data_preview' in result:
                        chat_message['data_preview'] = result['data_preview']
                    if 'columns_info' in result:
                        chat_message['columns_info'] = result['columns_info']

                    st.session_state.chat_history.append(chat_message)
                else:
                    # Execute code and create chart for visualizations
                    # Update visualizer with current theme
                    st.session_state.visualizer.theme_manager = st.session_state.theme_manager

                    viz_result = st.session_state.visualizer.create_chart(
                        result['code'],
                        st.session_state.uploaded_data
                    )

                    chart = viz_result.get("figure")
                    plot_df = viz_result.get("data")

                    if chart:
                        st.session_state.current_chart = chart
                        insight = None

                        # Generate insight if data is available
                        if plot_df is not None and isinstance(plot_df, pd.DataFrame) and not plot_df.empty:
                            with st.spinner("🤖 Generating insights..."):
                                insight = st.session_state.llm_engine.generate_insight(plot_df)

                        # Prepare content for chat message
                        response_content = insight if insight else f"I've created a {result['chart_type']} for you!"

                        # Add assistant response to chat history
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": response_content,
                            "chart": chart,
                            "code": result['code']
                        })

            except Exception as e:
                st.error(f"❌ Error generating visualization: {str(e)}")
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"Sorry, I encountered an error: {str(e)}"
                })

        # Display chat history
        chat_container = st.container()
        with chat_container:
            for i, message in enumerate(st.session_state.chat_history):
                if message["role"] == "user":
                    with st.chat_message("user"):
                        st.write(message["content"])
                else:
                    with st.chat_message("assistant"):
                        st.write(message["content"])

                        # Display chart if available
                        if "chart" in message:
                            st.plotly_chart(message["chart"], use_container_width=True, key=f"chart_{i}_{id(message)}")

                        # Display suggestions if available
                        if "suggestions" in message:
                            for suggestion in message["suggestions"]:
                                with st.container():
                                    st.markdown(f"**💡 Type:** {suggestion['type']}")
                                    st.markdown(f"**Description:** {suggestion['description']}")
                                    st.code(suggestion['query'], language="bash")
                                    st.divider()

                        # Display data preview if available
                        if "data_preview" in message:
                            # Simply show the first 5 rows with ALL columns
                            st.dataframe(st.session_state.uploaded_data.head(), use_container_width=True)

                        # Display columns info if available
                        if "columns_info" in message:
                            col_info = message["columns_info"]
                            st.write(f"📊 **Dataset shape:** {col_info['shape'][0]} rows × {col_info['shape'][1]} columns")
                            st.write("📝 **Detailed columns:**")

                            for col, details in col_info['column_details'].items():
                                st.write(f"**`{col}`** ({details['dtype']})")
                                st.write(f"  - Unique values: {details['unique_count']}")
                                st.write(f"  - Null values: {details['null_count']}")
                                if details['sample_values']:
                                    st.write(f"  - Examples: {', '.join(details['sample_values'][:3])}")
                                if 'statistics' in details and details['statistics']:
                                    stats = details['statistics']
                                    if stats['min'] is not None:
                                        st.write(f"  - Range: {stats['min']:.2f} - {stats['max']:.2f}")
                                st.write("")

                        # Show code if available
                        if "code" in message:
                            with st.expander("📝 Generated Code"):
                                st.code(message["code"], language="python")

        # Current chart display (if no chat yet)
        if not st.session_state.chat_history and st.session_state.current_chart:
            st.header("📊 Current Visualization")
            st.plotly_chart(st.session_state.current_chart, use_container_width=True, key="current_chart")

    else:
        # Welcome message
        st.markdown("""
        <div class="upload-area">
            <h3>🚀 Get Started</h3>
            <p>Upload a CSV or Excel file to begin creating amazing visualizations!</p>
            <p>Once uploaded, you can ask me things like:</p>
            <ul style="text-align: left; display: inline-block;">
                <li>"Create a bar chart showing sales by month"</li>
                <li>"Show me the correlation between price and quantity"</li>
                <li>"Generate a line plot of revenue over time"</li>
                <li>"Create a scatter plot of age vs income"</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        # Sample data option
        st.header("📊 Try with Sample Data")
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📈 Sales Data"):
                # Create sample sales data
                sample_data = st.session_state.data_processor.create_sample_sales_data()
                st.session_state.uploaded_data = sample_data
                st.rerun()

        with col2:
            if st.button("👥 Customer Data"):
                # Create sample customer data
                sample_data = st.session_state.data_processor.create_sample_customer_data()
                st.session_state.uploaded_data = sample_data
                st.rerun()

        with col3:
            if st.button("💰 Financial Data"):
                # Create sample financial data
                sample_data = st.session_state.data_processor.create_sample_financial_data()
                st.session_state.uploaded_data = sample_data
                st.rerun()

if __name__ == "__main__":
    main()
