"""
analisis.py
-----------
Análisis descriptivo y estadístico del dataset final de vuelos.
Genera gráficos guardados en images/graficos/.

Input:  data/processed/dataset_final.csv
Output: images/graficos/*.png
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import os
import warnings
warnings.filterwarnings("ignore")

# ─── Configuración visual ─────────────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({"figure.dpi": 150, "figure.figsize": (12, 6)})

IMAGES_DIR = os.path.join("images", "graficos")
os.makedirs(IMAGES_DIR, exist_ok=True)

DATA_PATH = os.path.join("data", "processed", "dataset_final.csv")


# ─── Carga ────────────────────────────────────────────────────────────────────
print("📂 Cargando dataset final...")
df = pd.read_csv(DATA_PATH, low_memory=False, parse_dates=["fecha"])
print(f"   {df.shape[0]:,} filas × {df.shape[1]} columnas\n")


# ═══════════════════════════════════════════════════════════════════════════════
# 1. ESTADÍSTICAS DESCRIPTIVAS
# ═══════════════════════════════════════════════════════════════════════════════
print("=" * 60)
print("1. ESTADÍSTICAS DESCRIPTIVAS")
print("=" * 60)

num_cols = ["retraso_salida_min", "retraso_llegada_min",
            "tiempo_vuelo_min", "distancia_millas"]
num_cols = [c for c in num_cols if c in df.columns]

desc = df[num_cols].describe().T
desc["skewness"] = df[num_cols].skew()
print(desc.round(2).to_string())

# Tasa de cancelación global
if "cancelado" in df.columns:
    tasa_cancel = df["cancelado"].mean() * 100
    print(f"\n   Tasa de cancelación global: {tasa_cancel:.2f}%")

# Tasa de retraso (llegada > 0 min)
if "retraso_llegada_min" in df.columns:
    tasa_retraso = (df["retraso_llegada_min"] > 0).mean() * 100
    print(f"   Vuelos con retraso en llegada: {tasa_retraso:.1f}%")
    print(f"   Retraso medio (solo retrasados): {df[df['retraso_llegada_min'] > 0]['retraso_llegada_min'].mean():.1f} min")


# ═══════════════════════════════════════════════════════════════════════════════
# 2. ANÁLISIS POR AÑO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("2. TENDENCIA ANUAL")
print("=" * 60)

if "año" in df.columns and "retraso_llegada_min" in df.columns:
    anual = df.groupby("año").agg(
        total_vuelos=("retraso_llegada_min", "count"),
        retraso_medio=("retraso_llegada_min", "mean"),
        tasa_cancelacion=("cancelado", "mean") if "cancelado" in df.columns else ("retraso_llegada_min", "count")
    ).reset_index()
    print(anual.to_string(index=False))

    fig, ax1 = plt.subplots()
    ax2 = ax1.twinx()
    ax1.bar(anual["año"], anual["total_vuelos"], color="#5b9bd5", alpha=0.7, label="Total vuelos")
    ax2.plot(anual["año"], anual["retraso_medio"], color="#ed7d31", marker="o", linewidth=2, label="Retraso medio (min)")
    ax1.set_xlabel("Año")
    ax1.set_ylabel("Total vuelos", color="#5b9bd5")
    ax2.set_ylabel("Retraso medio (min)", color="#ed7d31")
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
    plt.title("Evolución anual: vuelos y retraso medio")
    fig.legend(loc="upper right", bbox_to_anchor=(0.88, 0.88))
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "01_tendencia_anual.png"))
    plt.close()
    print("   → Gráfico guardado: 01_tendencia_anual.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 3. ANÁLISIS POR AEROLÍNEA
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("3. RANKING DE AEROLÍNEAS")
print("=" * 60)

aerolinea_col = next((c for c in df.columns if "aerolinea" in c or "airline" in c.lower()), None)

if aerolinea_col and "retraso_llegada_min" in df.columns:
    top_aerolineas = (
        df.groupby(aerolinea_col)
        .agg(
            vuelos=("retraso_llegada_min", "count"),
            retraso_medio=("retraso_llegada_min", "mean"),
            pct_retrasados=(
                "retraso_llegada_min",
                lambda x: (x > 0).mean() * 100
            )
        )
        .query("vuelos > 1000")
        .sort_values("retraso_medio", ascending=False)
        .head(15)
        .reset_index()
    )
    print(top_aerolineas.to_string(index=False))

    fig, ax = plt.subplots()
    bars = ax.barh(
        top_aerolineas[aerolinea_col][::-1],
        top_aerolineas["retraso_medio"][::-1],
        color=sns.color_palette("RdYlGn_r", len(top_aerolineas))
    )
    ax.set_xlabel("Retraso medio en llegada (min)")
    ax.set_title("Retraso medio por aerolínea (Top 15)")
    for bar, val in zip(bars, top_aerolineas["retraso_medio"][::-1]):
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height()/2,
                f"{val:.1f}", va="center", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "02_retraso_por_aerolinea.png"))
    plt.close()
    print("   → Gráfico guardado: 02_retraso_por_aerolinea.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 4. ANÁLISIS POR MES (ESTACIONALIDAD)
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("4. ESTACIONALIDAD MENSUAL")
print("=" * 60)

if "mes" in df.columns and "retraso_llegada_min" in df.columns:
    meses_nombre = {1:"Ene",2:"Feb",3:"Mar",4:"Abr",5:"May",6:"Jun",
                    7:"Jul",8:"Ago",9:"Sep",10:"Oct",11:"Nov",12:"Dic"}
    mensual = (
        df.groupby("mes")["retraso_llegada_min"]
        .agg(["mean","median","count"])
        .rename(columns={"mean":"retraso_medio","median":"mediana","count":"vuelos"})
        .reset_index()
    )
    mensual["mes_nombre"] = mensual["mes"].map(meses_nombre)
    print(mensual[["mes_nombre","vuelos","retraso_medio","mediana"]].to_string(index=False))

    fig, ax = plt.subplots()
    ax.plot(mensual["mes"], mensual["retraso_medio"], marker="o", color="#5b9bd5", linewidth=2, label="Retraso medio")
    ax.plot(mensual["mes"], mensual["mediana"],       marker="s", color="#ed7d31", linewidth=2, linestyle="--", label="Mediana")
    ax.set_xticks(mensual["mes"])
    ax.set_xticklabels(mensual["mes_nombre"])
    ax.set_ylabel("Minutos de retraso")
    ax.set_title("Estacionalidad del retraso por mes")
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "03_estacionalidad_mensual.png"))
    plt.close()
    print("   → Gráfico guardado: 03_estacionalidad_mensual.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 5. ANÁLISIS POR DÍA DE LA SEMANA
# ═══════════════════════════════════════════════════════════════════════════════
if "dia_semana" in df.columns and "retraso_llegada_min" in df.columns:
    orden_dias = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    orden_dias_es = ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"]

    diario = (
        df.groupby("dia_semana")["retraso_llegada_min"]
        .mean()
        .reindex(orden_dias)
        .reset_index()
    )
    diario.columns = ["dia", "retraso_medio"]
    diario["dia_es"] = orden_dias_es

    fig, ax = plt.subplots(figsize=(10, 5))
    colors = ["#ed7d31" if v == diario["retraso_medio"].max() else "#5b9bd5"
              for v in diario["retraso_medio"]]
    ax.bar(diario["dia_es"], diario["retraso_medio"], color=colors)
    ax.set_ylabel("Retraso medio (min)")
    ax.set_title("Retraso medio por día de la semana")
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "04_retraso_por_dia.png"))
    plt.close()
    print("\n   → Gráfico guardado: 04_retraso_por_dia.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 6. CAUSAS DE RETRASO
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("5. CAUSAS DE RETRASO")
print("=" * 60)

causa_cols = {
    "retraso_aerolinea_min":      "Aerolínea",
    "retraso_clima_min":          "Clima",
    "retraso_nas_min":            "Sistema aéreo (NAS)",
    "retraso_seguridad_min":      "Seguridad",
    "retraso_avion_anterior_min": "Avión anterior"
}
causa_cols_disponibles = {k: v for k, v in causa_cols.items() if k in df.columns}

if causa_cols_disponibles:
    medias_causas = (
        df[list(causa_cols_disponibles.keys())]
        .mean()
        .rename(causa_cols_disponibles)
        .sort_values(ascending=False)
    )
    print(medias_causas.round(2).to_string())

    fig, ax = plt.subplots(figsize=(9, 5))
    medias_causas.plot(kind="bar", ax=ax,
                       color=sns.color_palette("Blues_r", len(medias_causas)),
                       edgecolor="white")
    ax.set_ylabel("Retraso medio (min)")
    ax.set_title("Impacto medio de cada causa de retraso")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "05_causas_retraso.png"))
    plt.close()
    print("   → Gráfico guardado: 05_causas_retraso.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 7. TOP AEROPUERTOS CON MÁS CANCELACIONES
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("6. TOP AEROPUERTOS — CANCELACIONES")
print("=" * 60)

if "origen_iata" in df.columns and "cancelado" in df.columns:
    top_cancelaciones = (
        df.groupby("origen_iata")
        .agg(vuelos=("cancelado", "count"), cancelados=("cancelado", "sum"))
        .assign(tasa_cancelacion=lambda x: x["cancelados"] / x["vuelos"] * 100)
        .query("vuelos > 5000")
        .sort_values("tasa_cancelacion", ascending=False)
        .head(20)
        .reset_index()
    )
    print(top_cancelaciones.to_string(index=False))

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.bar(top_cancelaciones["origen_iata"],
           top_cancelaciones["tasa_cancelacion"],
           color="#c00000", alpha=0.8)
    ax.set_ylabel("Tasa de cancelación (%)")
    ax.set_title("Top 20 aeropuertos por tasa de cancelación (mín. 5.000 vuelos)")
    ax.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "06_cancelaciones_por_aeropuerto.png"))
    plt.close()
    print("   → Gráfico guardado: 06_cancelaciones_por_aeropuerto.png")


# ═══════════════════════════════════════════════════════════════════════════════
# 8. CORRELACIÓN ENTRE VARIABLES NUMÉRICAS
# ═══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("7. CORRELACIONES")
print("=" * 60)

corr_cols = [c for c in [
    "retraso_salida_min", "retraso_llegada_min",
    "tiempo_vuelo_min", "distancia_millas",
    "retraso_aerolinea_min", "retraso_clima_min",
    "retraso_nas_min", "retraso_avion_anterior_min"
] if c in df.columns]

if len(corr_cols) >= 3:
    corr_matrix = df[corr_cols].corr()
    print(corr_matrix.round(2).to_string())

    fig, ax = plt.subplots(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt=".2f",
                cmap="coolwarm", center=0, square=True, ax=ax,
                linewidths=0.5, cbar_kws={"shrink": 0.8})
    ax.set_title("Matriz de correlación entre variables numéricas")
    plt.tight_layout()
    plt.savefig(os.path.join(IMAGES_DIR, "07_correlacion.png"))
    plt.close()
    print("   → Gráfico guardado: 07_correlacion.png")


print("\n✅ Análisis completado. Gráficos guardados en:", IMAGES_DIR)
