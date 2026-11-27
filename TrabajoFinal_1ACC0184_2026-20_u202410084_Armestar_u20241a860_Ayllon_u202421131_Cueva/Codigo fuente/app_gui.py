import sys, os, csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from nucleo import *

AZUL, NARANJA, VERDE, ROJO, OSCURO = "#9fc0ea", "#f2b985", "#1b7a34", "#c0281c", "#14213d"

class App(tk.Tk):
    def __init__(self, ruta):
        super().__init__()
        self.title("Comparador de rutas para NPC: Dijkstra vs A*")
        self.geometry("1280x740"); self.configure(bg="#eef2f7")
        self.datos = cargar_json(ruta)
        self.ady, self.pos = armar_grafo(self.datos)
        self.cons = consultas(self.datos)
        self.nombre = os.path.basename(ruta)
        xs = [p[0] for p in self.pos.values()]; ys = [p[1] for p in self.pos.values()]
        self.x0, self.y0, self.w, self.h = min(xs), min(ys), max(xs)-min(xs)+1, max(ys)-min(ys)+1
        self.lote = []
        self._construir()
        self.canvas.bind("<Configure>", lambda e: self._dibujar())
        self.resultado = None
        self._elegir_predefinida()

    # armado de la ventana
    def _tarjeta(self, col, titulo, fila=0):
        f = tk.Frame(self, bg="white", highlightbackground="#c9d2de", highlightthickness=1, padx=12, pady=10)
        f.grid(row=fila, column=col, sticky="nsew", padx=8, pady=8)
        tk.Label(f, text=titulo, bg="white", font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 8))
        return f

    def _construir(self):
        self.columnconfigure(0, weight=0, minsize=330); self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=0, minsize=380); self.rowconfigure(1, weight=1)
        tk.Label(self, text="Comparador de rutas para NPC: Dijkstra vs A*", bg="#eef2f7",
                 font=("Arial", 18, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(10, 0))
        tk.Label(self, text="Mapa brc000d_8_0 · Caso 10", bg="#eef2f7", fg="#555").grid(
            row=0, column=2, sticky="e", padx=14)
        izq = tk.Frame(self, bg="#eef2f7"); izq.grid(row=1, column=0, sticky="nsew")
        # panel de carga
        c = tk.Frame(izq, bg="white", highlightbackground="#c9d2de", highlightthickness=1, padx=12, pady=10)
        c.pack(fill="x", padx=8, pady=8)
        tk.Label(c, text="1. Panel de carga", bg="white", font=("Arial", 13, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        e = sum(len(v) for v in self.ady.values())//2
        filas = [(self.nombre, "Cargado"), ("Nodos", f"{len(self.pos):,}".replace(",", " ")),
                 ("Aristas", f"{e:,}".replace(",", " ")), ("Componentes conexos", componentes(self.ady)),
                 ("Consultas", len(self.cons)),
                 ("Nodos no resueltos", sum(1 for q in self.cons if q[1] not in self.pos or q[2] not in self.pos))]
        for i, (a, b) in enumerate(filas, 1):
            tk.Label(c, text=a, bg="white").grid(row=i, column=0, sticky="w", pady=2)
            tk.Label(c, text=str(b), bg="white", fg=VERDE if b == "Cargado" else "black",
                     font=("Arial", 10, "bold" if b == "Cargado" else "normal")).grid(row=i, column=1, sticky="e", padx=(40, 0))
        c.columnconfigure(1, weight=1)
        # panel de consulta
        q = tk.Frame(izq, bg="white", highlightbackground="#c9d2de", highlightthickness=1, padx=12, pady=10)
        q.pack(fill="both", expand=True, padx=8, pady=8)
        tk.Label(q, text="2. Panel de consulta", bg="white", font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 6))
        tk.Label(q, text="Consulta predefinida", bg="white", fg="#555").pack(anchor="w")
        self.combo = ttk.Combobox(q, state="readonly",
                                  values=[f"{a} · {b} → {t}" for a, b, t in self.cons])
        self.combo.pack(fill="x", pady=(0, 6)); self.combo.current(min(3, len(self.cons)-1))
        self.combo.bind("<<ComboboxSelected>>", lambda e: self._elegir_predefinida())
        tk.Label(q, text="Origen (manual)", bg="white", fg="#555").pack(anchor="w")
        self.e_s = ttk.Entry(q); self.e_s.pack(fill="x", pady=(0, 6))
        tk.Label(q, text="Destino (manual)", bg="white", fg="#555").pack(anchor="w")
        self.e_t = ttk.Entry(q); self.e_t.pack(fill="x", pady=(0, 8))
        fb = tk.Frame(q, bg="white"); fb.pack(fill="x")
        tk.Button(fb, text="Ejecutar", bg="#1f4e8c", fg="white", font=("Arial", 11, "bold"),
                  command=self.ejecutar).pack(side="left", expand=True, fill="x", padx=(0, 4), ipady=4)
        tk.Button(fb, text="Lote de 30", font=("Arial", 11), command=self.ejecutar_lote).pack(
            side="left", expand=True, fill="x", padx=(4, 0), ipady=4)
        self.estado = tk.Label(q, text="", bg="white", fg=VERDE, wraplength=290, justify="left")
        self.estado.pack(anchor="w", pady=8)
        # visor
        v = self._tarjeta(1, "Visor del grafo", 1)
        self.canvas = tk.Canvas(v, bg="#f7f9fc", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        tk.Label(v, text="Verde: origen · Rojo: destino · Azul: explorados Dijkstra · Naranja: explorados A* · Línea oscura: ruta",
                 bg="white", fg="#555", wraplength=520, justify="left").pack(anchor="w", pady=(6, 0))
        # panel de resultados
        r = self._tarjeta(2, "3. Panel de resultados", 1)
        t = tk.Frame(r, bg="white"); t.pack(fill="x")
        for j, (txt, col) in enumerate([("Métrica", "black"), ("Dijkstra", "#1f4e8c"), ("A*", "#c05a00")]):
            tk.Label(t, text=txt, bg="white", fg=col, font=("Arial", 11, "bold")).grid(row=0, column=j, sticky="w" if j == 0 else "e", padx=6, pady=3)
        self.celdas = {}
        for i, m in enumerate(["Costo mínimo", "Nodos explorados", "Tiempo (ms)", "Memoria (KB)"], 1):
            tk.Label(t, text=m, bg="white").grid(row=i, column=0, sticky="w", padx=6, pady=3)
            for j in (1, 2):
                l = tk.Label(t, text="—", bg="white"); l.grid(row=i, column=j, sticky="e", padx=6)
                self.celdas[(i, j)] = l
        for j in range(3): t.columnconfigure(j, weight=1)
        self.l_val = tk.Label(r, text="", bg="white", font=("Arial", 11, "bold"), wraplength=340, justify="left")
        self.l_val.pack(anchor="w", pady=(14, 2))
        self.l_red = tk.Label(r, text="", bg="white"); self.l_red.pack(anchor="w")

    # lógica
    def _elegir_predefinida(self):
        i = self.combo.current()
        if i < 0: return
        _, s, t = self.cons[i]
        self.e_s.delete(0, "end"); self.e_s.insert(0, s)
        self.e_t.delete(0, "end"); self.e_t.insert(0, t)
        self.estado.config(text="Nodos válidos. Listo para ejecutar.", fg=VERDE)

    def ejecutar(self):
        s, t = self.e_s.get().strip().upper(), self.e_t.get().strip().upper()
        err = validar_nodos(self.pos, s, t)
        if err:                                   # si el nodo no existe avisamos y no seguimos
            self.estado.config(text=err, fg=ROJO); return
        if s == t:
            self.estado.config(text="Origen y destino son el mismo nodo.", fg=ROJO); return
        self.resultado = (s, t, ejecutar_consulta(self.ady, self.pos, s, t))
        r = self.resultado[2]
        vals = {1: (r["costo_d"], r["costo_a"]), 2: (r["exp_d"], r["exp_a"]),
                3: (f"{r['ms_d']:.3f}", f"{r['ms_a']:.3f}"), 4: (f"{r['kib_d']:.1f}", f"{r['kib_a']:.1f}")}
        for i, (a, b) in vals.items():
            self.celdas[(i, 1)].config(text=str(a)); self.celdas[(i, 2)].config(text=str(b))
        if r["ok"]:
            self.l_val.config(text="✓ Costos iguales: ruta óptima validada", fg=VERDE)
        else:
            self.l_val.config(text="✗ Los costos difieren: revisar la consulta", fg=ROJO)
        self.l_red.config(text=f"Reducción de nodos explorados de A*: {r['reduccion']:.1f} %")
        self.estado.config(text="Consulta ejecutada.", fg=VERDE)
        self._dibujar()

    def ejecutar_lote(self):
        self.lote = []
        for qid, s, t in self.cons:
            r = ejecutar_consulta(self.ady, self.pos, s, t)
            self.lote.append([qid, s, t, r["costo_d"], r["costo_a"], r["exp_d"], r["exp_a"],
                              round(r["reduccion"], 2), round(r["ms_d"], 3), round(r["ms_a"], 3),
                              round(r["kib_d"], 1), round(r["kib_a"], 1), "OK" if r["ok"] else "FALLA"])
        ok = sum(1 for f in self.lote if f[-1] == "OK")
        prom = lambda i: sum(f[i] for f in self.lote)/len(self.lote)
        self.estado.config(text=f"Lote terminado: {ok}/{len(self.lote)} consultas válidas.", fg=VERDE if ok == len(self.lote) else ROJO)
        self._ventana_lote(ok, prom)

    def _ventana_lote(self, ok, prom):
        w = tk.Toplevel(self); w.title("Resultados del lote de 30 consultas"); w.geometry("1000x560")
        cols = ["Consulta", "Origen", "Destino", "Costo D", "Costo A*", "Expl. D", "Expl. A*", "Reduc. %",
                "ms D", "ms A*", "KB D", "KB A*", "Validación"]
        tv = ttk.Treeview(w, columns=cols, show="headings", height=22)
        for c in cols: tv.heading(c, text=c); tv.column(c, width=72, anchor="center")
        for f in self.lote: tv.insert("", "end", values=f)
        tv.pack(fill="both", expand=True, padx=8, pady=8)
        tk.Label(w, text=f"Válidas: {ok}/{len(self.lote)} · Nodos explorados promedio: Dijkstra {prom(5):.1f} | A* {prom(6):.1f} "
                         f"· Reducción media {prom(7):.1f} %", font=("Arial", 10, "bold")).pack(pady=2)
        tk.Button(w, text="Exportar a CSV", command=self.exportar_csv).pack(pady=6)

    def exportar_csv(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="resultados_30_consultas.csv")
        if not ruta: return
        enc = ["consulta","origen","destino","costo_dijkstra","costo_astar","explorados_dijkstra",
               "explorados_astar","reduccion_%","ms_dijkstra","ms_astar","KiB_dijkstra","KiB_astar","validacion"]
        with open(ruta, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(enc); w.writerows(self.lote)
        messagebox.showinfo("Exportado", f"Resultados guardados en:\n{ruta}")

    # visor del grafo
    def _dibujar(self):
        cv = self.canvas; cv.delete("all")
        W, H = max(cv.winfo_width(), 50), max(cv.winfo_height(), 50)
        k = min((W-20)/self.w, (H-20)/self.h)
        ox, oy = (W-self.w*k)/2, (H-self.h*k)/2
        P = lambda n: (ox+(self.pos[n][0]-self.x0+0.5)*k, oy+(self.pos[n][1]-self.y0+0.5)*k)
        def cuadro(n, color):
            x, y = P(n); cv.create_rectangle(x-k/2, y-k/2, x+k/2, y+k/2, fill=color, outline="")
        for n in self.pos: cuadro(n, "#dde3ec")
        if not self.resultado: return
        s, t, r = self.resultado
        for n in r["vis_d"]: cuadro(n, AZUL)
        for n in r["vis_a"]: cuadro(n, NARANJA)
        pts = [c for n in r["ruta"] for c in P(n)]
        if len(pts) >= 4: cv.create_line(*pts, fill=OSCURO, width=max(2, k*0.6))
        for n, col in ((s, VERDE), (t, ROJO)):
            x, y = P(n); rr = max(5, k*0.9)
            cv.create_oval(x-rr, y-rr, x+rr, y+rr, fill=col, outline="white", width=1)

if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else RUTA_DATASET
    aviso = aviso_si_falta(ruta)
    if aviso:
        print(aviso)
        r = tk.Tk(); r.withdraw()
        messagebox.showwarning("Dataset no encontrado", aviso)
    else:
        App(ruta).mainloop()
