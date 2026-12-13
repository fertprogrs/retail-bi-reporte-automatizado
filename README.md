# Reporte automatizado de tiendas e inventario (retail)

Pipeline en Python (pandas) que limpia datos de ventas, calcula KPIs de tienda y genera alertas de inventario, exportando todo a un reporte en Excel. Proyecto personal de práctica para BI aplicado a retail.

#Importante: los datos son sintéticos (los genera `01_generar_datos.py`) e incluyen errores a propósito (duplicados, nulos, negativos, tiendas escritas distinto) para practicar la limpieza. Los resultados sirven para mostrar el método, no para sacar conclusiones de un negocio real.

## Qué hace
1. Limpieza: estandariza nombres de tienda, elimina duplicados, nulos y cantidades negativas. Registra cuántas filas se eliminaron.
2. KPIs de tienda: ventas, ticket promedio, conversión, participación en ventas y variación septiembre–noviembre.
3. Top 5 de SKU por tienda según ingresos.
4. Inventario: días de inventario por SKU y tienda, con alertas de quiebre (OOS), stock bajo (< 7 días) y sobrestock (umbral configurable).
5. Exportación: Excel con 4 hojas (KPIs, Top 5 SKU, alertas y log de limpieza).

## Cómo ejecutarlo
```bash
pip install -r requirements.txt
python 01_generar_datos.py
python 02_reporte_tiendas.py
```
El reporte queda en `output/reporte_tiendas.xlsx`.

## Resultados de ejemplo
- Limpieza: 6985 filas iniciales → 6870 finales (115 eliminadas).
- Mega Plaza concentra la mayor participación en ventas (28.22%).
- Con umbral de 45 días hay 15 SKU en sobrestock, 8 en quiebre y 18 con stock bajo.

## Decisiones de diseño
- Umbrales configurables (DIAS_SOBRESTOCK, VENTANA_DIAS, MES_INICIO, MES_FIN) arriba del script. Probé 60 y 45 días; al bajar a 45 días aumenta el conteo de alertas porque se vuelve más estricto el control de inventario inmovilizado.
- El stock bajo exige stock > 0 para no mezclarlo con quiebres: son problemas distintos (reposición preventiva dentro de una ventana de 7 días vs. reposición de emergencia por venta perdida).
- Días de inventario = stock ÷ venta diaria promedio de los últimos 30 días.

Decisiones de diseño
Umbrales configurables (DIAS_SOBRESTOCK, DIAS_STOCK_BAJO, VENTANA_DIAS, MES_INICIO, MES_FIN) arriba del script. Probé 60 y 45 días; al bajar a 45 días aumenta el conteo de alertas porque se vuelve más estricto el control de inventario inmovilizado.

El stock bajo exige stock > 0 para no mezclarlo con quiebres: son problemas distintos (reposición preventiva dentro de una ventana de 7 días vs. reposición de emergencia por venta perdida).

Ordenamiento diferenciado en alertas: quiebres primero, STOCK BAJO de menor a mayor cobertura (los de menos días son más urgentes) y SOBRESTOCK de mayor a menor cobertura.

Días de inventario = stock ÷ venta diaria promedio de los últimos 30 días.

## Limitaciones
- Datos sintéticos; inventario simulado.
- En estos datos un "ticket" corresponde a una fila por tienda-SKU-día, así que la conversión es ilustrativa.
- No hay datos de proveedores ni producción.
- Los SKU con stock y sin ventas en la ventana no se alertan; en un caso real deberían marcarse como "sin rotación".

## Uso de IA
El código base se generó con asistencia de Claude. Lo estudié bloque por bloque, lo ejecuté y lo extendí con 5 cambios propios: ajuste del umbral de sobrestock a 45 días, cálculo de participación (%) por tienda, hoja de Top 5 SKU por sucursal, variación porcentual parametrizada entre septiembre y noviembre (MES_INICIO y MES_FIN) y alerta de stock bajo (< 7 días) ordenada por urgencia. Validé los resultados revisando en output/reporte_tiendas.xlsx que las participaciones sumen 100%, que las 115 filas eliminadas coincidan con el log y que los SKU con venta_diaria == 0 queden sin días de inventario calculados (usando .where(inv["venta_diaria"] > 0)).
