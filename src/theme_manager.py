"""
Theme Manager for VizBot
Handles color palettes, chart styling, and visual themes for professional visualizations
"""

import plotly.graph_objects as go
from typing import Dict, List, Any
import plotly.express as px

class ThemeManager:
    """Manages visual themes and styling for charts"""

    def __init__(self):
        self.themes = self._initialize_themes()
        self.current_theme = "corporate"

    def _initialize_themes(self) -> Dict[str, Dict[str, Any]]:
        """Initialize all available themes with their configurations"""
        return {
            "corporate": {
                "name": "🏢 Corporate",
                "description": "Professional blue-based palette for business presentations",
                "colors": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
                          "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#fafafa",
                "grid_color": "#e1e5e9",
                "font_color": "#2c3e50",
                "font_family": "Arial, sans-serif"
            },

            "dark": {
                "name": "🌙 Dark Mode",
                "description": "Dark background with vibrant accent colors",
                "colors": ["#00d4ff", "#ff6b6b", "#4ecdc4", "#45b7d1", "#96ceb4",
                          "#ffeaa7", "#dda0dd", "#98d8c8", "#f7dc6f", "#bb8fce"],
                "background": "#1e1e1e",
                "paper_bgcolor": "#1e1e1e",
                "plot_bgcolor": "#2d2d2d",
                "grid_color": "#404040",
                "font_color": "#ffffff",
                "font_family": "Arial, sans-serif"
            },

            "ocean": {
                "name": "🌊 Ocean",
                "description": "Cool blues and aqua tones inspired by the ocean",
                "colors": ["#006994", "#13a3d4", "#19b4d4", "#47c5de", "#7dd5e8",
                          "#b3e5f1", "#1e88a8", "#4fb3d9", "#87ceeb", "#b0e0e6"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#f8fcff",
                "grid_color": "#e3f2fd",
                "font_color": "#0d47a1",
                "font_family": "Arial, sans-serif"
            },

            "sunset": {
                "name": "🔥 Sunset",
                "description": "Warm oranges, reds and yellows like a beautiful sunset",
                "colors": ["#ff6b35", "#f7931e", "#ffd23f", "#ff9f1c", "#ffb627",
                          "#ff8a65", "#ff7043", "#ff5722", "#e64a19", "#d84315"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#fffbf5",
                "grid_color": "#ffeaa7",
                "font_color": "#8b4513",
                "font_family": "Arial, sans-serif"
            },

            "nature": {
                "name": "🌱 Nature",
                "description": "Earth tones and natural greens for organic feel",
                "colors": ["#2d5016", "#466d1d", "#5b8a24", "#70a82b", "#85c732",
                          "#8fbc8f", "#9acd32", "#6b8e23", "#556b2f", "#808000"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#f9fff9",
                "grid_color": "#e8f5e8",
                "font_color": "#2d5016",
                "font_family": "Arial, sans-serif"
            },

            "executive": {
                "name": "💼 Executive",
                "description": "Sophisticated grays with strategic color accents",
                "colors": ["#34495e", "#3498db", "#e74c3c", "#f39c12", "#9b59b6",
                          "#1abc9c", "#95a5a6", "#7f8c8d", "#bdc3c7", "#ecf0f1"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#fafbfc",
                "grid_color": "#eaeded",
                "font_color": "#2c3e50",
                "font_family": "Georgia, serif"
            },

            "minimal": {
                "name": "📊 Minimal",
                "description": "Clean and simple with soft, muted colors",
                "colors": ["#667eea", "#764ba2", "#f093fb", "#f5576c", "#4facfe",
                          "#00f2fe", "#43e97b", "#38f9d7", "#ffecd2", "#fcb69f"],
                "background": "#ffffff",
                "paper_bgcolor": "#ffffff",
                "plot_bgcolor": "#fdfdfd",
                "grid_color": "#f0f0f0",
                "font_color": "#4a4a4a",
                "font_family": "Helvetica, Arial, sans-serif"
            }
        }

    def get_available_themes(self) -> Dict[str, str]:
        """Get list of available themes with their display names"""
        return {key: theme["name"] for key, theme in self.themes.items()}

    def set_theme(self, theme_name: str) -> bool:
        """Set the current active theme"""
        if theme_name in self.themes:
            self.current_theme = theme_name
            return True
        return False

    def get_current_theme(self) -> str:
        """Get current active theme name"""
        return self.current_theme

    def get_theme_info(self, theme_name: str = None) -> Dict[str, Any]:
        """Get complete theme configuration"""
        theme = theme_name or self.current_theme
        return self.themes.get(theme, self.themes["corporate"])

    def get_color_palette(self, theme_name: str = None) -> List[str]:
        """Get color palette for the specified theme"""
        theme_info = self.get_theme_info(theme_name)
        return theme_info["colors"]

    def apply_theme_to_figure(self, fig: go.Figure, theme_name: str = None) -> go.Figure:
        """Apply theme styling to a Plotly figure"""
        theme_info = self.get_theme_info(theme_name)

        # Update layout with theme colors
        fig.update_layout(
            paper_bgcolor=theme_info["paper_bgcolor"],
            plot_bgcolor=theme_info["plot_bgcolor"],
            font=dict(
                family=theme_info["font_family"],
                color=theme_info["font_color"]
            ),
            colorway=theme_info["colors"]
        )

        # Force update trace colors for bar charts and other chart types
        colors = theme_info["colors"]
        for i, trace in enumerate(fig.data):
            color_index = i % len(colors)

            if trace.type == 'bar':
                trace.marker.color = colors[color_index]
                trace.marker.line = dict(color=colors[color_index], width=1)
            elif trace.type == 'scatter':
                trace.marker.color = colors[color_index]
                if trace.mode and 'lines' in trace.mode:
                    trace.line.color = colors[color_index]
            elif trace.type == 'line':
                trace.line.color = colors[color_index]
            elif hasattr(trace, 'marker') and hasattr(trace.marker, 'color'):
                trace.marker.color = colors[color_index]

        # Update grid and axis colors
        fig.update_xaxes(
            gridcolor=theme_info["grid_color"],
            linecolor=theme_info["grid_color"],
            tickcolor=theme_info["font_color"],
            tickfont=dict(color=theme_info["font_color"])
        )
        fig.update_yaxes(
            gridcolor=theme_info["grid_color"],
            linecolor=theme_info["grid_color"],
            tickcolor=theme_info["font_color"],
            tickfont=dict(color=theme_info["font_color"])
        )

        return fig

    def get_theme_template(self, theme_name: str = None) -> str:
        """Get Plotly template name for the theme"""
        theme_info = self.get_theme_info(theme_name)

        # Map themes to Plotly templates
        template_mapping = {
            "dark": "plotly_dark",
            "corporate": "plotly_white",
            "minimal": "simple_white",
            "executive": "plotly_white"
        }

        return template_mapping.get(theme_name or self.current_theme, "plotly_white")

    def create_themed_figure(self, chart_type: str = "scatter", theme_name: str = None) -> go.Figure:
        """Create a new figure with theme applied"""
        template = self.get_theme_template(theme_name)
        fig = go.Figure()
        fig.update_layout(template=template)

        # Apply additional theme customizations
        fig = self.apply_theme_to_figure(fig, theme_name)

        return fig

    def get_theme_css(self, theme_name: str = None) -> str:
        """Generate CSS for Streamlit interface to match chart theme"""
        theme_info = self.get_theme_info(theme_name)

        primary_color = theme_info["colors"][0]
        background_color = theme_info["background"]
        font_color = theme_info["font_color"]

        return f"""
        <style>
        .themed-container {{
            background-color: {background_color};
            color: {font_color};
            border-radius: 10px;
            padding: 20px;
            margin: 10px 0;
        }}

        .theme-accent {{
            color: {primary_color};
            font-weight: bold;
        }}

        .theme-header {{
            background: linear-gradient(90deg, {primary_color}22, {theme_info["colors"][1]}22);
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid {primary_color};
        }}
        </style>
        """