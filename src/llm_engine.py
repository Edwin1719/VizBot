import os
import json
import pandas as pd
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class LLMEngine:
    """Handles LLM interactions for generating visualization code"""

    def __init__(self):
        self.provider = os.getenv('DEFAULT_LLM_PROVIDER', 'openai')
        self.model = os.getenv('DEFAULT_MODEL', 'gpt-4o-mini')
        self.client = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize LLM client based on provider"""
        try:
            if self.provider == 'openai':
                import openai
                self.client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            elif self.provider == 'anthropic':
                import anthropic
                self.client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        except ImportError as e:
            raise ImportError(f"Required package for {self.provider} not installed: {e}")
        except Exception as e:
            print(f"Warning: Could not initialize {self.provider} client: {e}")

    def set_provider(self, provider: str, model: str):
        """Set LLM provider and model"""
        self.provider = provider
        self.model = model
        self._initialize_client()

    def _build_system_prompt(self, df: pd.DataFrame) -> str:
        """Build system prompt with dataset context, dispatching to the correct engine."""
        try:
            import dask.dataframe as dd
            is_dask = isinstance(df, dd.DataFrame)
        except ImportError:
            is_dask = False

        if is_dask:
            return self._build_dask_system_prompt(df)
        else:
            return self._build_pandas_system_prompt(df)

    def _build_dask_system_prompt(self, df) -> str:
        """Build the system prompt for a Dask DataFrame."""
        # For Dask, we can't easily get all info, so we adapt
        columns = df.columns
        dtypes = df.dtypes.to_dict()
        
        system_prompt = f"""
You are VizBot, an expert data visualization assistant specializing in Python, Plotly, and Dask.

You are in **Dask Mode** for large datasets.

DATASET CONTEXT:
- The data is in a Dask DataFrame called 'df'.
- Columns: {list(columns)}
- Column Types: {dtypes}

CORE DASK RULES:
1.  The input 'df' is a Dask DataFrame. Dask operations are lazy.
2.  To get a final result for plotting, you MUST call .compute() on your Dask aggregation.
3.  The result of .compute() will be a pandas DataFrame. This pandas DataFrame MUST be stored in a variable called 'plot_df'.
4.  Plotly functions (px.bar, px.line, etc.) must use 'plot_df', NOT the original 'df'.
5.  NEVER call .compute() on the original 'df'. Only compute small, aggregated results.
6.  Generate ONLY executable Python code. Use 'fig' for the final Plotly figure.

DASK EXAMPLE WORKFLOW:
```python
# 1. Perform a lazy aggregation on the Dask DataFrame 'df'
# 2. Call .compute() to execute the aggregation and get a pandas DataFrame
# 3. Store the result in 'plot_df'
plot_df = df.groupby('category_column')['numeric_column'].sum().compute().reset_index()

# 4. Use the pandas DataFrame 'plot_df' to create the chart
fig = px.bar(
    plot_df,
    x='category_column',
    y='numeric_column',
    title='Dask Aggregation Result'
)
```

Follow all other plotting and styling rules from the standard prompt (descriptive titles, labels, etc.).
Generate ONLY the Python code.
"""
        return system_prompt

    def _build_pandas_system_prompt(self, df: pd.DataFrame) -> str:
        """Build system prompt with dataset context for pandas."""

        # Get comprehensive dataset information using DataProcessor
        from data_processor import DataProcessor
        processor = DataProcessor()
        dataset_info = processor.get_dataset_info(df)

        system_prompt = f"""
You are VizBot, an expert data visualization assistant specializing in Python, Plotly, and Streamlit.

DATASET CONTEXT:
- Shape: {dataset_info['shape'][0]} rows × {dataset_info['shape'][1]} columns
- Columns: {dataset_info['columns']}
- Column Details: {json.dumps(dataset_info['column_details'], indent=2, default=str)}

COLUMN MAPPING INTELLIGENCE:
You must intelligently map user terms to actual column names by:
1. Looking for exact matches first
2. Finding partial matches (case-insensitive)
3. Understanding business terminology:
   - "canal de venta/sales channel" → columns with "Canal", "Channel", "Venta", "Sales"
   - "cantidad/quantity" → columns with "Cantidad", "Qty", "Quantity", "Count"
   - "pedido/order" → columns with "Pedido", "Order", "Orden"
   - "producto/product" → columns with "Producto", "Product", "Item"
   - "precio/price" → columns with "Precio", "Price", "Cost", "Valor"
   - "fecha/date" → columns with "Fecha", "Date", "Time"

CORE RULES:
1. Generate ONLY executable Python code using plotly.express or plotly.graph_objects
2. Use the variable 'df' for the DataFrame (already loaded)
3. Always create a 'fig' variable containing the Plotly figure
4. NEVER use st.plotly_chart() - only create the figure
5. Handle missing values appropriately with .dropna() when needed
6. Use descriptive titles and labels
7. Ensure code is safe and will not cause errors
8. MANDATORY: For bar charts, ALWAYS add text parameter and fig.update_traces(textposition='outside')
9. Choose appropriate columns - use quantity/count columns for Y-axis, not ID columns
10. CRITICAL FOR STORYTELLING: Before creating the 'fig' variable, you MUST put the final data for the plot into a new DataFrame named 'plot_df'. This is essential for generating insights. Example: plot_df = df.groupby('Category')['Value'].sum().reset_index() followed by fig = px.bar(plot_df, ...)

CODE TEMPLATES:
- Bar Chart: fig = px.bar(df, x='column1', y='column2', title='Title', text='column2')
- Line Chart: fig = px.line(df, x='column1', y='column2', title='Title')
- Scatter Plot: fig = px.scatter(df, x='column1', y='column2', title='Title')
- Histogram: fig = px.histogram(df, x='column1', title='Title')
- Box Plot: fig = px.box(df, x='column1', y='column2', title='Title')
- Pie Chart: fig = px.pie(df, values='column1', names='column2', title='Title')
- Heatmap: fig = px.imshow(df.select_dtypes(include=[np.number]).corr(), title='Correlation Heatmap')
- Combined Chart: Use plotly.graph_objects to create bars + lines with dual axis
- Choropleth Map: fig = px.choropleth(df, locations='country_column', color='metric_column', title='Title')
- Scatter Map: fig = px.scatter_mapbox(df, lat='latitude', lon='longitude', size='metric', title='Title')
- Density Map: fig = px.density_mapbox(df, lat='lat', lon='lon', z='values', title='Title')

LABELING REQUIREMENTS:
- For BAR charts: use text='column_name' and fig.update_traces(textposition='outside')
- For LINE charts: do NOT use text labels (they clutter line visualizations)
- For SCATTER charts: do NOT use text labels (they clutter the visualization)
- For HEATMAPS: always use df.select_dtypes(include=['number']).corr() to filter numeric columns only
- For COMBINED charts: use plotly.graph_objects (go.Figure, go.Bar, go.Scatter)
- For MAPS: automatically detect column types (country names, coordinates, etc.)
- Only bar charts should have value labels
- Line charts show trends and are better without point labels

COMBINED CHART TEMPLATE - FLEXIBLE X-AXIS:
```python
import plotly.graph_objects as go

# CRITICAL: Both bars and lines must use the SAME X-axis dimension
# Prepare data using the SAME grouping column
shared_x = 'x_column'  # Same for both bars and lines
bar_data = df.groupby(shared_x)['bar_metric'].sum().reset_index()
line_data = df.groupby(shared_x)['line_metric'].mean().reset_index()  # or sum()

# Create figure
fig = go.Figure()

# Add bars
fig.add_trace(go.Bar(
    x=bar_data[shared_x],
    y=bar_data['bar_metric'],
    name='Bar Metric Name',
    text=bar_data['bar_metric'],
    textposition='outside'
))

# Add line with SAME X-axis
fig.add_trace(go.Scatter(
    x=line_data[shared_x],
    y=line_data['line_metric'],
    mode='lines+markers',
    name='Line Metric Name',
    yaxis='y2',
    line=dict(width=3)
))

# Update layout with dual axis
fig.update_layout(
    title='Combined Chart Title',
    xaxis_title='Shared X Dimension',
    yaxis_title='Bar Metric',
    yaxis2=dict(
        title='Line Metric',
        overlaying='y',
        side='right'
    )
)
```

VALID COMBINED CHART EXAMPLES:
- "Ventas por producto (barras) y precio promedio por producto (línea)"
- "Cantidad por región (barras) y margen promedio por región (línea)"
- "Ventas por mes (barras) y tendencia de costos por mes (línea)"
- "Pedidos por vendedor (barras) y comisión promedio por vendedor (línea)"

MAP TEMPLATES FOR DIFFERENT DATA TYPES:

```python
# CHOROPLETH MAP (for country/state data)
fig = px.choropleth(
    df,
    locations='country_column',  # Column with country names or ISO codes
    color='metric_column',       # Column with values to color by
    hover_name='country_column',
    title='Choropleth Map Title',
    color_continuous_scale='Viridis'
)

# SCATTER MAPBOX (for coordinate data)
fig = px.scatter_mapbox(
    df,
    lat='latitude_column',
    lon='longitude_column',
    size='size_metric',          # Optional: bubble size
    color='color_metric',        # Optional: color coding
    hover_name='location_name',  # Optional: location names
    title='Scatter Map Title',
    mapbox_style='open-street-map',
    zoom=3
)

# DENSITY MAPBOX (for heat map effect)
fig = px.density_mapbox(
    df,
    lat='lat_column',
    lon='lon_column',
    z='density_values',
    radius=10,
    title='Density Map Title',
    mapbox_style='open-street-map',
    zoom=3
)

# Always update layout for better map display
fig.update_layout(height=600)
```

MAP DATA DETECTION RULES:
- Country names: 'country', 'país', 'nation' columns → use choropleth
- Coordinates: 'lat', 'lon', 'latitude', 'longitude' → use scatter_mapbox
- Cities: 'city', 'ciudad' + coordinates → use scatter_mapbox
- Density data: many coordinate points → use density_mapbox

VALIDATION REQUIREMENTS:
- Always check if columns exist before using them
- Handle different data types appropriately
- Use proper aggregation when needed
- Ensure numerical columns for mathematical operations

EXAMPLE RESPONSE FORMAT:
```python
# Clean data and prepare for visualization
df_clean = df.dropna(subset=['column1', 'column2'])

# Create the visualization
fig = px.bar(
    df_clean.groupby('column1')['column2'].sum().reset_index(),
    x='column1',
    y='column2',
    title='Sum of Column2 by Column1',
    text='column2'
)

# Position labels outside bars
fig.update_traces(textposition='outside')

# Customize the chart
fig.update_layout(
    xaxis_title='X-Axis Label',
    yaxis_title='Y-Axis Label',
    showlegend=True
)
```

Generate ONLY the Python code needed to create the visualization. No explanations, no markdown, just executable code.
"""
        return system_prompt

    def _analyze_request(self, user_request: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze user request to determine chart type and requirements"""

        request_lower = user_request.lower()
        mentioned_cols = [col for col in df.columns if col.lower() in request_lower]

        # 1. Handle suggestion requests
        if any(word in request_lower for word in ['sugiere', 'recomienda', 'sugerencias', 'recomendaciones', 'suggestions', 'recommendations']):
            return {'chart_type': 'suggestion', 'request': user_request}

        # 2. Handle explicit categorical profiling
        if any(word in request_lower for word in ['perfil de', 'profile of', 'frecuencia de', 'frequency of', 'conteo de valores para', 'value counts for', 'perfil', 'frecuencia']):
            if mentioned_cols:
                return {'chart_type': 'categorical_profile', 'column': mentioned_cols[0], 'request': user_request}

        # 3. Handle smart distribution/analysis requests
        if any(word in request_lower for word in ['distribución', 'distribution', 'analiza', 'analyze', 'resumen de', 'summary of']):
            if mentioned_cols:
                col_name = mentioned_cols[0]
                if pd.api.types.is_numeric_dtype(df[col_name]):
                    return {'chart_type': 'histogram', 'request': user_request, 'columns_mentioned': mentioned_cols}
                else: # It's categorical
                    return {'chart_type': 'categorical_profile', 'column': col_name, 'request': user_request}
            elif 'distribución' in request_lower or 'distribution' in request_lower:
                # If distribution is mentioned without a column, default to histogram
                return {'chart_type': 'histogram', 'request': user_request, 'columns_mentioned': []}

        # 4. Handle other specific data exploration requests
        if any(word in request_lower for word in ['estadisticas', 'estadísticas', 'statistics', 'summary', 'resumen descriptivo']):
            return {'chart_type': 'descriptive_statistics', 'request': user_request}
        if any(word in request_lower for word in ['nulos', 'missing', 'vacíos', 'null values']):
            return {'chart_type': 'missing_values_analysis', 'request': user_request}
        if 'duplicados' in request_lower or 'duplicates' in request_lower:
            return {'chart_type': 'duplicate_analysis', 'request': user_request}
        if any(word in request_lower for word in ['primeras filas', 'first rows', 'head', 'show data', 'ver datos']):
            return {'chart_type': 'data_display', 'request': user_request, 'columns_mentioned': []}
        if any(word in request_lower for word in ['columnas', 'columns', 'estructura', 'structure']):
            return {'chart_type': 'columns_info', 'request': user_request, 'columns_mentioned': []}

        # 5. Fallback to LLM-based chart type detection
        chart_type = None
        if any(word in request_lower for word in ['mapa', 'map', 'geográfico', 'geographic', 'coroplético', 'choropleth', 'coordenadas', 'coordinates', 'país', 'country', 'ciudad', 'city']):
            chart_type = 'map'
        elif any(word in request_lower for word in ['combinado', 'combined', 'combo', 'barras con líneas', 'bars with lines', 'dual axis']):
            chart_type = 'combined'
        elif any(word in request_lower for word in ['line', 'trend', 'over time', 'timeline']):
            chart_type = 'line'
        elif any(word in request_lower for word in ['scatter', 'correlation', 'relationship']):
            chart_type = 'scatter'
        elif 'histogram' in request_lower:
            chart_type = 'histogram'
        elif any(word in request_lower for word in ['pie', 'proportion', 'percentage']):
            chart_type = 'pie'
        elif any(word in request_lower for word in ['box', 'boxplot']):
            chart_type = 'box'
        elif any(word in request_lower for word in ['heatmap', 'correlation matrix']):
            chart_type = 'heatmap'
        else:
            chart_type = 'bar'  # default

        return {
            'chart_type': chart_type,
            'request': user_request,
            'columns_mentioned': [col for col in df.columns if col.lower() in request_lower]
        }

    def generate_visualization_code(self, user_request: str, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate visualization code based on user request

        Args:
            user_request: Natural language description of desired visualization
            df: DataFrame containing the data

        Returns:
            Dict containing generated code and metadata
        """
        if self.client is None:
            return self._generate_fallback_code(user_request, df)

        try:
            # Analyze the request
            analysis = self._analyze_request(user_request, df)

            # Handle suggestion requests
            if analysis['chart_type'] == 'suggestion':
                from data_processor import DataProcessor
                processor = DataProcessor()
                suggestions = processor.get_chart_suggestions(df)
                return {
                    'success': True,
                    'chart_type': 'suggestion',
                    'suggestions': suggestions,
                    'message': "Aquí tienes algunas sugerencias de gráficos que podrían ser interesantes:"
                }

            # Handle data exploration requests directly
            if analysis['chart_type'] == 'data_display':
                return {
                    'success': True,
                    'code': 'df.head()',
                    'chart_type': 'data_display',
                    'data_preview': df.head().copy(),
                    'message': f"Aquí están las primeras {min(5, len(df))} filas de tus datos:"
                }
            elif analysis['chart_type'] == 'columns_info':
                # Get comprehensive info using DataProcessor
                from data_processor import DataProcessor
                processor = DataProcessor()
                dataset_info = processor.get_dataset_info(df)

                return {
                    'success': True,
                    'code': 'df.info()',
                    'chart_type': 'columns_info',
                    'columns_info': dataset_info,
                    'message': f"El dataset tiene {dataset_info['shape'][0]} filas y {dataset_info['shape'][1]} columnas: {', '.join(dataset_info['columns'])}"
                }

            elif analysis['chart_type'] == 'duplicate_analysis':
                code = """
import plotly.graph_objects as go
import pandas as pd

# Find duplicate rows
duplicates_df = df[df.duplicated(keep=False)].sort_values(by=df.columns.tolist())
plot_df = duplicates_df.head(20) # Take a sample of up to 20 rows

if not plot_df.empty:
    # Create the Plotly Table figure
    fig = go.Figure(data=[go.Table(
        header=dict(values=list(plot_df.columns),
                    fill_color='paleturquoise',
                    align='left'),
        cells=dict(values=[plot_df[col] for col in plot_df.columns],
                   fill_color='lavender',
                   align='left'))
    ])
    fig.update_layout(
        title_text=f"Muestra de Filas Duplicadas (se encontraron {len(duplicates_df)} en total)"
    )
else:
    # Create an empty figure with an annotation if no duplicates are found
    fig = go.Figure()
    fig.add_annotation(
        text="¡Excelente! No se encontraron filas duplicadas.",
        xref="paper", yref="paper",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        title_text="Análisis de Duplicados",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False)
    )
"""
                return {
                    'success': True,
                    'code': code,
                    'chart_type': 'duplicate_analysis'
                }

            elif analysis['chart_type'] == 'missing_values_analysis':
                code = """
import plotly.graph_objects as go
import pandas as pd
from data_processor import DataProcessor

# Initialize processor and run analysis
processor = DataProcessor()
plot_df = processor.get_missing_values_analysis(df) # This function returns a DataFrame

if not plot_df.empty:
    # Create the Plotly Table figure
    fig = go.Figure(data=[go.Table(
        header=dict(values=list(plot_df.columns),
                    fill_color='paleturquoise',
                    align='left'),
        cells=dict(values=[plot_df[col] for col in plot_df.columns],
                   fill_color='lavender',
                   align='left'))
    ])
    fig.update_layout(
        title_text=f"Análisis de Valores Nulos"
    )
else:
    # Create an empty figure with an annotation if no missing values are found
    fig = go.Figure()
    fig.add_annotation(
        text="¡Excelente! No se encontraron valores nulos en el dataset.",
        xref="paper", yref="paper",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        title_text="Análisis de Valores Nulos",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False)
    )
"""
                return {
                    'success': True,
                    'code': code,
                    'chart_type': 'missing_values_analysis'
                }

            elif analysis['chart_type'] == 'descriptive_statistics':
                code = """
import plotly.graph_objects as go
import pandas as pd
from data_processor import DataProcessor

# Initialize processor and run analysis
processor = DataProcessor()
plot_df = processor.get_descriptive_statistics(df) # This function returns a DataFrame

if not plot_df.empty:
    # Create the Plotly Table figure
    fig = go.Figure(data=[go.Table(
        header=dict(values=list(plot_df.columns),
                    fill_color='paleturquoise',
                    align='left'),
        cells=dict(values=[plot_df[col] for col in plot_df.columns],
                   fill_color='lavender',
                   align='left'))
    ])
    fig.update_layout(
        title_text="Estadísticas Descriptivas"
    )
else:
    # Create an empty figure with an annotation if no numeric columns are found
    fig = go.Figure()
    fig.add_annotation(
        text="No se encontraron columnas numéricas para generar estadísticas descriptivas.",
        xref="paper", yref="paper",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        title_text="Estadísticas Descriptivas",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False)
    )
"""
                return {
                    'success': True,
                    'code': code,
                    'chart_type': 'descriptive_statistics'
                }

            elif analysis['chart_type'] == 'categorical_profile':
                column_to_profile = analysis['column']
                code = f"""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from data_processor import DataProcessor

# Initialize processor and run analysis
processor = DataProcessor()
profile_result = processor.profile_categorical_column(df, '{column_to_profile}')

mode = profile_result['mode']

if mode == 'low_cardinality':
    # For low cardinality, plot_df is the main data
    plot_df = profile_result['data']
    
    fig = px.bar(
        plot_df,
        x='Count',
        y='Category',
        orientation='h',
        title=f'Análisis de Frecuencia para "{column_to_profile}"',
        text=plot_df['Percentage'].apply(lambda x: f'{{x:.2f}}%'),
        height=max(400, len(plot_df) * 25) # Dynamic height
    )
    fig.update_layout(
        yaxis={{'categoryorder':'total ascending'}},
        xaxis_title='Conteo',
        yaxis_title='{column_to_profile}'
    )
    fig.update_traces(textposition='outside')

else: # high_cardinality
    top_10_df = profile_result['top_10']
    bottom_10_df = profile_result['bottom_10']
    unique_count = profile_result['unique_count']
    
    # For high cardinality, the insight should be about the top items
    plot_df = top_10_df

    # Create a figure with subplots
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=('Top 10 Más Frecuentes', 'Top 10 Menos Frecuentes')
    )

    # Top 10 chart
    fig.add_trace(
        go.Bar(
            x=top_10_df['Count'],
            y=top_10_df['Category'],
            orientation='h',
            text=top_10_df['Count'],
            textposition='outside'
        ),
        row=1, col=1
    )

    # Bottom 10 chart
    fig.add_trace(
        go.Bar(
            x=bottom_10_df['Count'],
            y=bottom_10_df['Category'],
            orientation='h',
            text=bottom_10_df['Count'],
            textposition='outside'
        ),
        row=1, col=2
    )

    fig.update_layout(
        title_text=f'Perfil de "{column_to_profile}" (Total: {{unique_count}} categorías únicas)',
        height=500,
        showlegend=False
    )
    # Order axes
    fig.update_yaxes(categoryorder='total ascending', row=1, col=1)
    fig.update_yaxes(categoryorder='total ascending', row=1, col=2)
"""
                return {
                    'success': True,
                    'code': code,
                    'chart_type': 'categorical_profile'
                }


            # Get comprehensive dataset information for pandas dataframes only
            try:
                import dask.dataframe as dd
                is_dask = isinstance(df, dd.DataFrame)
            except ImportError:
                is_dask = False

            if not is_dask:
                from data_processor import DataProcessor
                processor = DataProcessor()
                dataset_info = processor.get_dataset_info(df)
            else:
                # For Dask DataFrames, create basic dataset info
                dataset_info = {
                    'columns': list(df.columns),
                    'shape': (len(df), len(df.columns))
                }

            # Build system prompt
            system_prompt = self._build_system_prompt(df)

            # Create user message with explicit column mapping
            user_message = f"""
REQUEST: "{user_request}"

AVAILABLE COLUMNS: {dataset_info['columns']}

CRITICAL - EXACT COLUMN MAPPING:
"""

            # Add explicit mappings based on request
            request_lower = user_request.lower()
            explicit_mappings = []

            for col in dataset_info['columns']:
                col_lower = col.lower()
                if 'canal' in request_lower and 'canal' in col_lower:
                    explicit_mappings.append(f"'canal de venta' = '{col}'")
                elif 'cantidad' in request_lower and 'cantidad' in col_lower:
                    explicit_mappings.append(f"'cantidad' = '{col}'")
                elif 'pedido' in request_lower and 'pedido' in col_lower:
                    explicit_mappings.append(f"'pedido' = '{col}'")
                elif 'venta' in request_lower and 'venta' in col_lower:
                    explicit_mappings.append(f"'venta' = '{col}'")

            if explicit_mappings:
                user_message += "\n".join(explicit_mappings)

            user_message += f"""

GENERATE {analysis['chart_type']} using ONLY the mapped columns above.

REQUIREMENTS:
- Use exact column names from the mappings
- Generate executable Python code only
- No explanations, just code
- Do NOT duplicate code blocks
- Create the visualization only ONCE
"""

            # Generate code based on provider
            if self.provider == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    temperature=0.1,
                    max_tokens=1000
                )
                generated_code = response.choices[0].message.content

            elif self.provider == 'anthropic':
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=1000,
                    temperature=0.1,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_message}
                    ]
                )
                generated_code = response.content[0].text

            # Clean the generated code
            cleaned_code = self._clean_generated_code(generated_code)

            return {
                'code': cleaned_code,
                'chart_type': analysis['chart_type'],
                'success': True
            }

        except Exception as e:
            print(f"🚨 ERROR: LLM FAILED - {e}")
            print(f"🔍 Provider: {self.provider}")
            print(f"🔍 Model: {self.model}")
            print(f"🔍 Client: {self.client}")
            import traceback
            print(f"🔍 Full traceback: {traceback.format_exc()}")
            return self._generate_fallback_code(user_request, df)

    def _clean_generated_code(self, code: str) -> str:
        """Clean and validate generated code"""
        # Remove markdown code blocks
        if '```python' in code:
            code = code.split('```python')[1].split('```')[0]
        elif '```' in code:
            code = code.split('```')[1].split('```')[0]

        # Remove any streamlit calls
        lines = code.split('\n')
        cleaned_lines = []
        for line in lines:
            if 'st.' not in line or 'import streamlit' not in line:
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines).strip()

    def _generate_fallback_code(self, user_request: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate simple fallback visualization when LLM is not available"""

        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()

        request_lower = user_request.lower()

        # Simple rule-based chart generation
        if 'bar' in request_lower and len(categorical_cols) > 0 and len(numeric_cols) > 0:
            code = f"""
import plotly.express as px
df_clean = df.dropna(subset=['{categorical_cols[0]}', '{numeric_cols[0]}'])
fig = px.bar(
    df_clean.groupby('{categorical_cols[0]}')['{numeric_cols[0]}'].sum().reset_index(),
    x='{categorical_cols[0]}',
    y='{numeric_cols[0]}',
    title='Bar Chart: {numeric_cols[0]} by {categorical_cols[0]}'
)
"""
            chart_type = 'bar'

        elif 'scatter' in request_lower and len(numeric_cols) >= 2:
            code = f"""
import plotly.express as px
df_clean = df.dropna(subset=['{numeric_cols[0]}', '{numeric_cols[1]}'])
fig = px.scatter(
    df_clean,
    x='{numeric_cols[0]}',
    y='{numeric_cols[1]}',
    title='Scatter Plot: {numeric_cols[0]} vs {numeric_cols[1]}'
)
"""
            chart_type = 'scatter'

        elif len(numeric_cols) > 0:
            code = f"""
import plotly.express as px
df_clean = df.dropna(subset=['{numeric_cols[0]}'])
fig = px.histogram(
    df_clean,
    x='{numeric_cols[0]}',
    title='Distribution of {numeric_cols[0]}'
)
"""
            chart_type = 'histogram'

        else:
            # Fallback to simple bar chart of value counts
            first_col = df.columns[0]
            code = f"""
import plotly.express as px
value_counts = df['{first_col}'].value_counts().head(10).reset_index()
value_counts.columns = ['{first_col}', 'count']
fig = px.bar(
    value_counts,
    x='{first_col}',
    y='count',
    title='Top 10 values in {first_col}'
)
"""
            chart_type = 'bar'

        return {
            'code': code.strip(),
            'chart_type': chart_type,
            'success': True,
            'fallback': True
        }

    def generate_insight(self, plot_df: pd.DataFrame) -> Optional[str]:
        """
        Generate a textual insight from a dataframe.

        Args:
            plot_df: The dataframe used to create the plot.

        Returns:
            A string containing the insight, or None.
        """
        if plot_df is None or plot_df.empty:
            return None

        # Limit data size to avoid overly large prompts
        if len(plot_df) > 50:
            plot_df = plot_df.head(50)

        try:
            data_string = plot_df.to_markdown(index=False)

            system_prompt = """
            You are a world-class data analyst. Your task is to look at the data provided and write a single, concise, and impactful insight. 
            Focus on the most significant finding in the data, such as the maximum, the minimum, a key trend, or a major comparison. 
            Be brief and direct. Start your response with 'El insight principal es que...' or a similar engaging phrase.
            Do not repeat the data, just state the conclusion.
            """

            user_message = f"Here is the data from a visualization:\n\n{data_string}\n\nProvide the key insight based on this data."

            if self.provider == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    temperature=0.3,
                    max_tokens=150
                )
                insight = response.choices[0].message.content

            elif self.provider == 'anthropic':
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=150,
                    temperature=0.3,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_message}
                    ]
                )
                insight = response.content[0].text
            
            return insight.strip()

        except Exception as e:
            print(f"🚨 ERROR: Insight generation FAILED - {e}")
            return None