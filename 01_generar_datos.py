import numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
Path("data").mkdir(exist_ok=True)
tiendas = ["Miraflores", "San Isidro", "Jockey Plaza", "Mega Plaza"]
skus = [f"SKU{i:03d}" for i in range(1, 21)]
fechas = pd.date_range("2026-09-01", "2026-11-30")

# Ventas diarias por tienda-SKU
filas = []
for t in tiendas:
    for s in skus:
        base = rng.uniform(1, 8)
        for f in fechas:
            u = rng.poisson(base)
            if u > 0:
                filas.append((f, t, s, u, round(rng.uniform(40, 220), 2) if f.day == 1 else None))
v = pd.DataFrame(filas, columns=["fecha", "tienda", "sku", "unidades", "precio"])
precio_sku = {s: round(rng.uniform(40, 220), 2) for s in skus}
v["precio"] = v["sku"].map(precio_sku)
v["tickets"] = np.maximum(1, (v["unidades"] / rng.uniform(1.2, 2.5, len(v))).round().astype(int))

# Errores a propósito: duplicados, nulos, negativos, texto inconsistente
v = pd.concat([v, v.sample(60, random_state=1)])
v.loc[v.sample(40, random_state=2).index, "unidades"] = np.nan
v.loc[v.sample(15, random_state=3).index, "unidades"] = -1
v["tienda"] = v["tienda"].where(rng.random(len(v)) > 0.05, v["tienda"].str.upper() + " ")
v.to_csv("data/ventas.csv", index=False)

# Tráfico diario por tienda
tr = pd.DataFrame([(f, t, int(rng.normal(400, 60))) for t in tiendas for f in fechas],
                  columns=["fecha", "tienda", "visitantes"])
tr.to_csv("data/trafico.csv", index=False)

# Inventario actual por tienda-SKU (algunos en 0 y otros muy altos)
inv = pd.DataFrame([(t, s, int(rng.choice([0, rng.integers(5, 80), rng.integers(300, 900)], p=[.1, .7, .2])))
                    for t in tiendas for s in skus], columns=["tienda", "sku", "stock"])
inv.to_csv("data/inventario.csv", index=False)