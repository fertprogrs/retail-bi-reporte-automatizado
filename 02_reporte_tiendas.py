import pandas as pd
from pathlib import Path

# Parámetros configurables
DIAS_SOBRESTOCK = 45   # umbral configurable (probado con 45 y 60)
DIAS_STOCK_BAJO = 7    # umbral preventivo de reposición
VENTANA_DIAS = 30      # días recientes para estimar venta diaria
MES_INICIO = 9         # mes base para comparación (9 = septiembre)
MES_FIN = 11           # mes final para comparación (11 = noviembre)

# ---------- 1. CARGA ----------
ventas = pd.read_csv("data/ventas.csv", parse_dates=["fecha"])
trafico = pd.read_csv("data/trafico.csv", parse_dates=["fecha"])
inv = pd.read_csv("data/inventario.csv")

# ---------- 2. LIMPIEZA ----------
n0 = len(ventas)
ventas["tienda"] = ventas["tienda"].str.strip().str.title()
ventas = ventas.drop_duplicates()
ventas = ventas[ventas["unidades"].notna() & (ventas["unidades"] > 0)]
log = {"filas_iniciales": n0, "filas_finales": len(ventas), "filas_eliminadas": n0 - len(ventas)}
print("Limpieza:", log)
ventas["ingreso"] = ventas["unidades"] * ventas["precio"]

# ---------- 3. KPIs DE TIENDA (frente 'optimización de tiendas') ----------
kpi = ventas.groupby("tienda").agg(ventas_soles=("ingreso", "sum"),
                                   unidades=("unidades", "sum"),
                                   tickets=("tickets", "sum")).reset_index()
kpi = kpi.merge(trafico.groupby("tienda")["visitantes"].sum().reset_index(), on="tienda")
kpi["ticket_promedio"] = kpi["ventas_soles"] / kpi["tickets"]
kpi["conversion_%"] = kpi["tickets"] / kpi["visitantes"] * 100
kpi["participacion_%"] = kpi["ventas_soles"] / kpi["ventas_soles"].sum() * 100

# Variación porcentual parametrizada entre MES_INICIO y MES_FIN
ventas["mes"] = ventas["fecha"].dt.month
ventas_mes = (ventas[ventas["mes"].isin([MES_INICIO, MES_FIN])]
              .groupby(["tienda", "mes"])["ingreso"]
              .sum()
              .unstack())
col_var = f"var_mes_{MES_INICIO}_a_{MES_FIN}_%"
ventas_mes[col_var] = (ventas_mes[MES_FIN] - ventas_mes[MES_INICIO]) / ventas_mes[MES_INICIO] * 100
kpi = kpi.merge(ventas_mes[[col_var]], on="tienda", how="left")

kpi = kpi.round(2).sort_values("ventas_soles", ascending=False)

# Top 5 SKU más vendidos por tienda
top_skus = (ventas.groupby(["tienda", "sku"])
            .agg(ventas_soles=("ingreso", "sum"), unidades=("unidades", "sum"))
            .reset_index()
            .sort_values(["tienda", "ventas_soles"], ascending=[True, False])
            .groupby("tienda")
            .head(5)
            .round(2))

# ---------- 4. INVENTARIO (frente 'planeamiento') ----------
corte = ventas["fecha"].max() - pd.Timedelta(days=VENTANA_DIAS)
venta_diaria = (ventas[ventas["fecha"] > corte].groupby(["tienda", "sku"])["unidades"].sum() / VENTANA_DIAS)
venta_diaria = venta_diaria.rename("venta_diaria").reset_index()
inv = inv.merge(venta_diaria, on=["tienda", "sku"], how="left").fillna({"venta_diaria": 0})
inv["dias_inventario"] = (inv["stock"] / inv["venta_diaria"]).where(inv["venta_diaria"] > 0)

inv["alerta"] = "OK"
inv.loc[(inv["stock"] > 0) & (inv["dias_inventario"] < DIAS_STOCK_BAJO), "alerta"] = "STOCK BAJO"
inv.loc[(inv["stock"] == 0) & (inv["venta_diaria"] > 0), "alerta"] = "QUIEBRE (OOS)"
inv.loc[inv["dias_inventario"] > DIAS_SOBRESTOCK, "alerta"] = "SOBRESTOCK"
inv = inv.round(2)

# Ordenamiento diferenciado por urgencia de negocio:
# 1. Quiebres (urgencia inmediata)
# 2. Stock bajo: ascendente (menos días = más urgente reponer)
# 3. Sobrestock: descendente (más días = más capital inmovilizado)
alertas_oos = inv[inv["alerta"] == "QUIEBRE (OOS)"]
alertas_bajo = inv[inv["alerta"] == "STOCK BAJO"].sort_values("dias_inventario", ascending=True)
alertas_sobre = inv[inv["alerta"] == "SOBRESTOCK"].sort_values("dias_inventario", ascending=False)
alertas = pd.concat([alertas_oos, alertas_bajo, alertas_sobre], ignore_index=True)

# ---------- 5. EXPORTAR ----------
Path("output").mkdir(exist_ok=True)
with pd.ExcelWriter("output/reporte_tiendas.xlsx") as xw:
    kpi.to_excel(xw, sheet_name="KPIs_tiendas", index=False)
    top_skus.to_excel(xw, sheet_name="Top5_SKU_tienda", index=False)
    alertas.to_excel(xw, sheet_name="Alertas_inventario", index=False)
    pd.Series(log).to_frame("valor").to_excel(xw, sheet_name="Log_limpieza")
print("Reporte generado: output/reporte_tiendas.xlsx")
print(kpi.to_string(index=False))
print(alertas["alerta"].value_counts())