# ✈️ Análisis de Retrasos y Cancelaciones de Vuelos en EE.UU. (2019–2023)

## Objetivo del proyecto

Analizar los patrones de retrasos y cancelaciones en vuelos domésticos de EE.UU. entre 2019 y 2023, identificando las aerolíneas, aeropuertos, causas y factores temporales que más influyen en la puntualidad del tráfico aéreo americano.

---

## Datasets utilizados

| Dataset | Fuente | Filas aprox. | Descripción |
|---|---|---|---|
| `flights.csv` | [Kaggle – Flight Delay and Cancellation 2019-2023](https://www.kaggle.com/datasets/patrickzel/flight-delay-and-cancellation-dataset-2019-2023) | ~7M | Vuelos domésticos EE.UU. con retrasos, cancelaciones y causas |
| `airports.csv` | [Kaggle – Airports, Train Stations and Ferry Terminals](https://www.kaggle.com/datasets/open-flights/airports-train-stations-and-ferry-terminals) | ~7.6K | Metadatos de aeropuertos: nombre, ciudad, país, IATA, coordenadas |

**Clave de unión:** código IATA del aeropuerto (`origin` / `dest` ↔ `iata`)

---

## Estructura del repositorio

```
Proyecto_Final/
│
├── data/
│   ├── raw/
│   │   ├── flights.csv            ← Dataset original de vuelos
│   │   └── airports.csv           ← Dataset original de aeropuertos
│   └── processed/
│       └── dataset_final.csv      ← Dataset limpio y enriquecido
│
├── notebooks/
│   └── analisis.ipynb             ← EDA completo y documentado
│
├── src/
│   ├── limpieza.py                ← Limpieza, transformación y merge
│   └── analisis.py                ← Análisis estadístico y gráficos
│
├── dashboard/
│   └── dashboard.pbix             ← Dashboard interactivo en Power BI
│
├── reports/
│   └── informe_final.pdf          ← Informe con conclusiones
│
├── images/
│   └── graficos/                  ← Gráficos exportados (.png)
│
├── README.md
└── requirements.txt
```

---

## Pasos del desarrollo

### 1. Obtención de datos
Descarga directa desde Kaggle de los dos datasets en formato CSV.

### 2. Limpieza y transformación (`src/limpieza.py`)
- Estandarización de nombres de columnas
- Eliminación de duplicados
- Conversión y descomposición de fechas (año, mes, día semana, trimestre)
- Coerción de variables numéricas
- Filtrado de outliers extremos (retrasos > 24h)
- Creación de nuevas variables: `severidad_retraso`, `franja_horaria`
- Merge de ambos datasets por código IATA → enriquecimiento geográfico

### 3. Análisis exploratorio (`notebooks/analisis.ipynb`)
- Estadísticas descriptivas y KPIs globales
- Análisis temporal: evolución anual, estacionalidad mensual, día de la semana
- Ranking de aerolíneas por retraso medio y tasa de cancelación
- Top aeropuertos con más cancelaciones
- Análisis de causas de retraso
- Matriz de correlación entre variables numéricas

### 4. Visualizaciones (`src/analisis.py` + `images/graficos/`)
- Tendencia anual de vuelos y retraso
- Retraso por aerolínea
- Estacionalidad mensual
- Retraso por día de la semana
- Distribución de causas de retraso
- Top aeropuertos con más cancelaciones
- Matriz de correlación

### 5. Dashboard (`dashboard/dashboard.pbix`)
Panel interactivo en Power BI con:
- KPIs: total vuelos, tasa cancelación, retraso medio
- Filtros por año, aerolínea y aeropuerto
- Mapa geográfico de cancelaciones por aeropuerto
- Gráficos de tendencia temporal
- Ranking de aerolíneas

---

## Metodología

Se ha seguido un enfoque de análisis descriptivo y exploratorio (EDA), sin modelado predictivo. El objetivo es extraer conclusiones accionables a partir de los datos históricos mediante visualizaciones y estadísticas agregadas.

**Herramientas:** Python 3.10 · Pandas · Matplotlib · Seaborn · Power BI · VS Code

---

## Principales conclusiones

1. **COVID-19** provocó una caída del ~60% en vuelos en 2020, con recuperación progresiva hasta 2023.
2. **Estacionalidad clara**: junio–agosto y diciembre son los meses con más retrasos.
3. **Causa principal de retraso**: los problemas con el avión anterior en rotación son el mayor factor.
4. La **tasa de cancelación** varía significativamente entre aeropuertos según su exposición meteorológica.
5. Los **viernes y lunes** concentran los mayores retrasos medios de la semana.

---

## Cómo ejecutar el proyecto

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu_usuario/Proyecto_Final.git
cd Proyecto_Final

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Colocar los datasets en data/raw/
#    → flights.csv
#    → airports.csv

# 4. Ejecutar limpieza (genera dataset_final.csv)
python src/limpieza.py

# 5. Ejecutar análisis y gráficos
python src/analisis.py

# 6. Abrir notebook
jupyter notebook notebooks/analisis.ipynb
```

---

## Autor

**[Tu nombre]** · Proyecto Final · Bootcamp de Análisis de Datos
