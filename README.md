# USFANS RADAR

Panel web independiente para explorar productos del catálogo público de USFans Fashion.

## Funciones
- Búsqueda por nombre y filtros por categoría.
- Orden por destacados, precio y nombre.
- Imágenes y enlaces a las fichas originales.
- Histórico mensual con archivo del catálogo de cada mes.
- Secciones de más vendidos y mejor valorados del mes, solo cuando la fuente publica métricas específicas de ese mes.
- Actualización automática programada cada cinco minutos mediante GitHub Actions.

## Publicación
GitHub Pages sirve la web desde la rama `main` y la carpeta raíz:
https://ioaneme7-arch.github.io/USFANS-RADAR/

## Actualización y archivo mensual
El flujo `.github/workflows/update-catalog.yml` ejecuta `scraper.py` cada cinco minutos. Al comenzar un mes nuevo, ejecuta primero `archive_month.py` para archivar el catálogo del mes anterior en `data/monthly/YYYY-MM.json`; el índice de meses está en `data/monthly/index.json`.

## Limitaciones importantes de los rankings
La fuente utilizada es el catálogo público de **USFans Fashion** (`https://usfansfashion.com/`). No se ha verificado una API oficial que publique ventas o valoraciones desglosadas por mes. Por tanto:
- El histórico conserva una captura mensual de los productos visibles.
- Los rankings mensuales solo se rellenan si la fuente muestra expresamente ventas o valoraciones de ese mes.
- No se utilizan ventas acumuladas ni valoraciones globales como si fueran datos mensuales.
- El archivo de noviembre de 2026 es una captura inicial del catálogo del 30/11/2026; no permite reconstruir las ventas ni las valoraciones de todo noviembre.

GitHub Actions puede retrasar ejecuciones programadas y la estructura de la web de origen puede cambiar. Conviene revisar la pestaña **Actions** para comprobar que las actualizaciones terminan correctamente.

USFANS RADAR es un proyecto independiente y no está afiliado a USFans.
