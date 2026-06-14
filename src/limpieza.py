"""
limpieza.py
-----------
Carga los dos datasets crudos, los limpia y genera el dataset final procesado.

Datasets esperados en data/raw/:
  - flights.csv          → vuelos 2019-2023 (dataset principal)
  - airports.csv         → metadatos de aeropuertos (IATA, ciudad, país, coords)

Output:
  - data/processed/dataset_final.csv
"""

import pandas as pd
import numpy as np
import os

# ─── Rutas ────────────────────────────────────────────────────────────────────
RAW_DIR       = os.path.join("data", "raw")
PROCESSED_DIR = os.path.join("data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

FLIGHTS_PATH  = os.path.join(RAW_DIR, "flights.csv")
AIRPORTS_PATH = os.path.join(RAW_DIR, "airports.csv")
OUTPUT_PATH   = os.path.join(PROCESSED_DIR, "dataset_final.csv")


# ─── 1. Carga de datos ────────────────────────────────────────────────────────
print("📂 Cargando datasets...")

flights = pd.read_csv(FLIGHTS_PATH, low_memory=False)
airports = pd.read_csv(AIRPORTS_PATH, header=None, low_memory=False)
airports.columns = ["id","name","city","country","iata","icao","latitude","longitude","altitude","timezone_offset","dst","timezone","type","source"]

print(f"   Vuelos:     {flights.shape[0]:,} filas × {flights.shape[1]} columnas")
print(f"   Aeropuertos:{airports.shape[0]:,} filas × {airports.shape[1]} columnas")


# ─── 2. Limpieza del dataset de aeropuertos ───────────────────────────────────
print("\n✈️  Limpiando aeropuertos...")

# Nos quedamos solo con aeropuertos (type == 'airport')
if "type" in airports.columns:
    airports = airports[airports["type"] == "airport"].copy()

# Estandarizamos nombres de columnas
airports.columns = airports.columns.str.strip().str.lower().str.replace(" ", "_")

# Columnas que nos interesan para el merge
airport_cols_needed = ["iata", "name", "city", "country", "latitude", "longitude", "timezone"]
airport_cols_available = [c for c in airport_cols_needed if c in airports.columns]
airports = airports[airport_cols_available].copy()

# Eliminamos aeropuertos sin código IATA (no sirven para el join)
airports = airports.dropna(subset=["iata"])
airports = airports[airports["iata"].str.len() == 3]
airports = airports.drop_duplicates(subset="iata")

print(f"   Aeropuertos válidos (con IATA): {len(airports):,}")


# ─── 3. Limpieza del dataset de vuelos ────────────────────────────────────────
print("\n🛫 Limpiando vuelos...")

# Estandarizamos nombres de columnas
flights.columns = flights.columns.str.strip().str.lower().str.replace(" ", "_")

# Eliminamos duplicados exactos
n_before = len(flights)
flights = flights.drop_duplicates()
print(f"   Duplicados eliminados: {n_before - len(flights):,}")

# ── Columnas clave esperadas en el dataset de Kaggle ──
# Adaptamos nombres comunes del dataset patrickzel/flight-delay-and-cancellation-dataset-2019-2023
rename_map = {
    "fl_date":          "fecha",
    "airline":          "aerolinea",
    "origin":           "origen_iata",
    "dest":             "destino_iata",
    "dep_delay":        "retraso_salida_min",
    "arr_delay":        "retraso_llegada_min",
    "cancelled":        "cancelado",
    "cancellation_code":"codigo_cancelacion",
    "diverted":         "desviado",
    "air_time":         "tiempo_vuelo_min",
    "distance":         "distancia_millas",
    "carrier_delay":    "retraso_aerolinea_min",
    "weather_delay":    "retraso_clima_min",
    "nas_delay":        "retraso_nas_min",
    "security_delay":   "retraso_seguridad_min",
    "late_aircraft_delay": "retraso_avion_anterior_min",
}
flights = flights.rename(columns={k: v for k, v in rename_map.items() if k in flights.columns})

# ── Convertir fecha ──
if "fecha" in flights.columns:
    flights["fecha"] = pd.to_datetime(flights["fecha"], errors="coerce")
    flights["año"]       = flights["fecha"].dt.year
    flights["mes"]       = flights["fecha"].dt.month
    flights["dia_semana"]= flights["fecha"].dt.day_name()
    flights["trimestre"] = flights["fecha"].dt.quarter

# ── Columnas numéricas: coerción segura ──
num_cols = [
    "retraso_salida_min", "retraso_llegada_min",
    "tiempo_vuelo_min", "distancia_millas",
    "retraso_aerolinea_min", "retraso_clima_min",
    "retraso_nas_min", "retraso_seguridad_min", "retraso_avion_anterior_min"
]
for col in num_cols:
    if col in flights.columns:
        flights[col] = pd.to_numeric(flights[col], errors="coerce")

# ── Booleanos ──
for col in ["cancelado", "desviado"]:
    if col in flights.columns:
        flights[col] = flights[col].astype(float).astype("boolean")

# ── Eliminar filas sin aeropuerto origen o destino ──
for col in ["origen_iata", "destino_iata"]:
    if col in flights.columns:
        flights = flights.dropna(subset=[col])

# ── Filtrar retrasos extremos (outliers claros: > 24 horas = 1440 min) ──
for col in ["retraso_salida_min", "retraso_llegada_min"]:
    if col in flights.columns:
        flights = flights[flights[col].isna() | (flights[col].abs() <= 1440)]

print(f"   Filas tras limpieza: {len(flights):,}")


# ─── 4. Nueva variable: franja horaria de salida ──────────────────────────────
dep_time_col = next((c for c in flights.columns if "dep_time" in c or "crs_dep" in c), None)
if dep_time_col:
    flights[dep_time_col] = pd.to_numeric(flights[dep_time_col], errors="coerce")
    def franja(h):
        if pd.isna(h): return np.nan
        h = int(h) // 100
        if 6 <= h < 12:  return "Mañana"
        elif 12 <= h < 18: return "Tarde"
        elif 18 <= h < 22: return "Noche"
        else: return "Madrugada"
    flights["franja_horaria"] = flights[dep_time_col].apply(franja)


# ─── 5. Nueva variable: severidad del retraso ─────────────────────────────────
if "retraso_llegada_min" in flights.columns:
    def severidad(x):
        if pd.isna(x) or x <= 0:  return "Sin retraso"
        elif x <= 15:              return "Leve (≤15 min)"
        elif x <= 60:              return "Moderado (16-60 min)"
        else:                      return "Grave (>60 min)"
    flights["severidad_retraso"] = flights["retraso_llegada_min"].apply(severidad)


# ─── 6. Merge con aeropuertos (origen) ───────────────────────────────────────
print("\n🔗 Uniendo con datos de aeropuertos...")

if "origen_iata" in flights.columns and "iata" in airports.columns:
    airports_origen = airports.add_prefix("origen_")
    airports_origen = airports_origen.rename(columns={"origen_iata": "origen_iata"})
    flights = flights.merge(airports_origen, on="origen_iata", how="left")

    airports_destino = airports.add_prefix("destino_")
    airports_destino = airports_destino.rename(columns={"destino_iata": "destino_iata"})
    flights = flights.merge(airports_destino, on="destino_iata", how="left")

print(f"   Dataset final: {flights.shape[0]:,} filas × {flights.shape[1]} columnas")


# ─── 7. Informe de valores nulos ──────────────────────────────────────────────
print("\n📊 Valores nulos por columna (top 10):")
nulls = flights.isnull().sum()
nulls = nulls[nulls > 0].sort_values(ascending=False).head(10)
for col, n in nulls.items():
    print(f"   {col}: {n:,} ({n/len(flights)*100:.1f}%)")


# ─── 8. Guardar dataset final ─────────────────────────────────────────────────
flights.to_csv(OUTPUT_PATH, index=False)
print(f"\n✅ Dataset final guardado en: {OUTPUT_PATH}")
print(f"   {flights.shape[0]:,} filas × {flights.shape[1]} columnas")
