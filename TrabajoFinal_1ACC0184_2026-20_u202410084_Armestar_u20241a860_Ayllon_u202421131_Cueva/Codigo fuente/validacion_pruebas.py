import sys, os, csv
from nucleo import *

RUTA_MAPA = os.path.join(AQUI, "..", "Dataset", "Mapa_original", "brc000d_8_0.map")

# compara el json con el mapa original (si el archivo .map está en la carpeta)
def validar_contra_mapa(datos, pos):
    ruta = RUTA_MAPA
    if not os.path.exists(ruta): return None
    filas = open(ruta, newline="").read().splitlines()[4:]
    libre = lambda x, y: 0 <= y < len(filas) and 0 <= x < len(filas[y]) and filas[y][x] in "01"
    celdas = set(pos.values())
    esperadas = {frozenset((a, b)) for (x, y) in celdas for a, b in (((x, y), (x+1, y)), ((x, y), (x, y+1))) if b in celdas}
    dadas = {frozenset((pos[g(a, "u")], pos[g(a, "v")])) for a in g(datos, "aristas")}
    return {
        "todos los nodos son celdas transitables del mapa original": all(libre(x, y) for x, y in celdas),
        "N0001 es la semilla (75, 193)": pos.get("N0001") == (75, 193),
        "las aristas son exactamente las vecindades del mapa": esperadas == dadas,
    }

def validar_dataset(datos, ady, pos):
    n = len(pos); e = sum(len(l) for l in ady.values())//2
    aristas = g(datos, "aristas")
    pares = {frozenset((g(a,"u"), g(a,"v"))) for a in aristas}
    checks = {
        "1500 nodos": n == 1500,
        "2893 aristas": e == 2893,
        "sin aristas duplicadas": len(pares) == len(aristas),
        "sin lazos": all(len(p) == 2 for p in pares),
        "extremos existen": all(x in pos for p in pares for x in p),
        "1 componente conexo": componentes(ady) == 1,
        "aristas cardinales (dist. Manhattan = 1)":
            all(manhattan(*tuple(p), pos) == 1 for p in pares),
        "30 consultas": len(g(datos, "consultas")) == 30,
    }
    t = next(iter(pos))  # heurística consistente: |h(u)-h(v)| <= 1 en cada arista
    checks["heurística consistente"] = all(
        abs(manhattan(a, t, pos)-manhattan(b, t, pos)) <= 1 for a, b in map(tuple, pares))
    return checks

def main(ruta_json):
    aviso = aviso_si_falta(ruta_json)
    if aviso:                                  # sin dataset no se valida nada ni se crea el csv
        print(aviso); return
    datos = cargar_json(ruta_json)
    ady, pos = armar_grafo(datos)
    print("== Validación del dataset ==")
    for k, ok in validar_dataset(datos, ady, pos).items():
        print(f"[{'OK' if ok else 'FALLA'}] {k}")
    extra = validar_contra_mapa(datos, pos)
    print("\n== Validación contra el mapa original ==")
    if extra is None: print("(no se encontró brc000d_8_0.map, se omite)")
    else:
        for k, ok in extra.items(): print(f"[{'OK' if ok else 'FALLA'}] {k}")
    print("\n== Validación de entradas ==")
    for bad in ("N9999", ""):
        print(f"[{'OK' if validar_nodos(pos, bad, 'N0001') else 'FALLA'}] origen {bad!r} rechazado")
    filas, fallas = [], 0
    for qid, s, t in consultas(datos):
        r = ejecutar_consulta(ady, pos, s, t)
        fallas += not r["ok"]
        filas.append([qid, s, t, r["costo_d"], r["costo_a"], r["exp_d"], r["exp_a"],
                      round(r["reduccion"], 2), round(r["ms_d"], 3), round(r["ms_a"], 3),
                      round(r["kib_d"], 1), round(r["kib_a"], 1), "OK" if r["ok"] else "FALLA"])
    enc = ["consulta","origen","destino","costo_dijkstra","costo_astar","explorados_dijkstra",
           "explorados_astar","reduccion_%","ms_dijkstra","ms_astar","KiB_dijkstra","KiB_astar","validacion"]
    ruta_csv = os.path.join(AQUI, "resultados_30_consultas.csv")
    try:
        with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(enc); w.writerows(filas)
    except PermissionError:                    # pasa si el csv está abierto en Excel
        print("No se pudo guardar el CSV porque está abierto en otro programa (¿Excel?). Ciérralo y vuelve a ejecutar.")
        return
    n = len(filas); prom = lambda i: sum(r[i] for r in filas)/n
    print(f"\n== Resultados ({n} consultas) ==")
    print(f"Consultas con costos iguales y rutas válidas: {n-fallas}/{n}")
    print(f"Prom. nodos explorados  Dijkstra {prom(5):.1f} | A* {prom(6):.1f} | reducción media {prom(7):.1f}%")
    print(f"Prom. tiempo (ms)       Dijkstra {prom(8):.3f} | A* {prom(9):.3f}")
    print(f"Prom. memoria pico KiB  Dijkstra {prom(10):.1f} | A* {prom(11):.1f}")
    print("CSV guardado en:", os.path.abspath(ruta_csv))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else RUTA_DATASET)
