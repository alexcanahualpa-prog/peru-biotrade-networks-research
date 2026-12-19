# Esquemas de los insumos documentales

Se sitúan bajo `data/raw/evidencia_empirica/`. Las filas son transcripciones documentales sujetas a sus respectivos derechos; no son datos de empresa-destino integrados al panel.

## actividad_empresarial.csv

- `source_id`
- `fila`
- `unidad`
- `2017`
- `2018`
- `2019`
- `2020`
- `2021`
- `2022`
- `2023`
- `2024`
- `2025`

## fuentes.csv

- `source_id`
- `referencia`
- `tipo`
- `url`
- `localizador`
- `alcance`

## indicadores_documentales.csv

- `fact_id`
- `indicador`
- `periodo`
- `ambito`
- `unidad`
- `valor`
- `source_id`
- `localizador`

## wits_china_hs320300.csv

- `year`
- `reporter`
- `hs6`
- `partner`
- `value_thousand_usd`
- `quantity_kg`
- `source_id`

Conservar HS6 como texto. El valor WITS se expresa en miles de USD y la cantidad en kg. En actividad empresarial, cada fila corresponde a una entidad observada dentro de una fuente; dejar vacíos los años fuera de su cobertura, no dentro. Los indicadores deben incluir sus identificadores, fuentes, localizadores, unidades y períodos.
