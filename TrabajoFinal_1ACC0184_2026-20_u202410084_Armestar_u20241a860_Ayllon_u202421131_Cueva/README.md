# Comparador de rutas para NPC: Dijkstra vs A*

Trabajo final de Complejidad Algorítmica (1ACC0184, 2026-20), Caso 10.
Compara Dijkstra y A* (heurística Manhattan) sobre un subgrafo de 1500 nodos del mapa brc000d_8_0 del repositorio Guards.

## Carpetas
- `Dataset/`: `dataset_1500.json`, su versión en Excel y el mapa original (`Mapa_original/`).
- `Codigo fuente/`: el código en Python.

## Cómo se usa (desde la carpeta `Codigo fuente`)
1. `python generar_dataset.py` crea `dataset_1500.json` a partir del mapa original.
2. `python validacion_pruebas.py` valida el dataset, corre las 30 consultas y guarda `resultados_30_consultas.csv`.
3. `python app_gui.py` abre la interfaz.

Solo hace falta Python 3 (Tkinter viene incluido en Windows).
