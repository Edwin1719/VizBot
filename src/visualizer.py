import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
import traceback
import re

class Visualizer:
    """Handles chart creation and code execution"""

    def __init__(self, theme_manager=None):
        self.theme_manager = theme_manager
        self.safe_globals = {
            'pd': pd,
            'px': px,
            'go': go,
            'np': np,
            'plotly': {
                'express': px,
                'graph_objects': go
            }
        }

    def create_chart(self, code: str, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Execute generated code to create a chart

        Args:
            code: Python code to execute
            df: DataFrame to use in the code

        Returns:
            A dictionary containing the Plotly figure and the dataframe used for the plot.
        """
        try:
            # Validate code safety
            if not self._is_code_safe(code):
                raise ValueError("Code contains unsafe operations")

            # Fix Period-generating code BEFORE execution
            fixed_code = self._fix_period_code(code)

            # Clean DataFrame for JSON serialization
            cleaned_df = self._clean_dataframe_for_plotly(df)

            # Prepare execution environment
            local_vars = {
                'df': cleaned_df,
                'fig': None,
                'plot_df': None
            }

            # Merge with safe globals
            execution_env = {**self.safe_globals, **local_vars}

            # Execute the fixed code
            exec(fixed_code, execution_env, local_vars)

            # Get the figure and plot data
            fig = local_vars.get('fig')
            plot_df = local_vars.get('plot_df')

            if fig is None:
                raise ValueError("Code did not create a 'fig' variable")

            if not isinstance(fig, (go.Figure, type(px.bar(x=[1], y=[1])))):
                raise ValueError("'fig' is not a valid Plotly figure")

            # Clean the figure to avoid JSON serialization issues
            fig = self._clean_figure_for_serialization(fig)

            # Apply theme styling if theme_manager is available
            if self.theme_manager:
                fig = self.theme_manager.apply_theme_to_figure(fig)
            else:
                # Apply default styling
                self._apply_default_styling(fig)

            # Clean plot_df if it exists
            cleaned_plot_df = plot_df
            if plot_df is not None:
                cleaned_plot_df = self._clean_dataframe_for_plotly(plot_df)

            return {"figure": fig, "data": cleaned_plot_df}

        except Exception as e:
            print(f"Error executing visualization code: {e}")
            print(f"Code that failed:\n{code}")
            print(f"Traceback:\n{traceback.format_exc()}\n")
            error_fig = self._create_error_chart(str(e))
            return {"figure": error_fig, "data": None}

    def _is_code_safe(self, code: str) -> bool:
        """
        Check if code is safe to execute

        Args:
            code: Code to validate

        Returns:
            bool: True if code is safe
        """
        # Dangerous patterns to avoid
        dangerous_patterns = [
            r'import\s+os',
            r'import\s+sys',
            r'import\s+subprocess',
            r'__import__',
            r'eval\s*\(',
            r'exec\s*\(',
            r'open\s*\(',
            r'file\s*\(',
            r'input\s*\(',
            r'raw_input\s*\(',
            r'compile\s*\(',
            r'globals\s*\(',
            r'locals\s*\(',
            r'vars\s*\(',
            r'dir\s*\(',
            r'hasattr\s*\(',
            r'getattr\s*\(',
            r'setattr\s*\(',
            r'delattr\s*\(',
            r'\.system\s*\(',
            r'\.popen\s*\(',
            r'\.remove\s*\(',
            r'\.rmdir\s*\(',
            r'\.unlink\s*\(',
        ]

        code_lower = code.lower()
        for pattern in dangerous_patterns:
            if re.search(pattern, code_lower):
                return False

        # Check for only allowed imports
        import_lines = [line.strip() for line in code.split('\n') if line.strip().startswith('import')]
        allowed_imports = [
            'import plotly.express as px',
            'import plotly.graph_objects as go',
            'import pandas as pd',
            'import numpy as np',
            'from plotly import express as px',
            'from plotly import graph_objects as go'
        ]

        for import_line in import_lines:
            if import_line not in allowed_imports:
                # Check if it's a partial match of allowed imports
                is_allowed = False
                for allowed in allowed_imports:
                    if import_line in allowed or allowed in import_line:
                        is_allowed = True
                        break
                if not is_allowed:
                    return False

        return True

    def _fix_period_code(self, code: str) -> str:
        """
        Fix code that generates Period objects to use string representations instead
        """
        fixed_code = code

        # Replace .dt.to_period() calls with string formatting
        import re

        # Pattern 1: df['col'].dt.to_period('M') -> df['col'].dt.strftime('%Y-%m')
        fixed_code = re.sub(
            r"\.dt\.to_period\(['\"]M['\"]\)",
            ".dt.strftime('%Y-%m')",
            fixed_code
        )

        # Pattern 2: df['col'].dt.to_period('Y') -> df['col'].dt.strftime('%Y')
        fixed_code = re.sub(
            r"\.dt\.to_period\(['\"]Y['\"]\)",
            ".dt.strftime('%Y')",
            fixed_code
        )

        # Pattern 3: df['col'].dt.to_period('D') -> df['col'].dt.strftime('%Y-%m-%d')
        fixed_code = re.sub(
            r"\.dt\.to_period\(['\"]D['\"]\)",
            ".dt.strftime('%Y-%m-%d')",
            fixed_code
        )

        # Pattern 4: df['col'].dt.to_period('Q') -> df['col'].dt.strftime('%Y-Q') + df['col'].dt.quarter.astype(str)
        fixed_code = re.sub(
            r"\.dt\.to_period\(['\"]Q['\"]\)",
            ".dt.strftime('%Y') + '-Q' + df['Fecha de pedido'].dt.quarter.astype(str)",
            fixed_code
        )

        # Log the transformation for debugging
        if code != fixed_code:
            print(f"Code transformation applied:")
            print(f"Original: {code}")
            print(f"Fixed: {fixed_code}")

        return fixed_code

    def _clean_dataframe_for_plotly(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean DataFrame to avoid JSON serialization issues with Plotly
        """
        try:
            df_clean = df.copy()

            # Aggressive cleaning for all columns
            for col in df_clean.columns:
                # Check each value in the column for Period objects
                if any(str(type(val)) for val in df_clean[col].dropna().head(5) if 'Period' in str(type(val))):
                    df_clean[col] = df_clean[col].astype(str)

                # Handle Period dtypes
                elif hasattr(df_clean[col].dtype, 'name') and 'period' in df_clean[col].dtype.name.lower():
                    df_clean[col] = df_clean[col].astype(str)

                # Handle other problematic datetime types
                elif pd.api.types.is_period_dtype(df_clean[col]):
                    df_clean[col] = df_clean[col].astype(str)

                # Convert datetime to string for monthly data (safer for Plotly)
                elif pd.api.types.is_datetime64_any_dtype(df_clean[col]):
                    # For monthly groupings, convert to string to avoid Period issues
                    if any('month' in str(val).lower() for val in df_clean[col].dropna().astype(str).head(3)):
                        df_clean[col] = df_clean[col].dt.strftime('%Y-%m')
                    else:
                        # Keep as datetime but ensure it's timezone-naive
                        if hasattr(df_clean[col].dt, 'tz') and df_clean[col].dt.tz is not None:
                            df_clean[col] = df_clean[col].dt.tz_localize(None)

                # Handle categorical data
                elif pd.api.types.is_categorical_dtype(df_clean[col]):
                    df_clean[col] = df_clean[col].astype(str)

                # Aggressive check: scan for any Period objects in the column
                else:
                    sample_values = df_clean[col].dropna().head(5)
                    for val in sample_values:
                        if hasattr(val, 'freqstr') or 'Period' in str(type(val)):
                            df_clean[col] = df_clean[col].astype(str)
                            break

            return df_clean

        except Exception as e:
            print(f"Warning: Error cleaning DataFrame: {e}")
            return df

    def _clean_figure_for_serialization(self, fig: go.Figure) -> go.Figure:
        """
        Clean Plotly figure to avoid JSON serialization issues
        """
        try:
            # First attempt: Convert to dict and clean
            fig_dict = fig.to_dict()

            # Recursively clean the figure dictionary
            cleaned_dict = self._clean_dict_recursively(fig_dict)

            # Create new figure from cleaned dict
            new_fig = go.Figure(cleaned_dict)

            # Test if it can be serialized
            try:
                import json
                test_dict = new_fig.to_dict()
                json.dumps(test_dict, default=str)  # Test serialization
                return new_fig
            except:
                # If serialization still fails, use nuclear option
                return self._nuclear_clean_figure(fig)

        except Exception as e:
            print(f"Warning: Error cleaning figure: {e}")
            # Last resort: nuclear clean
            return self._nuclear_clean_figure(fig)

    def _nuclear_clean_figure(self, fig: go.Figure) -> go.Figure:
        """
        Nuclear option: recreate figure with smart array handling
        """
        try:
            # Extract data from the figure and rebuild it manually
            fig_dict = fig.to_dict()

            # Smart cleaning: preserve data structure but clean values
            cleaned_data = []

            for trace in fig_dict.get('data', []):
                cleaned_trace = {}
                for key, value in trace.items():
                    if key in ['x', 'y', 'text'] and isinstance(value, (list, tuple)):
                        # Keep as list/array but clean individual values
                        cleaned_trace[key] = [self._clean_single_value(v) for v in value]
                    else:
                        # Clean other properties normally
                        cleaned_trace[key] = self._clean_single_value(value)
                cleaned_data.append(cleaned_trace)

            # Rebuild figure dict
            new_fig_dict = {
                'data': cleaned_data,
                'layout': fig_dict.get('layout', {})
            }

            return go.Figure(new_fig_dict)

        except Exception as e:
            print(f"Nuclear clean failed: {e}")
            # Return a simple error figure
            return self._create_error_chart("Figure serialization error - Period objects detected")

    def _clean_single_value(self, value):
        """Clean a single value while preserving data types"""
        if value is None:
            return None
        elif isinstance(value, (str, int, float, bool)):
            return value
        elif hasattr(value, 'freqstr') or 'Period' in str(type(value)):
            return str(value)
        elif hasattr(value, 'strftime'):
            try:
                return value.strftime('%Y-%m-%d')
            except:
                return str(value)
        else:
            return value

    def _clean_dict_recursively(self, obj):
        """
        Recursively clean dictionaries, lists, and values to make them JSON serializable
        """
        if isinstance(obj, dict):
            return {key: self._clean_dict_recursively(value) for key, value in obj.items()}
        elif isinstance(obj, (list, tuple)):
            # For lists/tuples, clean each item but preserve structure
            return [self._clean_single_value(item) for item in obj]
        elif obj is None:
            return None
        elif isinstance(obj, (str, int, float, bool)):
            return obj
        else:
            return self._clean_single_value(obj)

    def _apply_default_styling(self, fig: go.Figure):
        """
        Apply default styling to the figure

        Args:
            fig: Plotly figure to style
        """
        try:
            # Auto-add text labels to bar charts
            self._add_bar_labels(fig)

            # Update layout with better defaults
            fig.update_layout(
                font=dict(size=12),
                title_font=dict(size=16, color='#2c3e50'),
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=60, r=60, t=80, b=60),
                showlegend=True,
                legend=dict(
                    orientation="v",
                    yanchor="top",
                    y=1,
                    xanchor="left",
                    x=1.02
                )
            )

            # Update axes styling
            fig.update_xaxes(
                showgrid=True,
                gridwidth=1,
                gridcolor='rgba(128,128,128,0.2)',
                showline=True,
                linewidth=1,
                linecolor='rgba(128,128,128,0.5)'
            )

            fig.update_yaxes(
                showgrid=True,
                gridwidth=1,
                gridcolor='rgba(128,128,128,0.2)',
                showline=True,
                linewidth=1,
                linecolor='rgba(128,128,128,0.5)'
            )

        except Exception as e:
            print(f"Warning: Could not apply default styling: {e}")

    def _create_error_chart(self, error_message: str) -> go.Figure:
        """
        Create an error chart when code execution fails

        Args:
            error_message: Error message to display

        Returns:
            Plotly figure showing the error
        """
        fig = go.Figure()

        fig.add_annotation(
            text=f"❌ Error creating visualization:<br><br>{error_message}<br><br>Please try rephrasing your request.",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            xanchor='center',
            yanchor='middle',
            showarrow=False,
            font=dict(size=14, color='red'),
            bgcolor="rgba(255,240,240,0.8)",
            bordercolor="red",
            borderwidth=2
        )

        fig.update_layout(
            title="Visualization Error",
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            plot_bgcolor='white',
            paper_bgcolor='white',
            height=400
        )

        return fig

    def create_sample_charts(self, df: pd.DataFrame) -> Dict[str, go.Figure]:
        """
        Create sample charts for quick exploration

        Args:
            df: DataFrame to create charts from

        Returns:
            Dict of chart names to figures
        """
        charts = {}

        try:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
            datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()

            # 1. Data overview chart
            if len(df.columns) > 0:
                col_types = df.dtypes.value_counts()
                charts['data_overview'] = px.pie(
                    values=col_types.values,
                    names=col_types.index.astype(str),
                    title='Data Types Distribution'
                )

            # 2. Numeric distribution
            if len(numeric_cols) > 0:
                first_numeric = numeric_cols[0]
                charts['numeric_distribution'] = px.histogram(
                    df.dropna(subset=[first_numeric]),
                    x=first_numeric,
                    title=f'Distribution of {first_numeric}'
                )

            # 3. Categorical breakdown
            if len(categorical_cols) > 0:
                first_categorical = categorical_cols[0]
                value_counts = df[first_categorical].value_counts().head(10)
                charts['categorical_breakdown'] = px.bar(
                    x=value_counts.index,
                    y=value_counts.values,
                    title=f'Top 10 Values in {first_categorical}',
                    labels={'x': first_categorical, 'y': 'Count'}
                )

            # 4. Correlation heatmap (if multiple numeric columns)
            if len(numeric_cols) > 1:
                corr_matrix = df[numeric_cols].corr()
                charts['correlation_heatmap'] = px.imshow(
                    corr_matrix,
                    title='Correlation Matrix',
                    color_continuous_scale='RdBu',
                    aspect='auto'
                )

            # 5. Time series (if datetime columns exist)
            if len(datetime_cols) > 0 and len(numeric_cols) > 0:
                dt_col = datetime_cols[0]
                num_col = numeric_cols[0]
                time_df = df.dropna(subset=[dt_col, num_col]).sort_values(dt_col)
                charts['time_series'] = px.line(
                    time_df,
                    x=dt_col,
                    y=num_col,
                    title=f'{num_col} over {dt_col}'
                )

        except Exception as e:
            print(f"Error creating sample charts: {e}")

        # Apply styling to all charts
        for chart in charts.values():
            self._apply_default_styling(chart)

        return charts

    def validate_chart_request(self, request: str, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate if a chart request can be fulfilled with the given data

        Args:
            request: User's chart request
            df: Available data

        Returns:
            Dict with validation results and suggestions
        """
        request_lower = request.lower()
        columns = df.columns.tolist()
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        datetime_cols = df.select_dtypes(include=['datetime64']).columns.tolist()

        validation = {
            'valid': True,
            'warnings': [],
            'suggestions': [],
            'required_columns': [],
            'available_columns': columns
        }

        # Check for common chart types and their requirements
        if any(word in request_lower for word in ['bar', 'column']):
            if len(categorical_cols) == 0 or len(numeric_cols) == 0:
                validation['warnings'].append("Bar charts typically need categorical and numeric columns")
                validation['suggestions'].append(f"Try using: {', '.join(columns[:3])}")

        elif any(word in request_lower for word in ['line', 'time', 'trend']):
            if len(datetime_cols) == 0 and len(numeric_cols) < 2:
                validation['warnings'].append("Line charts work best with time series or numeric data")
                validation['suggestions'].append("Consider using datetime columns if available")

        elif any(word in request_lower for word in ['scatter', 'correlation']):
            if len(numeric_cols) < 2:
                validation['warnings'].append("Scatter plots require at least 2 numeric columns")
                validation['suggestions'].append(f"Available numeric columns: {', '.join(numeric_cols)}")

        elif any(word in request_lower for word in ['pie', 'donut']):
            if len(categorical_cols) == 0:
                validation['warnings'].append("Pie charts need categorical data")
                validation['suggestions'].append(f"Try categorical columns: {', '.join(categorical_cols)}")

        # Check for mentioned columns
        mentioned_cols = [col for col in columns if col.lower() in request_lower]
        if mentioned_cols:
            validation['required_columns'] = mentioned_cols

        return validation

    def _add_bar_labels(self, fig: go.Figure):
        """
        Automatically add text labels to bar charts

        Args:
            fig: Plotly figure to modify
        """
        try:
            # Check if this is a bar chart
            has_bar_traces = any(trace.type == 'bar' for trace in fig.data)

            if has_bar_traces:
                # Add text labels to all bar traces
                for trace in fig.data:
                    if trace.type == 'bar':
                        # Get the y values and use them as text
                        y_values = trace.y
                        if y_values is not None:
                            # Format numbers nicely
                            text_labels = [f'{int(val) if float(val).is_integer() else val:.1f}' for val in y_values]
                            trace.update(text=text_labels, textposition='outside')

                # Adjust y-axis range to accommodate labels
                if fig.layout.yaxis:
                    current_range = fig.layout.yaxis.range
                    if current_range:
                        max_val = max(current_range)
                        fig.update_layout(yaxis=dict(range=[0, max_val * 1.15]))

        except Exception as e:
            print(f"Warning: Could not add bar labels: {e}")
            # Don't fail the chart if labeling fails