import os, json, heapq, time, tracemalloc
from collections import defaultdict

CLAVES = {  # por si el json usa otros nombres de campo
    "nodos": ["nodos", "nodes"], "aristas": ["aristas", "edges"],
    "consultas": ["consultas", "queries"],
    "id": ["node_id", "id"], "x": ["x"], "y": ["y"],
    "u": ["source", "u", "origen", "from"], "v": ["target", "v", "destino", "to"],
    "qid": ["query_id", "id"], "qs": ["source_node", "origen", "source"],
    "qt": ["target_node", "destino", "target"],
}
def g(d, k):
    for n in CLAVES[k]:
        if n in d: return d[n]
    raise KeyError(f"Falta el campo {k}: {list(d)}")

# el json vive en Dataset, al lado de la carpeta del código
AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_DATASET = os.path.join(AQUI, "..", "Dataset", "dataset_1500.json")

# devuelve un aviso si el json todavía no se creó
def aviso_si_falta(ruta):
    if os.path.exists(ruta): return None
    return "No se encontró dataset_1500.json. Primero hay que generarlo ejecutando generar_dataset.py."

def cargar_json(ruta):
    return json.load(open(ruta, encoding="utf-8"))

def armar_grafo(datos):
    # arma la lista de adyacencia y guarda la posición de cada nodo
    ady, pos = defaultdict(list), {}
    for n in g(datos, "nodos"):
        pos[g(n, "id")] = (g(n, "x"), g(n, "y")); ady[g(n, "id")]
    for a in g(datos, "aristas"):
        u, v = g(a, "u"), g(a, "v")
        ady[u].append(v); ady[v].append(u)
    return ady, pos

def consultas(datos):
    return [(g(q, "qid"), g(q, "qs"), g(q, "qt")) for q in g(datos, "consultas")]

def manhattan(a, b, pos):
    return abs(pos[a][0]-pos[b][0]) + abs(pos[a][1]-pos[b][1])

def formar_ruta(padre, destino):
    r = []
    while destino is not None:
        r.append(destino); destino = padre[destino]
    return r[::-1]

def dijkstra(ady, ini, fin):
    # devuelve costo, ruta, cantidad de nodos explorados y cuáles fueron
    dist, padre, vis = {ini: 0}, {ini: None}, set()
    cola = [(0, ini)]
    while cola:
        d, u = heapq.heappop(cola)
        if u in vis: continue
        vis.add(u)
        if u == fin: return d, formar_ruta(padre, fin), len(vis), vis
        for v in ady[u]:
            if d+1 < dist.get(v, float("inf")):
                dist[v], padre[v] = d+1, u
                heapq.heappush(cola, (d+1, v))
    return float("inf"), [], len(vis), vis

def astar(ady, pos, ini, fin):
    # devuelve costo, ruta, cantidad de nodos explorados y cuáles fueron
    dist, padre, vis = {ini: 0}, {ini: None}, set()
    h0 = manhattan(ini, fin, pos)
    cola = [(h0, h0, 0, ini)]
    while cola:
        _, _, gc, u = heapq.heappop(cola)
        if u in vis: continue
        vis.add(u)
        if u == fin: return gc, formar_ruta(padre, fin), len(vis), vis
        for v in ady[u]:
            if gc+1 < dist.get(v, float("inf")):
                dist[v], padre[v] = gc+1, u
                h = manhattan(v, fin, pos)
                heapq.heappush(cola, (gc+1+h, h, gc+1, v))
    return float("inf"), [], len(vis), vis

def medir(fn, *args):
    # corre la función y mide el tiempo (ms) y la memoria pico (KiB)
    tracemalloc.start(); t0 = time.perf_counter()
    r = fn(*args)
    ms = (time.perf_counter()-t0)*1000
    _, pico = tracemalloc.get_traced_memory(); tracemalloc.stop()
    return r, ms, pico/1024

def componentes(ady):
    vis, c = set(), 0
    for s in ady:
        if s in vis: continue
        c += 1; pila = [s]; vis.add(s)
        while pila:
            u = pila.pop()
            for v in ady[u]:
                if v not in vis: vis.add(v); pila.append(v)
    return c

def ejecutar_consulta(ady, pos, s, t):
    # corre Dijkstra y A* con el mismo origen y destino y junta los resultados
    (cd, rd, ed, vd), td, md = medir(dijkstra, ady, s, t)
    (ca, ra, ea, va), ta, ma = medir(astar, ady, pos, s, t)
    ok = cd == ca and ruta_valida(ady, rd, s, t, cd) and ruta_valida(ady, ra, s, t, ca)
    return {"costo_d": cd, "costo_a": ca, "exp_d": ed, "exp_a": ea,
            "ms_d": td, "ms_a": ta, "kib_d": md, "kib_a": ma,
            "ruta": ra, "vis_d": vd, "vis_a": va, "ok": ok,
            "reduccion": 100*(ed-ea)/ed if ed else 0.0}

def ruta_valida(ady, ruta, ini, fin, costo):
    return (bool(ruta) and ruta[0] == ini and ruta[-1] == fin and len(ruta)-1 == costo
            and all(b in ady[a] for a, b in zip(ruta, ruta[1:])))

def validar_nodos(pos, s, t):
    # devuelve None si están bien o el mensaje de error
    s, t = (s or "").strip().upper(), (t or "").strip().upper()
    if not s or not t: return "Ingrese un nodo de origen y uno de destino."
    for n in (s, t):
        if n not in pos: return f"El nodo {n} no pertenece al grafo (válidos: N0001–N1500)."
    return None
