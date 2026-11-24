# Rendimiento de técnicos — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sección "Rendimiento de técnicos" en el dashboard del administrador, con filtro por técnico y por día/semana/mes.

**Architecture:** El cálculo es una función pura de dominio (`app/domain/rendimiento.py`) que recibe filas planas de tickets; el repositorio solo trae esas filas y el servicio arma la salida. El frontend agrega un hook y un componente `RendimientoTecnicos` con barras HTML/CSS, debajo del contenido actual del dashboard.

**Tech Stack:** FastAPI + SQLAlchemy async + Pydantic (backend); React + TanStack Query + Tailwind con tokens del design-system (frontend); pytest, vitest.

**Spec:** `docs/superpowers/specs/2026-11-20-rendimiento-tecnicos-design.md`

## Global Constraints

- Zona horaria America/Guayaquil (`app.core.reloj.ZONA_LOCAL`); semana de lunes a domingo; la base guarda UTC.
- Sin dependencias nuevas, sin cambios en la base de datos.
- Ningún color escrito a mano en pantallas: colores de barras desde tokens (`--dg-diagnostico` asignados, `--dg-listo` finalizados, `--dg-reparacion` atrasados).
- Textos en español, sin tecnicismos; números con formato del proyecto (`lib/formato`).
- Ruff, mypy `--strict`, tsc y eslint sin advertencias.
- No hacer commit ni push: el usuario lo indicará (los pasos de commit de esta plantilla se omiten).

## Review Focus

- Período sin tickets: todas las cifras en 0, "A tiempo" y "Tiempo prom." como "—", sin dividir por cero → test `test_sin_finalizados_no_divide`.
- Ticket sin fecha estimada de Listo: no cuenta como atrasado ni como a tiempo/tarde → test `test_sin_fecha_estimada`.
- Bordes del período en hora local (un ticket a las 23:30 del domingo es de esa semana, no de la siguiente) → test `test_rango_semana_hora_local`.
- `fecha` futura o `tecnico_id` de un técnico dado de baja: la API responde 422 / lista vacía, no 500 → test `test_rendimiento_parametros_invalidos`.
- Celular de 320 px: filtros en varias líneas y tabla sin desborde (la prueba E2E `responsive.spec.ts` ya recorre el dashboard).

---

### Task 1: Cálculo de rendimiento (dominio puro)

**Files:**
- Create: `backend/app/domain/rendimiento.py`
- Test: `backend/tests/unit/test_rendimiento.py`

**Interfaces:**
- Produces:
  - `Periodo = Literal["dia", "semana", "mes"]`
  - `rango_periodo(periodo: Periodo, dia: date) -> tuple[datetime, datetime]` — inicio inclusivo y fin exclusivo, *aware* en `ZONA_LOCAL`.
  - `rango_anterior(periodo: Periodo, dia: date) -> tuple[datetime, datetime]`
  - `@dataclass(frozen=True) FilaTicket(tecnico_id: int, creado: datetime, listo: datetime | None, cancelado: datetime | None, estimada_listo: datetime | None)` — abierto = `listo is None and cancelado is None`.
  - `@dataclass Metricas(asignados: int = 0, finalizados: int = 0, activos: int = 0, atrasados: int = 0, a_tiempo: int = 0, cancelados: int = 0, segundos_reparacion: float = 0.0)` con propiedades `porcentaje_a_tiempo -> float | None` y `promedio_segundos -> float | None` (None si `finalizados == 0`).
  - `calcular(filas: Iterable[FilaTicket], desde: datetime, hasta: datetime, momento: datetime) -> dict[int, Metricas]`

Reglas (de la spec): asignados = `desde <= creado < hasta`; finalizados = `listo` en rango; a_tiempo = finalizado con `estimada_listo` y `listo <= estimada_listo`; segundos_reparacion suma `listo - creado`; cancelados = `cancelado` en rango; activos = abierto (sin rango); atrasados = abierto y `estimada_listo < momento`.

- [ ] **Step 1: Escribir las pruebas** en `test_rendimiento.py`:
  - `test_rango_dia`: `rango_periodo("dia", date(2026,11,20))` == (20 nov 00:00, 21 nov 00:00) en ZONA_LOCAL.
  - `test_rango_semana_hora_local`: para `date(2026,11,20)` (viernes) → (lun 16 nov 00:00, lun 23 nov 00:00); un `creado` = dom 22 nov 23:30 local cae dentro.
  - `test_rango_mes_y_anterior`: `rango_periodo("mes", date(2026,11,20))` = (1 nov, 1 dic); `rango_anterior("mes", …)` = (1 oct, 1 nov); `rango_anterior("semana", date(2026,11,20))` = (9 nov, 16 nov).
  - `test_calcula_metricas`: tres filas del técnico 5 (una finalizada a tiempo en 2 días, una finalizada tarde, una abierta con estimada vencida) y una cancelada del técnico 7 → técnico 5: asignados 3, finalizados 2, a_tiempo 1, porcentaje 50.0, activos 1, atrasados 1; técnico 7: cancelados 1.
  - `test_sin_finalizados_no_divide`: `Metricas()` → `porcentaje_a_tiempo is None` y `promedio_segundos is None`.
  - `test_sin_fecha_estimada`: fila abierta y fila finalizada sin `estimada_listo` → atrasados 0, a_tiempo 0, finalizados 1.
- [ ] **Step 2:** `docker compose run --rm --no-deps api uv run pytest tests/unit/test_rendimiento.py -q` → FAIL (módulo no existe).
- [ ] **Step 3:** Implementar `app/domain/rendimiento.py` con las firmas de arriba (semana: restar `dia.weekday()` días; mes: día 1 al día 1 del mes siguiente).
- [ ] **Step 4:** Mismo comando → PASS; `uv run ruff check app tests && uv run mypy app` limpios.

### Task 2: Endpoint `GET /api/v1/admin/rendimiento`

**Files:**
- Modify: `backend/app/repositories/supervision.py` (método nuevo)
- Modify: `backend/app/services/supervision.py` (método nuevo)
- Modify: `backend/app/schemas/paneles.py` (DTOs nuevos)
- Modify: `backend/app/api/v1/admin.py` (ruta nueva)
- Test: `backend/tests/integration/test_flujo_completo.py` (prueba nueva tras `test_5_orden_enviada_aceptada_y_hasta_listo` y antes de `test_admin_supervisa_y_reasigna`, que inactiva un técnico)

**Interfaces:**
- Consumes: Task 1 (`rango_periodo`, `rango_anterior`, `FilaTicket`, `calcular`, `Periodo`).
- Produces (JSON que usa Task 3):
  - `RendimientoTecnico(Dto)`: `id: int, nombre: str, foto_url: str | None, asignados: int, finalizados: int, activos: int, atrasados: int, cancelados: int, porcentaje_a_tiempo: float | None, promedio_segundos: float | None`
  - `RendimientoSalida(Dto)`: `periodo: Literal["dia","semana","mes"], desde: datetime, hasta: datetime, tecnicos_disponibles: list[OpcionTecnico]` (`OpcionTecnico(id: int, nombre: str)`, todos los técnicos activos, para el desplegable), `total: RendimientoTecnico` (id 0, nombre "Todos"), `variacion_asignados: int` (asignados del período − del anterior), `filas: list[RendimientoTecnico]` (ordenadas por asignados desc, luego nombre).
  - Repositorio: `SupervisionRepositorio.filas_rendimiento(tecnicos: list[int], desde: datetime) -> list[FilaTicket]` — tickets `ACTIVO` de esos técnicos que estén abiertos o con creación/Listo/Cancelado `>= desde`; `listo`/`cancelado` = mínima `het_fecha_cambio` con ese estado; `estimada_listo` = `fes_fecha_estimada` de `TRA_FECHAS_ESTIMADAS` con estado LISTO y `fes_estado = ACTIVO`.
  - Servicio: `SupervisionServicio.rendimiento(periodo: Periodo, dia: date, tecnico_id: int | None) -> RendimientoSalida`; con `tecnico_id`, `filas` y `total` solo de ese técnico; `tecnico_id` que no es técnico activo → `NoEncontradoError`.
  - Ruta: `periodo: Periodo = "semana"`, `fecha: date | None = None` (por defecto hoy local; futura → `ValidacionError` 422), `tecnico_id: int | None = None`; protegida con `Administrador`.

- [ ] **Step 1: Escribir `test_rendimiento_del_mes`**: `GET /admin/rendimiento?periodo=mes` como admin → 200; la fila del técnico de `E` tiene `finalizados >= 1` y `asignados >= 1`; `total.asignados == sum(f.asignados)`; con `tecnico_id=<ese id>` → `len(filas) == 1`; `GET` como técnico → 403.
- [ ] **Step 2: Escribir `test_rendimiento_parametros_invalidos`**: `fecha` de mañana → 422; `periodo=anio` → 422; `tecnico_id=999999` → 404.
- [ ] **Step 3:** `docker compose run --rm -v //var/run/docker.sock:/var/run/docker.sock api sh -c "uv sync --all-groups -q && uv run pytest tests/integration/test_flujo_completo.py -q"` → las dos nuevas FAIL (404 de ruta).
- [ ] **Step 4:** Implementar repositorio, DTOs, servicio y ruta.
- [ ] **Step 5:** Mismo comando → PASS; correr toda la suite (`tests/`) y `ruff`/`mypy` limpios; `test_guardas_y_reglas_bd` sigue verde (la ruta tiene guarda).

### Task 3: Sección en el dashboard

**Files:**
- Modify: `frontend/src/types/api.d.ts` (regenerar con `npm run tipos` con la API corriendo)
- Modify: `frontend/src/api/tipos.ts` (`export type Rendimiento = S["RendimientoSalida"]; export type FilaRendimiento = S["RendimientoTecnico"];`)
- Modify: `frontend/src/api/hooks.ts` (`useRendimiento(periodo: "dia"|"semana"|"mes", fecha: string, tecnicoId: number | null)`, clave `["admin","rendimiento",periodo,fecha,tecnicoId]`, `placeholderData: keepPreviousData`)
- Create: `frontend/src/features/admin/RendimientoTecnicos.tsx`
- Modify: `frontend/src/features/admin/Dashboard.tsx` (montar `<RendimientoTecnicos />` al final de `Contenido`)
- Test: `frontend/src/features/admin/RendimientoTecnicos.test.tsx`

**Interfaces:**
- Consumes: JSON de Task 2.
- Produces: `RendimientoTecnicos()` (sin props) y la función pura exportada `moverPeriodo(periodo, fecha: string, paso: 1 | -1): string` (AAAA-MM-DD).

Contenido (maqueta "Vista 1"): `Panel` titulado "Rendimiento de técnicos"; en `accion`, en una fila que se envuelve: `Selector` nativo (`aria-label="Técnico"`) con "Todos los técnicos" + `tecnicos_disponibles`; grupo Día/Semana/Mes (botones con `aria-pressed`); ‹ etiqueta del período › (› deshabilitado en el período actual). Cinco cifras (Asignados con "±N frente al período anterior", Finalizados con "% de los asignados", Atrasados ahora, Entregados a tiempo, Tiempo prom. reparación con `duracion()`); leyenda; por técnico, avatar + nombre y tres barras horizontales con el número al final, ancho relativo al máximo del período, `title` con el detalle; `Tabla` con las columnas de la spec. Atrasados > 0 con `Insignia tono="peligro"` e ícono. Vacío: "Sin tickets en este período". Error: `EstadoError` con reintentar. Cargando: `Esqueleto`.

- [ ] **Step 1: Escribir pruebas** (`vi.mock` de `@/api/hooks` devolviendo datos fijos):
  - `muestra una fila y tres barras por técnico`: con dos técnicos, aparecen sus nombres en la gráfica y en la tabla, y "Atrasados" con el número.
  - `al elegir un técnico pide sus datos`: `userEvent.selectOptions(getByLabelText("Técnico"), "5")` → `useRendimiento` llamado con `tecnicoId 5`.
  - `moverPeriodo`: `("semana","2026-11-20",-1)` → `"2026-11-13"`; `("mes","2026-11-20",1)` → `"2026-12-20"`; `("dia","2026-11-01",-1)` → `"2026-10-31"`.
- [ ] **Step 2:** `docker compose exec web npx vitest run src/features/admin` → FAIL.
- [ ] **Step 3:** Implementar hook, tipos y componente; montarlo en el dashboard.
- [ ] **Step 4:** vitest PASS; `npx tsc -b` y `npx eslint .` limpios; `docker compose restart web` y revisar en el navegador a 1440 px y 375 px (sin desborde, la lista de técnicos abre y filtra).

### Task 4: Especificación v1.8

**Files:**
- Modify: `docs/DiagnostIA_Especificacion.md` (fila 1.8 en el historial de versiones; requisito de la sección del dashboard; endpoint en la tabla de la API; recuento de pruebas)

- [ ] **Step 1:** Agregar la fila v1.8 (2026-11-20) y describir la sección, las reglas de cálculo y el endpoint como en la spec de diseño.
- [ ] **Step 2:** Correr todas las suites una vez más y anotar los totales reales en la sección de pruebas.
