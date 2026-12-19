# Correspondencia con el ensayo del 22 de noviembre de 2026

La numeración corresponde al manuscrito de investigación original. El repositorio distribuye únicamente la implementación computacional; el manuscrito no está incluido. Las salidas se regeneran al ejecutar el análisis con datos autorizados.

| Sección / salida del ensayo | Archivo regenerado o función |
|---|---|
| Ecuaciones (2)–(7), entrada y adopción | `biocomercio/model.py`; `outputs/tables/theoretical_examples.json` |
| Fig. 1, elección condicional | `outputs/figures/fig01_optimo_bienestar.png` |
| Fig. 2, umbral | `outputs/figures/fig02_umbral.png` |
| Tabla 1, bienestar parcial | `theoretical_examples.json`: subsidy y real_saving |
| Fig. 3, trayectoria anual de destinos y HHI | `outputs/figures/fig03_grado_hhi.png` (corregida: antes era comparación por producto) |
| Fig. 4, contraejemplos | `outputs/figures/fig04_contraejemplos.png` |
| Fig. 5, información | `outputs/figures/fig05_informacion.png` |
| Fig. 6, China en la canasta | `outputs/figures/fig06_china.png` |
| Fig. 7, índices de peso y US$/kg de colorantes | `outputs/figures/fig07_colorantes.png` |
| Tabla 2, canasta anual | `outputs/tables/core_metrics.csv` |
| Tabla 3, colorantes 2020–24 | `outputs/tables/quantity_growth.csv` (scope china / other) |
| Tabla 4, signos opuestos | `outputs/tables/sign_summary.csv` (delta = 0; e = 0, .01, .05) |
| Tabla 5, códigos | `biocomercio/config.py` |
| Tablas 6–7, brechas con SUNAT | `outputs/tables/controls.csv` |
| Tabla 8, comparaciones por producto | `outputs/tables/product_metrics.csv`; figura adicional `fig_productos_grado_hhi.png` |
| Tabla 9, exclusiones | `outputs/tables/exclusions.csv` |
| Tabla 10, umbrales | `outputs/tables/threshold_sensitivity.csv` |
| Tabla 11, márgenes y balance | `outputs/tables/growth.json`, `data/processed/coverage.csv` |
| Tabla 12, fuentes | inventario documental local; `docs/FUENTES.md` |
| Tablas 13–14, composición/geografía | `outputs/tables/shapley_components.csv`, `shapley_scenarios.csv` |
| Tablas 15–17, peso, valor y crecimiento | `outputs/tables/quantities.csv`, `quantity_growth.csv` |
| Tabla 18, cohorte persistente | `outputs/tables/cohort.json`, `cohort_destinations.csv` |
| Tabla 19, aportes por producto | `outputs/tables/china_contributions.csv` |
| Tabla 20, mecanismos | `biocomercio/model.py`; hipótesis, no estimación causal |
| Tabla K1 y Figura K1 (contraste espejo) | `outputs/tables/evidence_levels.csv`, `evidence_changes.csv`, `outputs/latex/tablas/tabla_K1.tex`, `outputs/figures/fig08_contraste_china.png` |
| Tabla M1, perfiles de mercado | `outputs/tables/evidence_markets.csv`, `outputs/latex/tablas/tabla_M1.tex` |
| Apéndices J–M | `outputs/tables/evidence_*.csv`; `evidence_summary.json`; fuentes y localizadores |
| Cotejo independiente | `biocomercio/audit.py`, últimas celdas de `Biocomercio.ipynb` |

Los nombres de la figura 2 y 5 se alinearon con el ensayo. Al regenerar, eliminar la antigua carpeta `outputs/` para evitar confundir archivos antiguos con los corregidos. Los CSV exportan magnitudes completas; el redondeo de presentación se hace después de calcular.

No están en la instantánea subida los diez notebooks, el script histórico, el primer archivo truncado de carmín 2024 ni el TeX del ensayo mencionados en el apéndice C. No se debe afirmar que se distribuyen.
