# VizBot 🤖📊

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![AI Powered](https://img.shields.io/badge/AI%20Powered-OpenAI%20%7C%20Anthropic-purple.svg)](https://openai.com)

> **VizBot es una plataforma de Business Intelligence (BI) conversacional que permite a los usuarios explorar, analizar y visualizar datos complejos usando lenguaje natural, sin necesidad de código.**

VizBot es un asistente inteligente que transforma la manera en que interactúas con los datos. Simplemente carga tu dataset o conéctate a tu base de datos, haz preguntas en lenguaje natural y observa cómo VizBot realiza análisis complejos y genera visualizaciones interactivas al instante.

## ✨ Key Features

### 🗣️ **Natural Language Interface**
- **Análisis Conversacional**: Realiza preguntas como "muéstrame las tendencias de ventas por región" o "¿cuál es la distribución de los segmentos de cliente?".
- **Reconocimiento Inteligente de Intenciones**: La IA comprende peticiones de análisis complejas, desde gráficos simples hasta perfiles de datos detallados.
- **Conciencia del Contexto**: Mantiene el historial de la conversación para permitir análisis iterativos y preguntas de seguimiento.

### 🤖 **Análisis Exploratorio Automatizado**
- **Estadísticas Descriptivas**: Obtén un resumen estadístico completo (media, mediana, desviación estándar, etc.) de tus datos numéricos con un solo comando.
- **Diagnóstico de Calidad de Datos**: Detecta y analiza valores nulos y filas duplicadas al instante para diagnosticar la salud de tus datos.
- **Perfilador de Categorías Inteligente**: Analiza automáticamente columnas de texto, mostrando distribuciones de frecuencia para datos de baja cardinalidad (ej. Regiones) e informes de Top/Bottom 10 para datos de alta cardinalidad (ej. Nombres de Productos).

### 📊 **Conectividad de Datos Avanzada**
- **Soporte de Archivos**: CSV, Excel (XLSX/XLS) con soporte para múltiples hojas.
- **Integración con Bases de Datos**: Conéctate directamente a **SQL Server** y **PostgreSQL** con autenticación de Windows o SQL.
- **Auto-Descubrimiento**: Detecta y lista automáticamente las tablas disponibles en la base de datos para simplificar la creación de consultas.
- **Preparado para Big Data**: Integración con Dask para procesar datasets que son demasiado grandes para caber en memoria.

### 🎯 **Motor de Visualización Inteligente**
- **Generación Automática**: Crea el tipo de gráfico más apropiado basándose en tus datos y tu petición.
- **Gráficos Interactivos**: Potenciado por Plotly para visualizaciones de grado profesional, interactivas y exportables.
- **Insights Generados por IA**: Va más allá de la visualización proporcionando insights de texto automatizados que resaltan los hallazgos clave en tus gráficos.

### 🚀 **Características de Nivel Empresarial**
- **Soporte Multi-LLM**: Flexibilidad para cambiar entre los modelos de OpenAI (GPT-4o, GPT-3.5) y Anthropic (Claude 3).
- **Ejecución Segura**: Ejecución de código en un entorno aislado (sandbox) con validaciones de seguridad para proteger tu sistema.
- **Persistencia de Sesión**: Mantiene el historial del chat y el estado de las visualizaciones durante tu sesión.
- **Rendimiento Optimizado**: Caché y procesamiento de datos eficiente para una experiencia de usuario fluida.

## 🎬 Quick Demo

```bash
# Clone and setup
git clone <repository-url>
cd VizBot
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your OpenAI/Anthropic API keys

# Launch the application
streamlit run src/app.py
```

## 💬 Example Conversations

### **Análisis de Negocio**
```
👤 "Crea un gráfico de barras mostrando el rendimiento de ventas por trimestre"
🤖 Crea un gráfico de barras interactivo con el desglose trimestral.

👤 "¿Qué productos tienen los márgenes de ganancia más altos?"
🤖 Genera un gráfico de dispersión con un análisis de margen de ganancia.

👤 "Crea un dashboard que muestre las tendencias de ingresos y los mejores clientes"
🤖 Construye un completo dashboard con múltiples gráficos.
```

### **Análisis y Exploración de Datos**
```
👤 "dame las estadísticas descriptivas"
🤖 Genera una tabla completa con las estadísticas de todas las columnas numéricas.

👤 "analiza la distribución de la columna 'Región'"
🤖 Crea un gráfico de frecuencia ordenado para la columna 'Región', mostrando conteos y porcentajes.

👤 "muéstrame un resumen de 'Nombre de Producto'"
🤖 Detecta que hay muchos productos y genera un informe con el Top 10 más y menos frecuentes.

👤 "analiza los valores nulos"
🤖 Escanea el dataset y proporciona una tabla resumiendo cualquier dato faltante.
```

## 🏗️ Architecture

```
VizBot/
├── 🎯 src/
│   ├── app.py              # Streamlit UI & main application logic
│   ├── llm_engine.py       # AI prompt engineering & model management
│   ├── data_processor.py   # Data loading, cleaning & database connectivity
│   └── visualizer.py       # Chart generation & code execution engine
├── 📊 data/                # Sample datasets for testing
├── 🎨 assets/              # UI assets and styling
├── 📚 docs/                # Technical documentation
├── 🧪 tests/               # Unit tests and validation
├── ⚙️ requirements.txt     # Python dependencies
└── 🔧 .env.example         # Environment configuration template
```

## 🔧 Installation & Configuration

### Prerequisites
- Python 3.8 or higher
- OpenAI API key or Anthropic API key
- Optional: Database access for SQL Server/PostgreSQL

### Step-by-Step Setup

1. **Clone the Repository**
   ```bash
   git clone <your-repository-url>
   cd VizBot
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` file:
   ```env
   # Choose your preferred AI provider
   OPENAI_API_KEY=your_openai_key_here
   ANTHROPIC_API_KEY=your_anthropic_key_here

   # Default settings
   DEFAULT_LLM_PROVIDER=openai
   DEFAULT_MODEL=gpt-4o-mini
   ```

4. **Launch Application**
   ```bash
   streamlit run src/app.py
   ```

5. **Access Interface**
   Open your browser to `http://localhost:8501`

### Database Configuration (Optional)

For SQL Server integration:
- Ensure ODBC Driver 17 for SQL Server is installed
- Configure Windows Authentication or SQL Server credentials
- Verify database connectivity and permissions

## 🎯 Usage Guide

### Data Sources

**File Upload**
- Drag & drop CSV or Excel files
- Multi-sheet Excel support with sheet selection
- Automatic data type detection and cleaning

**Database Connection**
1. Select database type (SQL Server/PostgreSQL)
2. Enter connection details
3. Click "🔍 Detect Tables" to auto-discover available tables
4. Choose table and query type from dropdown
5. Load data with generated SQL queries

### Visualization Creation

**Natural Language Queries**
- "Create a [chart type] showing [data] by [category]"
- "What's the trend in [metric] over time?"
- "Compare [field1] versus [field2] across [grouping]"
- "Show me the distribution of [numeric field]"

**Supported Chart Types**
- 📊 Bar Charts, Column Charts
- 📈 Line Charts, Area Charts
- 🔍 Scatter Plots, Bubble Charts
- 🥧 Pie Charts, Donut Charts
- 🌡️ Heatmaps, Correlation Matrices
- 📊 Histograms, Box Plots
- 📊 Multi-series Dashboards

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | Streamlit | Interactive web interface |
| **Visualization** | Plotly | Professional interactive charts |
| **AI Engine** | OpenAI GPT-4 / Anthropic Claude | Natural language processing |
| **Data Processing** | Pandas / Dask | Data manipulation & analysis |
| **Database** | SQLAlchemy + pyodbc | Multi-database connectivity |
| **Security** | Custom validation | Safe code execution |

## 🎨 Sample Datasets

The `data/` folder includes sample datasets for testing:
- **Sales Data**: Quarterly sales performance metrics
- **Customer Analytics**: Demographics and behavior patterns
- **Financial Data**: Revenue, expenses, and profitability analysis

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🌟 Support & Community

- 🐛 **Issues**: Report bugs or request features
- 💬 **Discussions**: Join our community discussions
- 📧 **Contact**: [your-email@domain.com]
- 🔗 **LinkedIn**: [Your LinkedIn Profile]

## 🚀 What's Next?

- [ ] Real-time data streaming integration
- [ ] Advanced statistical analysis features
- [ ] Collaborative workspace for teams
- [ ] API endpoints for programmatic access
- [ ] Custom theme and branding options

---

**Made with ❤️ by Edwin Quintero** | **Powered by AI** 🤖

*Transform data into insights. Transform insights into action.*
