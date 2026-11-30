# USFANS RADAR

Panel web independiente para explorar productos del catálogo público de USFans Fashion.

## Funciones
- Búsqueda por nombre y filtros por categoría.
- Orden por destacados, precio y nombre.
- Precios de referencia en USD y enlace a la ficha original.
- Diseño adaptable a móvil y escritorio, negro y rojo.
- Actualización automática programada cada cinco minutos mediante GitHub Actions.

## Publicación
En GitHub: **Settings → Pages → Build and deployment → Deploy from a branch**. Selecciona la rama `main` y la carpeta `/(root)`, y guarda. La web se publicará en:
https://ioaneme7-arch.github.io/USFANS-RADAR/

## Actualización del catálogo
El flujo `.github/workflows/update-catalog.yml` ejecuta `scraper.py` cada dos horas (minuto 17 UTC) y guarda los cambios en `data/products.json`. También se puede ejecutar manualmente desde la pestaña Actions.

## Límites de los datos
La fuente utilizada es el catálogo público de **USFans Fashion** (`https://usfansfashion.com/`), que es un directorio independiente. No se ha verificado una API oficial de USFans para ventas y valoraciones globales. El importador solo guarda ventas o puntuaciones si aparecen explícitamente en la página; nunca las inventa. El HTML de origen puede cambiar y requerir ajustes, por lo que la ejecución automática debe revisarse en Actions.

USFANS RADAR no está afiliado a USFans.
