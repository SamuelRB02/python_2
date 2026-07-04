# Proyecto EDA con Python: campañas de marketing bancario

## 1. Objetivo del proyecto

El objetivo de este proyecto es realizar un análisis exploratorio de datos con Python sobre campañas de marketing directo de una institución bancaria. Las campañas se realizaron mediante llamadas telefónicas y el objetivo de negocio es analizar qué perfiles o condiciones se asocian con una mayor suscripción de un depósito bancario.

El proyecto cubre los siguientes puntos:

- Carga de datos desde un archivo CSV y un archivo Excel con varias hojas.
- Limpieza y transformación de variables.
- Unión de datasets mediante identificadores de cliente.
- Análisis descriptivo de variables numéricas y categóricas.
- Visualización de patrones relevantes.
- Elaboración de conclusiones basadas en los datos.

## 2. Fuentes de datos utilizadas

Se han utilizado dos fuentes de datos:

### `bank-additional.csv`

Contiene 43.000 registros de contactos realizados dentro de campañas de marketing bancario. Incluye información del cliente, características de la llamada, variables económicas y la variable objetivo `y`, que indica si el cliente suscribió o no el depósito.

Algunas variables relevantes son:

- `age`: edad del cliente.
- `job`: profesión del cliente.
- `marital`: estado civil.
- `education`: nivel educativo.
- `duration`: duración de la última llamada en segundos.
- `campaign`: número de contactos realizados durante la campaña.
- `pdays`: días transcurridos desde un contacto anterior.
- `previous`: contactos previos antes de esta campaña.
- `poutcome`: resultado de la campaña anterior.
- `euribor3m`, `emp.var.rate`, `nr.employed`: variables económicas.
- `y`: variable objetivo, con valores `yes` o `no`.

### `customer-details.xlsx`

Contiene información adicional de clientes en tres hojas: `2012`, `2013` y `2014`. El archivo aporta variables demográficas y de comportamiento digital:

- `Income`: ingresos anuales del cliente.
- `Kidhome`: número de niños en el hogar.
- `Teenhome`: número de adolescentes en el hogar.
- `Dt_Customer`: fecha de alta del cliente.
- `NumWebVisitsMonth`: visitas mensuales a la web.
- `ID`: identificador único del cliente.

El Excel contiene 43.170 registros de clientes únicos. De ellos, 43.000 coinciden con los identificadores del dataset principal de campañas, por lo que la unión se realiza correctamente para todos los registros del CSV.

## 3. Estructura del proyecto

```text
proyecto_eda_banco/
│
├── data/
│   ├── raw/
│   │   ├── bank-additional.csv
│   │   └── customer-details.xlsx
│   │
│   └── processed/
│       ├── bank_clean.csv
│       ├── customer_details_clean.csv
│       ├── bank_customer_merged.csv
│       ├── project_overview.csv
│       ├── missing_values_summary.csv
│       ├── descriptive_statistics.csv
│       ├── correlation_with_subscription.csv
│       └── tablas de conversión por variable
│
├── reports/
│   └── figures/
│       ├── 01_subscription_distribution.png
│       ├── 02_conversion_by_job.png
│       ├── 03_conversion_by_contact.png
│       ├── 04_conversion_by_previous_outcome.png
│       ├── 05_conversion_by_age_group.png
│       ├── 06_conversion_by_income_segment.png
│       ├── 07_duration_by_subscription.png
│       └── 08_correlation_matrix.png
│
├── src/
│   └── proyecto_eda_banco.py
│
├── requirements.txt
└── README.md
```

## 4. Herramientas utilizadas

El proyecto se ha desarrollado con:

- Python.
- Pandas.
- NumPy.
- Matplotlib.
- OpenPyXL para la lectura del archivo Excel.
- Visual Studio Code como entorno de trabajo recomendado.

## 5. Cómo ejecutar el proyecto

Desde la carpeta raíz del proyecto, instalar las dependencias:

```bash
pip install -r requirements.txt
```

Después, ejecutar el script principal:

```bash
python src/proyecto_eda_banco.py
```

El script genera automáticamente los datasets transformados en `data/processed/` y los gráficos del análisis en `reports/figures/`.

## 6. Pasos realizados durante el proyecto

### 6.1. Carga de datos

Se cargó el archivo `bank-additional.csv` con Pandas y se leyó el Excel `customer-details.xlsx` cargando todas sus hojas. Cada hoja del Excel representa clientes dados de alta en un año diferente, por lo que se añadió una columna `customer_sheet_year` para conservar esta información.

### 6.2. Limpieza de columnas

Se aplicó una normalización de nombres de columnas para trabajar en formato `snake_case`. Por ejemplo:

- `emp.var.rate` pasó a `emp_var_rate`.
- `cons.price.idx` pasó a `cons_price_idx`.
- `cons.conf.idx` pasó a `cons_conf_idx`.
- `nr.employed` pasó a `nr_employed`.

También se eliminaron columnas de índice generadas por exportaciones anteriores, como `Unnamed: 0`.

### 6.3. Conversión de tipos de datos

Se detectó que algunas variables económicas estaban guardadas como texto con coma decimal. Por ejemplo, valores como `93,994` o `4,857`. Estas columnas se transformaron a tipo numérico `float`.

Las fechas del CSV venían en formato textual en español, por ejemplo `2-agosto-2019`. Se creó una función específica para convertir estos valores a tipo fecha. A partir de esta transformación se generaron dos nuevas columnas:

- `contact_year`: año de contacto.
- `contact_month`: mes de contacto.

Aunque estas variables estaban descritas en el enunciado, no venían ya creadas como columnas independientes en el CSV original. Por eso se derivaron a partir de la columna `date`.

### 6.4. Tratamiento de valores nulos

Se revisaron los valores nulos del dataset principal. Las variables con mayor número de nulos fueron:

| Variable | Nulos | Porcentaje |
|---|---:|---:|
| `euribor3m` | 9.256 | 21,53% |
| `default` | 8.981 | 20,89% |
| `age` | 5.120 | 11,91% |
| `education` | 1.807 | 4,20% |
| `loan` | 1.026 | 2,39% |
| `housing` | 1.026 | 2,39% |

Las decisiones aplicadas fueron:

- En variables categóricas (`job`, `marital`, `education`) se sustituyeron los nulos por `unknown`.
- En variables binarias (`default`, `housing`, `loan`) se utilizó el valor `-1` para diferenciar los registros desconocidos de los valores reales `0` y `1`.
- En `age` se imputó primero con la mediana por profesión y, si no era posible, con la mediana global.
- En variables económicas con nulos (`cons_price_idx`, `euribor3m`) se imputó con la mediana.
- En fechas nulas se mantuvo el valor vacío, ya que no era recomendable inventar una fecha de contacto.

### 6.5. Creación de nuevas variables

Para enriquecer el análisis se crearon varias variables derivadas:

- `y_binary`: conversión de `yes`/`no` a `1`/`0`.
- `previously_contacted`: indica si el cliente había sido contactado previamente.
- `pdays_clean`: versión de `pdays` donde el valor `999` se interpreta como ausencia de contacto previo.
- `age_group`: grupos de edad.
- `campaign_intensity`: intensidad de contactos durante la campaña.
- `children_total`: suma de niños y adolescentes en el hogar.
- `customer_tenure_days`: antigüedad del cliente dentro del dataset de clientes.
- `income_segment`: segmentación de ingresos en cuatro grupos.
- `web_activity_segment`: segmentación de visitas web mensuales.

### 6.6. Unión de datasets

La unión se realizó entre:

- `bank-additional.csv`: columna `id_`.
- `customer-details.xlsx`: columna `ID`, renombrada como `customer_id`.

El resultado fue un dataset final de 43.000 registros. Todos los registros del CSV encontraron correspondencia en el Excel, por lo que no se perdieron clientes en la unión.

### 6.7. Análisis descriptivo

Se generaron tablas descriptivas para variables numéricas, tablas de conversión por categorías y una tabla de correlaciones con la variable objetivo.

Entre las tablas generadas destacan:

- `descriptive_statistics.csv`.
- `conversion_by_job.csv`.
- `conversion_by_contact.csv`.
- `conversion_by_poutcome.csv`.
- `conversion_by_age_group.csv`.
- `conversion_by_income_segment.csv`.
- `correlation_with_subscription.csv`.

### 6.8. Visualización

Se generaron gráficos para representar los patrones más importantes:

- Distribución de la variable objetivo.
- Tasa de conversión por profesión.
- Tasa de conversión por canal de contacto.
- Tasa de conversión según resultado de campaña anterior.
- Tasa de conversión por grupo de edad.
- Tasa de conversión por segmento de ingresos.
- Distribución de duración de llamada según resultado.
- Matriz de correlación entre variables numéricas.

## 7. Principales resultados del análisis

### 7.1. La tasa general de conversión es baja

De los 43.000 contactos analizados, 4.844 terminaron en suscripción del depósito. Esto supone una tasa de conversión general del 11,27%.

Esto indica que se trata de una campaña con fuerte desbalance entre respuestas negativas y positivas. Por tanto, para el banco es importante identificar segmentos con mayor probabilidad de conversión y evitar contactos poco eficientes.

### 7.2. El resultado de campañas anteriores es una variable muy relevante

La variable `poutcome` muestra una diferencia clara:

| Resultado campaña anterior | Registros | Conversiones | Tasa de conversión |
|---|---:|---:|---:|
| `success` | 1.436 | 938 | 65,32% |
| `failure` | 4.461 | 635 | 14,23% |
| `nonexistent` | 37.103 | 3.271 | 8,82% |

Los clientes con éxito en una campaña anterior tienen una tasa de conversión muy superior a la media. Este grupo debería ser prioritario en futuras campañas, aunque su volumen sea menor.

### 7.3. El canal de contacto influye en la conversión

El canal `cellular` obtuvo una tasa de conversión del 14,74%, frente al 5,16% del canal `telephone`.

Esto sugiere que el contacto por móvil fue más efectivo que el teléfono fijo o tradicional. Desde una perspectiva de negocio, convendría priorizar los canales con mejor rendimiento, siempre teniendo en cuenta el coste operativo de cada canal.

### 7.4. Existen diferencias por profesión

Las profesiones con mayor tasa de conversión fueron:

| Profesión | Registros | Tasa de conversión |
|---|---:|---:|
| `student` | 903 | 31,34% |
| `retired` | 1.790 | 25,20% |
| `unemployed` | 1.063 | 14,39% |
| `admin.` | 10.873 | 13,01% |

Los grupos `student` y `retired` presentan tasas superiores a la media. Sin embargo, también hay que valorar el volumen de cada segmento. Por ejemplo, `admin.` tiene una tasa menor que `student`, pero aporta muchas más conversiones absolutas por su tamaño.

### 7.5. La edad muestra un patrón no lineal

Los grupos de edad con mejor rendimiento fueron:

| Grupo de edad | Registros | Tasa de conversión |
|---|---:|---:|
| `>65` | 576 | 46,01% |
| `<=25` | 1.657 | 21,67% |
| `56-65` | 2.904 | 16,29% |

Los grupos de mayor edad y los clientes más jóvenes convierten mejor que los grupos intermedios. Esto puede indicar que la propensión a contratar depósitos no depende solo de la edad de forma lineal, sino de necesidades financieras concretas asociadas a cada etapa vital.

### 7.6. Más contactos no siempre implican mejor resultado

La tasa de conversión cae cuando aumenta la intensidad de contactos durante la campaña:

| Intensidad campaña | Registros | Tasa de conversión |
|---|---:|---:|
| `1 contacto` | 18.404 | 13,02% |
| `2-3 contactos` | 16.632 | 11,26% |
| `4-6 contactos` | 5.460 | 8,42% |
| `>6 contactos` | 2.504 | 4,63% |

Esto puede interpretarse como una señal de saturación: si un cliente necesita muchos contactos, probablemente su predisposición inicial sea menor. Para optimizar recursos, conviene revisar cuántos intentos adicionales aportan valor real.

### 7.7. La duración de la llamada está muy relacionada con la conversión

La variable `duration` tiene una correlación positiva de 0,405 con la suscripción. Esto significa que las llamadas más largas tienden a estar asociadas a resultados positivos.

Aun así, esta variable debe interpretarse con cuidado. La duración de la llamada se conoce después del contacto, por lo que es útil para explicar el resultado, pero no tanto para seleccionar clientes antes de llamar.

### 7.8. Las variables económicas tienen relación con la conversión

Algunas variables económicas presentan correlaciones negativas con la suscripción:

| Variable | Correlación con suscripción |
|---|---:|
| `nr_employed` | -0,356 |
| `emp_var_rate` | -0,298 |
| `euribor3m` | -0,266 |
| `pdays` | -0,327 |

Esto apunta a que el contexto económico y la situación de campañas anteriores están relacionados con la respuesta del cliente. En el caso de `pdays`, hay que recordar que el valor `999` representa ausencia de contacto previo, por lo que se creó `pdays_clean` para facilitar la interpretación.

### 7.9. Las variables del Excel aportan menos capacidad explicativa directa

Las variables `Income`, `Kidhome`, `Teenhome` y `NumWebVisitsMonth` muestran correlaciones muy bajas con la suscripción. Por ejemplo:

| Variable | Correlación con suscripción |
|---|---:|
| `num_web_visits_month` | 0,001 |
| `kidhome` | 0,000 |
| `teenhome` | -0,001 |
| `income` | -0,005 |

Esto no significa que estas variables no tengan utilidad, pero en este análisis descriptivo no parecen explicar por sí solas la decisión de contratar el depósito. Su valor puede estar más relacionado con segmentaciones combinadas que con efectos individuales.

## 8. Conclusiones

El análisis muestra que la suscripción del depósito no depende únicamente del perfil demográfico del cliente. Los factores más relevantes parecen estar relacionados con la propia campaña, el historial previo de contacto y determinadas variables del contexto económico.

Los principales puntos a destacar son:

- La tasa global de conversión es del 11,27%, por lo que la campaña tiene una mayoría clara de respuestas negativas.
- Los clientes con éxito en campañas anteriores son el segmento con mayor probabilidad de conversión.
- El canal `cellular` funciona mejor que `telephone`.
- Los perfiles `student` y `retired` muestran tasas de conversión elevadas.
- El exceso de contactos durante una misma campaña se asocia con menor conversión.
- Las variables demográficas del Excel, por separado, no muestran una relación fuerte con la suscripción.

Desde el punto de vista analítico, el proyecto permite transformar datos brutos en información accionable. La parte más importante no es solo limpiar el dato, sino convertirlo en criterios de decisión: qué clientes priorizar, qué canales utilizar y qué señales pueden anticipar una mayor probabilidad de contratación.

Como siguiente paso, se podría construir un modelo predictivo de clasificación para estimar la probabilidad de suscripción antes de realizar el contacto. Para ello sería importante tratar el desbalance de clases y evitar utilizar variables como `duration` si el objetivo es predecir antes de llamar.
