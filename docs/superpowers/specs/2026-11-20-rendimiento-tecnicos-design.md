# Rendimiento de técnicos en el dashboard del administrador

## Para qué

El administrador necesita ver de un vistazo cómo rinde cada técnico: quién tiene más tickets, cuántos termina y quién se está atrasando, en un día, una semana o un mes. Hoy el dashboard solo muestra la carga actual (tickets abiertos) sin fechas ni comparación.

## Qué se construye

Una sección nueva, **"Rendimiento de técnicos"**, en el dashboard del administrador, debajo de lo que ya existe (lo actual no cambia). Es la "Vista 1" de la maqueta aprobada.

- **Filtros (una fila arriba):**
  - Técnico: un desplegable que dice "Todos los técnicos"; al hacer clic muestra la lista de técnicos activos. Al elegir uno, toda la sección muestra solo sus datos; al volver a "Todos los técnicos", se ven todos.
  - Período: **Día | Semana | Mes** y flechas ‹ › para ir al anterior o al siguiente. Se muestra el período elegido (por ejemplo "17 – 23 nov 2026"). Por defecto: semana actual. La flecha › no pasa del período actual.
- **Cinco cifras del período:** Asignados (con la variación frente al período anterior), Finalizados (% de los asignados), Atrasados ahora, Entregados a tiempo (%) y Tiempo promedio de reparación (días).
- **Gráfica de barras horizontales por técnico:** tres barras por técnico (azul asignados, verde finalizados, naranja atrasados), con el número al final de cada barra, leyenda arriba y detalle al pasar el mouse (o al tocar en celular). Con un técnico elegido, queda solo su grupo de barras.
- **Tabla debajo:** Técnico, Asignados, Finalizados, Activos ahora, Atrasados, A tiempo, Tiempo prom., Cancelados.
- **Estados:** cargando (esqueleto), sin datos en el período ("Sin tickets en este período"), y error con reintentar.

## Cómo se calcula (zona horaria America/Guayaquil; la semana va de lunes a domingo)

- **Asignados:** tickets creados en el período cuyo técnico asignado es ese técnico.
- **Finalizados:** tickets que llegaron a **Listo** en el período (según `HIS_ESTADOS_TICKET`).
- **Atrasados ahora:** tickets abiertos (ni Listo ni Cancelado) cuya fecha estimada de Listo (`TRA_FECHAS_ESTIMADAS`) ya pasó. No depende del período: es la foto de hoy.
- **Entregados a tiempo:** de los finalizados del período, el % que llegó a Listo antes o en su fecha estimada de Listo.
- **Tiempo promedio de reparación:** promedio, en días, desde la creación del ticket hasta que llegó a Listo, de los finalizados del período.
- **Activos ahora:** tickets abiertos del técnico hoy.
- **Cancelados:** tickets que pasaron a Cancelado en el período.
- **Técnicos que aparecen:** los activos (los dados de baja no aparecen en la lista ni en la gráfica).
- **Tickets reasignados:** el administrador puede reasignar un ticket y el sistema no guarda quién lo tenía antes, así que cada ticket cuenta para el técnico que lo tiene **ahora** (decisión del diseño; guardar el historial de asignaciones sería un cambio en la base de datos, fuera de alcance).

## Enfoques considerados

1. **Barras hechas con HTML y CSS, como las que ya tiene el dashboard (elegido).** Sin librerías nuevas, mismo estilo que "Tickets por estado", fácil de hacer accesible. Suficiente para barras horizontales.
2. **Librería de gráficas (Recharts).** Más vistosa y con tooltips listos, pero agrega una dependencia y su estilo hay que ajustarlo a los tokens. No hace falta para barras horizontales.
3. **Calcular todo en el navegador con la lista de tickets.** Descartado: obliga a descargar todos los tickets y su historial, y no escala.

## Backend

- Endpoint nuevo `GET /api/v1/admin/rendimiento?periodo=dia|semana|mes&fecha=AAAA-MM-DD&tecnico_id=` solo para el administrador. Devuelve el rango del período, las cinco cifras, la fila de cada técnico y la variación frente al período anterior.
- La lógica va en `SupervisionServicio` y las consultas en su repositorio, siguiendo las capas actuales.

## Fuera de alcance

- La "Vista 2" (evolución diaria y lista de atrasados de un técnico).
- Exportar a PDF o Excel, rango de fechas personalizado y comparar dos técnicos a la vez.
- Cambios en la base de datos (no hacen falta tablas ni columnas nuevas).

## Calidad

- Pruebas del cálculo en el backend (unitarias e integración con PostgreSQL), prueba del componente en el frontend y revisión de que no se desborde de 320 a 1920 px.
- Ruff, mypy estricto, tsc y eslint limpios.
- Actualizar la especificación a la v1.8 con esta sección y el endpoint.
- No se sube nada al repositorio hasta que el usuario lo indique.
