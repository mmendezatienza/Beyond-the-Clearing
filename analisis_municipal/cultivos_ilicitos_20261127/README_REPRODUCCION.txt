CURIOSITY RUN: DESMONTE Y CULTIVOS ILICITOS
Inicio: 2026-11-27. Cierre: 2026-11-28.

Esta carpeta es independiente del manuscrito. No se modificaron el documento,
la bibliografia, las figuras del paper ni su paquete de replicacion anterior.
final_validation.json verifica seis hashes registrados al inicio.

LEER PRIMERO
RESUMEN_RESULTADOS_ES.txt: interpretacion sustantiva, medicion, modelos y fuentes.
RESULTADOS_PRINCIPALES.csv: ocho contrastes principales de la fuente original.
figures/: cuatro figuras cientificas, en PNG y PDF.
all_target_contrasts.csv: inventario completo de contrastes exploratorios.
model_family_registry.csv: familias e indicadores de multiplicidad.

RESULTADO GENERAL
No hay una asociacion positiva estable entre desmonte previo y hectareas
registradas de erradicacion. Una senal inversa y algunas interacciones regionales
tienen significacion nominal en ciertas especificaciones; no se interpretan
como confirmacion del mecanismo y se conservan en el registro.

COMO REESTIMAR SIN DESCARGAS
Usar Python 3.12 con numpy, pandas, scipy, matplotlib, statsmodels y threadpoolctl.
Las versiones exactas estan en final_validation.json.
Ejecutar desde esta carpeta:
  python replicate_estimates.py
  python replicate_estimates.py --all
El segundo comando incluye la exploracion inicial de la fuente depurada.
Los scripts escriben solo dentro de esta carpeta. No sobreescriben el paper.

INSUMOS CONGELADOS PARA ESTIMACION
analysis_panel.csv.gz: panel forestal, poblacion, siembra legal y mortalidad,
  con la primera version de registros de operativos.
sedena_independent_grid.csv.gz: montos del Excel original reconstruidos por
  municipio y ano; conserva el universo y codifica cero como ninguna accion
  municipal localizada en el registro, nunca como ausencia comprobada de siembra.
crop_land_transitions_union_2010_2022.csv.gz: transiciones MapBiomas para 885
  municipios, 2010-2022. Este soporte cubre las unidades con resultado positivo
  de los PPML municipales; no es una muestra para calcular incidencia nacional.

AUDITORIA DE FUENTES
fuentes/antidrog_1990-2022_062023.csv: CSV publicado por MUCD.
fuentes/Respuestas_autoridades.zip y sedena_original_2023.xlsx: respuesta oficial.
sedena_independent_geocoding.csv.gz: cada registro original, asignacion y metodo.
sedena_unresolved_names.csv: nombres sin asignacion; nunca se imputan a un municipio.
source_reconciliation_by_year.csv: filas y hectareas originales ausentes del CSV.
official_curated_monthly_reconciliation.csv.gz: conciliacion mensual completa.
No se conoce el paso exacto de integracion responsable de las diferencias.
No se reasignan registros ambiguos a partir del resultado econometrico.
Los anos posteriores a 2022 quedan faltantes en variables de operativos.

Las respuestas MapBiomas nuevas estan en fuentes/mapbiomas_transitions/.
Parte de las respuestas 2018-2022 se reutiliza, sin escribir, desde
../segunda_fase/fuentes/mapbiomas_transiciones/. Los archivos procesados
permiten reestimar sin consultar estos caches ni la red.
Para reconstruir esta union desde el cache, descargar_mapbiomas no es necesario:
  python merge_transition_downloads.py
Las variaciones de area municipal publicadas son menores de 7e-11 en terminos
relativos; se normalizan por la mediana del municipio. Respuestas crudas intactas.

PARA RECONSTRUIR DESDE LOS INSUMOS DEL PROYECTO
Los scripts prepare_drugs.py, prepare_panel.py y extract_crop_nonfire.py usan
los insumos auditados de fases anteriores, cuyos paths relativos aparecen en
su codigo. extract_crop_nonfire.py necesita rasterio y el entorno GIS del proyecto.
read_documentation.py e inspect_primary_documents.py necesitan pypdf y openpyxl.
La reconstruccion oficial usa prepare_official_crop_check.py despues de extraer
los registros originales con diagnose_raw_aggregation.py.
No se incluyen copias de grandes rasters previos en un paquete nuevo.

ALCANCE E INFERENCIA
No es un diseno preregistrado. analysis_plan.json precede los modelos nuevos,
con conocimiento de resultados previos del proyecto. measurement_decisions.json
y adaptive_followups.json distinguen decisiones de medicion y seguimientos.
La reconciliacion del Excel original se inicio despues de detectar discrepancias
de montos, antes de ver sus coeficientes. No se escogio una fuente por su p.

Los efectos se expresan como asociaciones condicionales, no causalidad.
El resultado observado depende de cultivo y esfuerzo de deteccion/erradicacion.
No hay identificacion de parcelas por cultivo ni atribucion a carteles.
Los perfiles alrededor de primera deteccion no identifican inicio de siembra.
Las pruebas de signo de puntuaciones por estado no son asignacion aleatoria
de tratamientos. Los intervalos convencionales agrupados pueden diferir de
sus p cuando pocos estados concentran la informacion.

NUMEROS Y AJUSTES QUE NO SE DEBEN INTERPRETAR COMO RESULTADOS
fractional_engine_validation.json contrasta el estimador con GLM/WLS densos.
Los primeros intentos con tolerancias de absorcion inadecuadas se conservaron
como registros numericos; sus fallos fueron corregidos antes de aceptar modelos.
aggregate_initial_numerical_failures.json contiene esos fallos iniciales.
crop_model_failures.json conserva un comparador de cocaina con tendencias
que no convergio. official_additional_failures.json conserva un PPML espacial
de marihuana con tendencias que tampoco convergio. Sus coeficientes no entran
en las tablas de resultados ni se interpretan como efectos nulos.
Todos los ajustes aceptados tienen momentos normalizados menores de 2e-6.

FUENTES
https://datosabiertosdrogas.mucd.org.mx/QueEs
https://datosabiertosdrogas.mucd.org.mx/descarga
https://www.mucd.org.mx/wp-content/uploads/2023/06/Respuestas_autoridades.zip
https://mexico.mapbiomas.org/
https://www.unodc.org/lpomex/uploads/documents/Publicaciones/Drogas/MEXICO_Monitoreo_de_plantios_de_amapola_2022-2023_y_2023-2024.pdf
https://pmc.ncbi.nlm.nih.gov/articles/PMC9938696/
https://nube.agricultura.gob.mx/datosAbiertos/Agricola.php
