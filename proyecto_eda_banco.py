"""
Proyecto EDA con Python - Campañas de marketing bancario

Este script realiza la carga, limpieza, transformación, unión y análisis exploratorio
sobre dos fuentes de datos:
    - bank-additional.csv
    - customer-details.xlsx

La salida del proceso se guarda en:
    - data/processed: datasets limpios y tablas resumen
    - reports/figures: gráficos del análisis exploratorio
"""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore", category=FutureWarning)


# -----------------------------------------------------------------------------
# Configuración de rutas
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
FIGURES_DIR = BASE_DIR / "reports" / "figures"

BANK_FILE = RAW_DIR / "bank-additional.csv"
CUSTOMER_FILE = RAW_DIR / "customer-details.xlsx"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------------------------------------------
# Funciones auxiliares
# -----------------------------------------------------------------------------
def standardize_columns(columns):
    """Convierte nombres de columnas a formato snake_case sencillo."""
    clean_columns = []
    for column in columns:
        clean_column = (
            str(column)
            .strip()
            .lower()
            .replace(".", "_")
            .replace(" ", "_")
            .replace("-", "_")
        )
        clean_columns.append(clean_column)
    return clean_columns


def convert_decimal_comma(series):
    """Convierte números guardados como texto con coma decimal a float."""
    return pd.to_numeric(
        series.astype(str).str.replace(",", ".", regex=False).replace("nan", np.nan),
        errors="coerce",
    )


def parse_spanish_dates(series):
    """Convierte fechas del tipo '2-agosto-2019' a datetime."""
    month_map = {
        "enero": "01",
        "febrero": "02",
        "marzo": "03",
        "abril": "04",
        "mayo": "05",
        "junio": "06",
        "julio": "07",
        "agosto": "08",
        "septiembre": "09",
        "setiembre": "09",
        "octubre": "10",
        "noviembre": "11",
        "diciembre": "12",
    }

    parts = series.astype("string").str.lower().str.strip().str.split("-", expand=True)
    parsed_dates = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    if parts.shape[1] >= 3:
        date_string = parts[0].str.zfill(2) + "-" + parts[1].map(month_map) + "-" + parts[2]
        parsed_dates = pd.to_datetime(date_string, format="%d-%m-%Y", errors="coerce")

    return parsed_dates


def rate_table(df, group_column, target_column="y_binary", min_records=0):
    """Calcula volumen y tasa de conversión por una variable categórica."""
    grouped = (
        df.groupby(group_column, dropna=False)
        .agg(
            records=(target_column, "size"),
            conversions=(target_column, "sum"),
            conversion_rate=(target_column, "mean"),
        )
        .reset_index()
    )
    grouped = grouped[grouped["records"] >= min_records]
    grouped = grouped.sort_values("conversion_rate", ascending=False)
    return grouped


def save_dataframe(df, filename):
    """Guarda un dataframe en la carpeta de datos procesados."""
    output_path = PROCESSED_DIR / filename
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path


def save_bar_chart(series, title, ylabel, filename, rotation=45):
    """Guarda un gráfico de barras a partir de una serie de Pandas."""
    plt.figure(figsize=(10, 6))
    series.plot(kind="bar")
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=rotation, ha="right")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / filename, dpi=150)
    plt.close()


# -----------------------------------------------------------------------------
# Carga de datos
# -----------------------------------------------------------------------------
def load_bank_data(path):
    """Carga el dataset principal de la campaña bancaria."""
    if not path.exists():
        raise FileNotFoundError(f"No se encuentra el archivo: {path}")
    return pd.read_csv(path)


def load_customer_details(path):
    """Carga todas las hojas del Excel de clientes y las unifica en una tabla."""
    if not path.exists():
        raise FileNotFoundError(f"No se encuentra el archivo: {path}")

    sheets = pd.read_excel(path, sheet_name=None)
    customer_frames = []

    for sheet_name, sheet_df in sheets.items():
        frame = sheet_df.copy()
        frame["customer_sheet_year"] = int(sheet_name)
        customer_frames.append(frame)

    return pd.concat(customer_frames, ignore_index=True)


# -----------------------------------------------------------------------------
# Limpieza y transformación
# -----------------------------------------------------------------------------
def clean_bank_data(bank_raw):
    """Limpia y transforma el dataset de llamadas de marketing."""
    bank = bank_raw.copy()
    bank.columns = standardize_columns(bank.columns)

    # Eliminar columnas de índice generadas en exportaciones anteriores.
    unnamed_columns = [column for column in bank.columns if column.startswith("unnamed")]
    bank = bank.drop(columns=unnamed_columns, errors="ignore")

    # Estandarizar texto en variables categóricas.
    categorical_columns = ["job", "marital", "education", "contact", "poutcome", "y"]
    for column in categorical_columns:
        if column in bank.columns:
            bank[column] = bank[column].astype("string").str.strip().str.lower()

    # Convertir variables económicas con coma decimal.
    decimal_columns = ["cons_price_idx", "cons_conf_idx", "euribor3m", "nr_employed"]
    for column in decimal_columns:
        if column in bank.columns:
            bank[column] = convert_decimal_comma(bank[column])

    # Conversión de fecha y creación de variables temporales.
    bank["date"] = parse_spanish_dates(bank["date"])
    bank["contact_year"] = bank["date"].dt.year
    bank["contact_month"] = bank["date"].dt.month

    # Variables binarias y derivadas.
    bank["y_binary"] = bank["y"].map({"yes": 1, "no": 0}).astype("Int64")
    bank["previously_contacted"] = np.where(bank["pdays"] == 999, 0, 1)
    bank["pdays_clean"] = bank["pdays"].replace(999, np.nan)

    # Tratamiento de nulos.
    # En variables categóricas se mantiene la información como 'unknown'.
    for column in ["job", "marital", "education"]:
        bank[column] = bank[column].fillna("unknown")

    # En binarias se utiliza -1 para distinguir registros desconocidos de los valores 0 y 1.
    binary_columns = ["default", "housing", "loan"]
    for column in binary_columns:
        bank[column] = pd.to_numeric(bank[column], errors="coerce").fillna(-1).astype("int64")

    # En variables numéricas se imputa de forma conservadora con la mediana.
    # En edad se usa primero la mediana por profesión y después la mediana global.
    bank["age_missing"] = bank["age"].isna().astype(int)
    bank["age"] = pd.to_numeric(bank["age"], errors="coerce")
    age_by_job = bank.groupby("job")["age"].transform("median")
    bank["age"] = bank["age"].fillna(age_by_job).fillna(bank["age"].median())

    for column in ["cons_price_idx", "euribor3m"]:
        bank[f"{column}_missing"] = bank[column].isna().astype(int)
        bank[column] = bank[column].fillna(bank[column].median())

    bank["age_group"] = pd.cut(
        bank["age"],
        bins=[0, 25, 35, 45, 55, 65, 100],
        labels=["<=25", "26-35", "36-45", "46-55", "56-65", ">65"],
        include_lowest=True,
    )

    bank["campaign_intensity"] = pd.cut(
        bank["campaign"],
        bins=[0, 1, 3, 6, np.inf],
        labels=["1 contacto", "2-3 contactos", "4-6 contactos", ">6 contactos"],
        include_lowest=True,
    )

    return bank


def clean_customer_details(customers_raw):
    """Limpia y transforma los datos demográficos de clientes."""
    customers = customers_raw.copy()
    customers.columns = standardize_columns(customers.columns)

    unnamed_columns = [column for column in customers.columns if column.startswith("unnamed")]
    customers = customers.drop(columns=unnamed_columns, errors="ignore")

    customers = customers.rename(
        columns={
            "id": "customer_id",
            "dt_customer": "customer_since",
            "numwebvisitsmonth": "num_web_visits_month",
        }
    )


    customers["customer_since"] = pd.to_datetime(customers["customer_since"], errors="coerce")
    customers["income"] = pd.to_numeric(customers["income"], errors="coerce")
    customers["kidhome"] = pd.to_numeric(customers["kidhome"], errors="coerce").astype("Int64")
    customers["teenhome"] = pd.to_numeric(customers["teenhome"], errors="coerce").astype("Int64")
    customers["num_web_visits_month"] = pd.to_numeric(
        customers["num_web_visits_month"], errors="coerce"
    )

    customers["children_total"] = customers["kidhome"].fillna(0) + customers["teenhome"].fillna(0)
    max_customer_date = customers["customer_since"].max()
    customers["customer_tenure_days"] = (max_customer_date - customers["customer_since"]).dt.days

    customers["income_segment"] = pd.qcut(
        customers["income"],
        q=4,
        labels=["bajo", "medio_bajo", "medio_alto", "alto"],
    )

    customers["web_activity_segment"] = pd.cut(
        customers["num_web_visits_month"],
        bins=[0, 8, 16, 24, np.inf],
        labels=["baja", "media", "alta", "muy_alta"],
        include_lowest=True,
    )

    return customers


def merge_datasets(bank, customers):
    """Une el dataset de campaña con el dataset de detalle de clientes."""
    merged = bank.merge(
        customers,
        left_on="id_",
        right_on="customer_id",
        how="left",
        validate="one_to_one",
    )
    return merged


# -----------------------------------------------------------------------------
# Análisis descriptivo
# -----------------------------------------------------------------------------
def create_summary_tables(bank_raw, bank, customers, merged):
    """Crea tablas descriptivas y las guarda como CSV."""
    missing_summary = (
        bank_raw.isna()
        .sum()
        .rename("missing_values")
        .to_frame()
        .assign(missing_pct=lambda df: df["missing_values"] / len(bank_raw) * 100)
        .sort_values("missing_values", ascending=False)
        .reset_index()
        .rename(columns={"index": "column"})
    )

    numeric_columns = [
        "age",
        "duration",
        "campaign",
        "pdays",
        "previous",
        "emp_var_rate",
        "cons_price_idx",
        "cons_conf_idx",
        "euribor3m",
        "nr_employed",
        "income",
        "kidhome",
        "teenhome",
        "num_web_visits_month",
        "children_total",
        "customer_tenure_days",
    ]
    numeric_columns = [column for column in numeric_columns if column in merged.columns]

    descriptive_statistics = merged[numeric_columns].describe().T.reset_index()
    descriptive_statistics = descriptive_statistics.rename(columns={"index": "variable"})

    correlation_table = (
        merged[numeric_columns + ["y_binary"]]
        .corr(numeric_only=True)[["y_binary"]]
        .sort_values("y_binary", ascending=False)
        .reset_index()
        .rename(columns={"index": "variable", "y_binary": "correlation_with_subscription"})
    )

    tables = {
        "missing_values_summary.csv": missing_summary,
        "descriptive_statistics.csv": descriptive_statistics,
        "correlation_with_subscription.csv": correlation_table,
        "conversion_by_job.csv": rate_table(merged, "job"),
        "conversion_by_education.csv": rate_table(merged, "education"),
        "conversion_by_marital.csv": rate_table(merged, "marital"),
        "conversion_by_contact.csv": rate_table(merged, "contact"),
        "conversion_by_poutcome.csv": rate_table(merged, "poutcome"),
        "conversion_by_age_group.csv": rate_table(merged, "age_group"),
        "conversion_by_campaign_intensity.csv": rate_table(merged, "campaign_intensity"),
        "conversion_by_income_segment.csv": rate_table(merged, "income_segment"),
        "conversion_by_customer_year.csv": rate_table(merged, "customer_sheet_year"),
        "conversion_by_contact_year.csv": rate_table(merged, "contact_year"),
    }

    for filename, table in tables.items():
        save_dataframe(table, filename)

    project_overview = pd.DataFrame(
        {
            "metric": [
                "bank_rows_raw",
                "customer_rows_raw",
                "merged_rows",
                "bank_unique_ids",
                "customer_unique_ids",
                "matched_customers",
                "subscription_rate",
            ],
            "value": [
                len(bank_raw),
                len(customers),
                len(merged),
                bank["id_"].nunique(),
                customers["customer_id"].nunique(),
                merged["customer_id"].notna().sum(),
                merged["y_binary"].mean(),
            ],
        }
    )
    save_dataframe(project_overview, "project_overview.csv")

    return tables


# -----------------------------------------------------------------------------
# Visualización
# -----------------------------------------------------------------------------
def create_visualizations(merged):
    """Genera gráficos principales del EDA."""
    subscription_distribution = merged["y"].value_counts(normalize=True).sort_index() * 100
    save_bar_chart(
        subscription_distribution,
        "Distribución de suscripción del depósito",
        "% de registros",
        "01_subscription_distribution.png",
        rotation=0,
    )

    job_rates = rate_table(merged, "job").set_index("job")["conversion_rate"] * 100
    save_bar_chart(
        job_rates,
        "Tasa de conversión por profesión",
        "% de conversión",
        "02_conversion_by_job.png",
    )

    contact_rates = rate_table(merged, "contact").set_index("contact")["conversion_rate"] * 100
    save_bar_chart(
        contact_rates,
        "Tasa de conversión por canal de contacto",
        "% de conversión",
        "03_conversion_by_contact.png",
        rotation=0,
    )

    poutcome_rates = rate_table(merged, "poutcome").set_index("poutcome")["conversion_rate"] * 100
    save_bar_chart(
        poutcome_rates,
        "Tasa de conversión según resultado de campaña anterior",
        "% de conversión",
        "04_conversion_by_previous_outcome.png",
        rotation=0,
    )

    age_rates = rate_table(merged, "age_group").set_index("age_group")["conversion_rate"] * 100
    save_bar_chart(
        age_rates,
        "Tasa de conversión por grupo de edad",
        "% de conversión",
        "05_conversion_by_age_group.png",
        rotation=0,
    )

    income_rates = rate_table(merged, "income_segment").set_index("income_segment")["conversion_rate"] * 100
    save_bar_chart(
        income_rates,
        "Tasa de conversión por segmento de ingresos",
        "% de conversión",
        "06_conversion_by_income_segment.png",
        rotation=0,
    )

    # Boxplot de duración limitado al percentil 95 para que los outliers no oculten el patrón.
    duration_limit = merged["duration"].quantile(0.95)
    duration_data = [
        merged.loc[(merged["y"] == "no") & (merged["duration"] <= duration_limit), "duration"],
        merged.loc[(merged["y"] == "yes") & (merged["duration"] <= duration_limit), "duration"],
    ]
    plt.figure(figsize=(8, 6))
    plt.boxplot(duration_data, tick_labels=["no", "yes"])
    plt.title("Duración de la llamada por resultado de campaña")
    plt.ylabel("Duración en segundos")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "07_duration_by_subscription.png", dpi=150)
    plt.close()

    # Matriz de correlación de variables numéricas principales.
    corr_columns = [
        "y_binary",
        "duration",
        "previous",
        "campaign",
        "pdays",
        "emp_var_rate",
        "cons_price_idx",
        "cons_conf_idx",
        "euribor3m",
        "nr_employed",
        "income",
        "children_total",
        "num_web_visits_month",
    ]
    corr_columns = [column for column in corr_columns if column in merged.columns]
    corr = merged[corr_columns].corr(numeric_only=True)

    plt.figure(figsize=(11, 9))
    plt.imshow(corr, aspect="auto")
    plt.colorbar(label="correlación")
    plt.xticks(range(len(corr.columns)), corr.columns, rotation=90)
    plt.yticks(range(len(corr.index)), corr.index)
    plt.title("Matriz de correlación de variables numéricas")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "08_correlation_matrix.png", dpi=150)
    plt.close()


# -----------------------------------------------------------------------------
# Flujo principal
# -----------------------------------------------------------------------------
def main():
    print("Cargando datos...")
    bank_raw = load_bank_data(BANK_FILE)
    customers_raw = load_customer_details(CUSTOMER_FILE)

    print("Limpiando y transformando datasets...")
    bank_clean = clean_bank_data(bank_raw)
    customers_clean = clean_customer_details(customers_raw)
    merged = merge_datasets(bank_clean, customers_clean)

    print("Guardando datasets transformados...")
    save_dataframe(bank_clean, "bank_clean.csv")
    save_dataframe(customers_clean, "customer_details_clean.csv")
    save_dataframe(merged, "bank_customer_merged.csv")

    print("Generando tablas descriptivas...")
    create_summary_tables(bank_raw, bank_clean, customers_clean, merged)

    print("Generando visualizaciones...")
    create_visualizations(merged)

    print("Proceso completado correctamente.")
    print(f"Datos procesados: {PROCESSED_DIR}")
    print(f"Gráficos: {FIGURES_DIR}")


if __name__ == "__main__":
    main()
