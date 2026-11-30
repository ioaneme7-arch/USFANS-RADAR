# USFANS RADAR

Agregador independiente de catálogos y hojas públicas de productos relacionados con USFans. No incluye Telegram.

## Fuentes incorporadas
- USFans Fashion Spreadsheet: https://usfansfashion.com/spreadsheet
- USFans Fashion Best Selling: https://usfansfashion.com/
- USFans Sheetz: https://usfanssheetz.com/es/products
- USFans Spreadsheet public sample dataset: https://usfansspreadsheet.net/data/finds-dataset.json

Las fuentes son independientes y no todas están operadas por USFans. Cada producto conserva su fuente y enlace original. Se deduplican por URL de producto. Los precios pueden ser orientativos y deben confirmarse en la ficha original.

## Límites de acceso y uso
- Solo se consultan páginas públicas.
- El dataset de usfansspreadsheet.net declara que el uso masivo más allá del JSON publicado no está autorizado; USFANS RADAR importa únicamente los `sample_skus` que ese JSON publica expresamente.
- Las páginas con paginación dinámica o acceso bloqueado pueden no exponer todos sus resultados al importador. La cifra total del sitio de origen no equivale al número de productos importados.
- No se accede a grupos privados ni se incorporan canales de Telegram.
- Ventas y valoraciones solo se muestran si la fuente las publica explícitamente. No se inventan rankings.

## Actualización
GitHub Actions ejecuta `scraper.py` cada cinco minutos y guarda el catálogo unificado en `data/products.json`. GitHub puede retrasar los horarios programados. Se puede revisar el resultado en la pestaña Actions.

## Histórico mensual
Al comenzar cada mes, `archive_month.py` archiva el catálogo anterior en `data/monthly/YYYY-MM.json`. Los rankings mensuales solo se completan si existen métricas mensuales explícitas; el archivo conserva también la lista de productos que aparecían en el catálogo.

## Publicación
https://ioaneme7-arch.github.io/USFANS-RADAR/

USFANS RADAR es un proyecto independiente y no está afiliado a USFans.
