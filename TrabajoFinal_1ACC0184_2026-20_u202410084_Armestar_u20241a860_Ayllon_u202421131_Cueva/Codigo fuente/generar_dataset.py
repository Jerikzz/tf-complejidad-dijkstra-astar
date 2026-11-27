import os, json
from collections import deque

# rutas: el mapa original está en Dataset/Mapa_original y el json se guarda en Dataset
aqui = os.path.dirname(os.path.abspath(__file__))
carpeta = os.path.join(aqui, "..", "Dataset")
ruta_mapa = os.path.join(carpeta, "Mapa_original", "brc000d_8_0.map")
ruta_scen = ruta_mapa + ".scen"
salida = os.path.join(carpeta, "dataset_1500.json")

if not os.path.exists(ruta_mapa) or not os.path.exists(ruta_scen):
    print("No se encontró el mapa original (brc000d_8_0.map y .scen) en Dataset/Mapa_original.")
    raise SystemExit

filas = open(ruta_mapa, newline="").read().splitlines()[4:]
cel = lambda x, y: 0 <= y < len(filas) and 0 <= x < len(filas[y]) and filas[y][x] in "01"

# BFS desde la semilla hasta juntar 1500 celdas
seed, N = (75, 193), 1500
orden, vis, cola = [seed], {seed}, deque([seed])
while cola and len(orden) < N:
    x, y = cola.popleft()
    for dx, dy in ((0,-1),(1,0),(0,1),(-1,0)):          # norte, este, sur, oeste
        v = (x+dx, y+dy)
        if cel(*v) and v not in vis:
            vis.add(v); orden.append(v); cola.append(v)
            if len(orden) == N: break

ident = {c: f"N{i+1:04d}" for i, c in enumerate(orden)}
aristas = [{"source": ident[(x,y)], "target": ident[v]} for (x,y) in orden
           for v in ((x+1,y),(x,y+1)) if v in ident]

# primeras 3 consultas del .scen que caen dentro de la muestra
cons = []
for l in open(ruta_scen).read().splitlines()[1:]:
    p = l.split("\t"); a, b = (int(p[4]), int(p[5])), (int(p[6]), int(p[7]))
    if a in ident and b in ident and a != b:
        cons.append((ident[a], ident[b]))
    if len(cons) == 3: break
cons.append(("N0001", "N1500"))                           # la Q004 del informe
k = 1
while len(cons) < 30:                                     # el resto sale de una regla fija sobre el orden del BFS
    cons.append((f"N{(k*97)%N+1:04d}", f"N{N-(k*131)%N:04d}")); k += 1

datos = {"nodos": [{"node_id": ident[c], "x": c[0], "y": c[1]} for c in orden],
         "aristas": aristas,
         "consultas": [{"query_id": f"Q{i+1:03d}", "source_node": s, "target_node": t}
                       for i, (s, t) in enumerate(cons)]}
json.dump(datos, open(salida, "w"), indent=1)
print(f"dataset_1500.json creado: {len(orden)} nodos, {len(aristas)} aristas, {len(cons)} consultas")
