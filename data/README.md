# Insumos empíricos

La instantánea de investigación consta de archivos en `data/raw/`. La copia privada los conserva intactos; la copia candidata a GitHub público no los incluye.

## Si tienes acceso legítimo a la instantánea original

Copia recursivamente `data/raw/` desde tu copia privada. No añadas esos archivos a Git. Verifica su identidad exacta ejecutando, desde la raíz:

```bash
python -m biocomercio.verify_snapshot
```

El manifiesto contiene rutas y huellas SHA-256; permite comprobar la identidad de los bytes guardados, no autenticar por sí solo la información publicada por las fuentes.

## Si necesitas reconstruir una nueva instantánea

- Las URL de las consultas de UN Comtrade, el catálogo de socios y el cuadro G9 se encuentran en `snapshot_manifest.csv`. Respeta las condiciones y límites de cada proveedor. Usa la API/documentación oficial, no raspar el sitio.
- Cada respuesta JSON se conserva en la ruta indicada. Adjunta su archivo `.meta.json` (campo `url`, `retrieved_at_utc`, `sha256`, `size_bytes`, `http_status`; G9 usa URL, hash y fecha). `data/selections_template.json` documenta las selecciones históricas. Copiar a `data/raw/selections.json` únicamente después de verificar los conteos y que todas las respuestas estén completas. En caso de respuestas con 500 filas, dividir socios sin solapamiento; revisar la cobertura mediante el catálogo.
- Los cuatro CSV de evidencia documental requieren transcribir los datos de las fuentes indicadas en `docs/FUENTES.md` con sus definiciones, alcances y ventanas. Los encabezados requeridos se describen en `data/esquemas_documentales.md`. La cita no autoriza a compartir registros originales.
- Una consulta nueva puede devolver revisiones y cambiar el hash o los conteos; no renombres archivos ni sustituyas hashes para hacerla pasar como la instantánea histórica. Registra una versión nueva, actualiza selecciones y metadatos verificables, y recalcula resultados. No se ha reconsultado la totalidad de Comtrade durante esta auditoría.

Para comprobar la implementación sin obtener datos reales, usa `Demo.ipynb` (distribución pública).
