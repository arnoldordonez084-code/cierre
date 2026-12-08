import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json, os, csv
from datetime import datetime

ARCHIVO = "datos_cierre_tarjetas.json"
CATS = [
    "Banco Atlántida", "Banco Ficohsa", "Banco BAC", "Banco Cuscatlán", "Banco Guadalupe",
    "Gastos de Nelson", "Gastos de Arnold", "Gastos de Sailing",
    "Prestado de Arnold", "Prestado de Nelson"
]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Cálculo de las tarjetas del cierre del corte")
        self.root.geometry("1020x680")
        self.root.configure(bg="#f0f2f5")
        self.regs = json.load(open(ARCHIVO, "r", encoding="utf-8")) if os.path.exists(ARCHIVO) else []
        self.edit_id = None
        self.armar_pantalla()
        self.refrescar()

    def guardar(self):
        json.dump(self.regs, open(ARCHIVO, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def armar_pantalla(self):
        tk.Label(self.root, text="Cálculo de las tarjetas del cierre del corte", font=("Arial", 15, "bold"), bg="#f0f2f5", fg="#1a365d").pack(pady=8)
        f_form = tk.LabelFrame(self.root, text="Datos del Movimiento", bg="white", padx=10, pady=8)
        f_form.pack(fill="x", padx=15)

        tk.Label(f_form, text="Banco / Categoría:", bg="white").grid(row=0, column=0, sticky="w", padx=4)
        self.c_cat = ttk.Combobox(f_form, values=CATS, state="readonly", width=23)
        self.c_cat.current(0)
        self.c_cat.grid(row=1, column=0, padx=4, pady=4)

        tk.Label(f_form, text="Cantidad (L.):", bg="white").grid(row=0, column=1, sticky="w", padx=4)
        self.e_monto = tk.Entry(f_form, width=15)
        self.e_monto.grid(row=1, column=1, padx=4, pady=4)

        tk.Label(f_form, text="Fecha y Hora (AAAA-MM-DD HH:MM):", bg="white").grid(row=0, column=2, sticky="w", padx=4)
        self.e_fecha = tk.Entry(f_form, width=22)
        self.e_fecha.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.e_fecha.grid(row=1, column=2, padx=4, pady=4)

        tk.Label(f_form, text="¿Por qué?:", bg="white").grid(row=0, column=3, sticky="w", padx=4)
        self.e_motivo = tk.Entry(f_form, width=28)
        self.e_motivo.grid(row=1, column=3, padx=4, pady=4)

        tk.Label(f_form, text="Estado:", bg="white").grid(row=0, column=4, sticky="w", padx=4)
        self.c_estado = ttk.Combobox(f_form, values=["No pagado (Debe)", "Pagado"], state="readonly", width=18)
        self.c_estado.current(0)
        self.c_estado.grid(row=1, column=4, padx=4, pady=4)

        f_btn = tk.Frame(self.root, bg="#f0f2f5")
        f_btn.pack(fill="x", padx=15, pady=6)
        self.b_save = tk.Button(f_btn, text="+ Agregar Movimiento", bg="#2b6cb0", fg="white", font=("Arial", 9, "bold"), padx=12, command=self.procesar)
        self.b_save.pack(side="left", padx=4)
        tk.Button(f_btn, text="Exportar a Excel (.csv)", bg="#2f855a", fg="white", font=("Arial", 9, "bold"), padx=12, command=self.excel).pack(side="left", padx=4)
        tk.Button(f_btn, text="Borrar Todo", bg="#c53030", fg="white", font=("Arial", 9, "bold"), padx=12, command=self.limpiar_todo).pack(side="right", padx=4)

        f_res = tk.LabelFrame(self.root, text="Totales por Categoría", bg="white", padx=8, pady=6)
        f_res.pack(fill="x", padx=15, pady=4)
        self.lbls = {}
        for i, nom in enumerate(CATS + ["TOTAL PAGADO", "TOTAL DEBE"]):
            bg = "#c6f6d5" if nom == "TOTAL PAGADO" else ("#fed7d7" if nom == "TOTAL DEBE" else "#edf2f7")
            c = tk.Frame(f_res, bg=bg, bd=1, relief="solid", padx=6, pady=4)
            c.grid(row=i//4, column=i%4, padx=4, pady=3, sticky="ew")
            f_res.columnconfigure(i%4, weight=1)
            tk.Label(c, text=nom, font=("Arial", 8, "bold"), bg=bg).pack(anchor="w")
            l = tk.Label(c, text="L. 0.00", font=("Arial", 10, "bold"), bg=bg)
            l.pack(anchor="w")
            self.lbls[nom] = l

        f_tab = tk.LabelFrame(self.root, text="Movimientos (Selecciona una fila para usar los botones de abajo)", bg="white", padx=8, pady=6)
        f_tab.pack(fill="both", expand=True, padx=15, pady=4)
        cols = ("id", "cat", "dia", "fec", "mot", "mon", "est")
        self.tree = ttk.Treeview(f_tab, columns=cols, show="headings", height=9)
        for c, t, w in zip(cols, ["ID", "Banco / Categoría", "Día", "Fecha y Hora", "Por qué", "Cantidad", "Estado"], [0, 155, 85, 125, 250, 100, 125]):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, stretch=(w > 0))
        self.tree.pack(side="left", fill="both", expand=True)

        f_acc = tk.Frame(self.root, bg="#f0f2f5")
        f_acc.pack(fill="x", padx=15, pady=6)
        tk.Button(f_acc, text="Editar Seleccionado", bg="#3182ce", fg="white", font=("Arial", 9, "bold"), command=self.editar).pack(side="left", padx=4)
        tk.Button(f_acc, text="Cambiar Pagado / Debe", bg="#d69e2e", fg="white", font=("Arial", 9, "bold"), command=self.estado).pack(side="left", padx=4)
        tk.Button(f_acc, text="Eliminar Seleccionado", bg="#e53e3e", fg="white", font=("Arial", 9, "bold"), command=self.borrar).pack(side="left", padx=4)

    def procesar(self):
        try:
            monto = float(self.e_monto.get())
            if monto <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Escribe una cantidad válida mayor a 0.")
            return
        fec, mot = self.e_fecha.get().strip(), self.e_motivo.get().strip()
        if not fec or not mot:
            messagebox.showerror("Error", "Llena la fecha y el motivo.")
            return
        try:
            dia = DIAS[datetime.strptime(fec, "%Y-%m-%d %H:%M").weekday()]
        except Exception:
            dia = "Otro"
        dato = {"id": self.edit_id or int(datetime.now().timestamp()*1000), "cat": self.c_cat.get(), "dia": dia, "fec": fec, "mot": mot, "mon": monto, "est": self.c_estado.get()}
        if self.edit_id:
            self.regs = [dato if r["id"] == self.edit_id else r for r in self.regs]
            self.edit_id = None
            self.b_save.config(text="+ Agregar Movimiento", bg="#2b6cb0")
        else:
            self.regs.append(dato)
        self.e_monto.delete(0, tk.END)
        self.e_motivo.delete(0, tk.END)
        self.e_fecha.delete(0, tk.END)
        self.e_fecha.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.guardar()
        self.refrescar()

    def editar(self):
        sel = self.tree.selection()
        if not sel: return
        id_s = int(self.tree.item(sel[0], "values")[0])
        for r in self.regs:
            if r["id"] == id_s:
                self.c_cat.set(r["cat"])
                self.e_monto.delete(0, tk.END); self.e_monto.insert(0, str(r["mon"]))
                self.e_fecha.delete(0, tk.END); self.e_fecha.insert(0, r["fec"])
                self.e_motivo.delete(0, tk.END); self.e_motivo.insert(0, r["mot"])
                self.c_estado.set(r["est"])
                self.edit_id = id_s
                self.b_save.config(text="Guardar Cambios", bg="#dd6b20")

    def estado(self):
        sel = self.tree.selection()
        if not sel: return
        id_s = int(self.tree.item(sel[0], "values")[0])
        for r in self.regs:
            if r["id"] == id_s:
                r["est"] = "Pagado" if r["est"] != "Pagado" else "No pagado (Debe)"
        self.guardar()
        self.refrescar()

    def borrar(self):
        sel = self.tree.selection()
        if not sel: return
        id_s = int(self.tree.item(sel[0], "values")[0])
        self.regs = [r for r in self.regs if r["id"] != id_s]
        self.guardar()
        self.refrescar()

    def limpiar_todo(self):
        if messagebox.askyesno("Confirmar", "¿Borrar todos los datos?"):
            self.regs = []
            self.guardar()
            self.refrescar()

    def refrescar(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        tots = {c: 0.0 for c in CATS}
        pag, deb = 0.0, 0.0
        for r in self.regs:
            tots[r["cat"]] += r["mon"]
            if r["est"] == "Pagado": pag += r["mon"]
            else: deb += r["mon"]
            self.tree.insert("", tk.END, values=(r["id"], r["cat"], r["dia"], r["fec"], r["mot"], f"{r['mon']:.2f}", r["est"]))
        for c in CATS: self.lbls[c].config(text=f"L. {tots[c]:.2f}")
        self.lbls["TOTAL PAGADO"].config(text=f"L. {pag:.2f}")
        self.lbls["TOTAL DEBE"].config(text=f"L. {deb:.2f}")

    def excel(self):
        if not self.regs: return
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Excel CSV", "*.csv")], initialfile="Calculo_tarjetas_cierre_corte.csv")
        if not ruta: return
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Cálculo de las tarjetas del cierre del corte"])
            w.writerow(["Banco / Categoría", "Día", "Fecha y Hora", "Por qué", "Cantidad", "Estado"])
            for r in self.regs: w.writerow([r["cat"], r["dia"], r["fec"], r["mot"], f"{r['mon']:.2f}", r["est"]])
        messagebox.showinfo("Listo", "Archivo guardado para Excel.")

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
