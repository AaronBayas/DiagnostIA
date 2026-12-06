# DiagnostIA

Aplicativo web para la gestión y seguimiento de reparaciones de equipos electrónicos con apoyo al diagnóstico mediante inteligencia artificial.

Universidad Estatal de Milagro (UNEMI), Ingeniería de Software. Estudio de caso práctico.
Autores: Aaron Alejandro Bayas Caicedo y Jostin Fernando Chalan Mora. Tutora: Ing. Paulina Sofía Valle Oñate.
Sistema de ejemplo: **DiagnostIA**, Centro Servicio Norte. El nombre que ven los clientes sale de `MAE_CONFIGURACION_TALLER`.

**En línea:** <https://diagnostia.duckdns.org> (personal en `/login`, clientes en `/seguimiento`).

La especificación completa (fuente de verdad) está en [docs/DiagnostIA_Especificacion.md](docs/DiagnostIA_Especificacion.md). Las decisiones técnicas tomadas al construirlo están en [docs/decisiones.md](docs/decisiones.md) y la API en [docs/api.md](docs/api.md).

## Roles

| Rol | Qué hace | Entrada |
|:--|:--|:--|
| Administrador | Crea y gestiona técnicos, supervisa indicadores y tickets, reasigna técnicos. | `/login` |
| Técnico | Registra ingresos con confirmación del cliente, pide análisis de IA, registra el diagnóstico final, emite órdenes de trabajo y avanza estados. | `/login` |
| Cliente | Sin cuenta: acepta el ingreso por correo, consulta el avance con su código y los 4 últimos dígitos del teléfono, y acepta o rechaza la orden de trabajo. | `/seguimiento` |

## Stack

React 19, TypeScript, Vite, Tailwind CSS v4, React Router 7, TanStack Query 5, React Hook Form y Zod en el frontend. Python 3.12, FastAPI, SQLAlchemy 2 asíncrono, Alembic y PostgreSQL 16 en el backend. GPT-4o con Structured Outputs para el diagnóstico, SMTP (Mailpit en desarrollo), WhatsApp Business Cloud API y WeasyPrint para el PDF.

```
database/   SQL de la sección 8 (esquema, índices, triggers, vistas y semilla)
backend/    API FastAPI por capas: routers -> servicios -> repositorios -> modelos; adaptadores de IA, mensajería, almacenamiento y PDF
frontend/   SPA React: design-system/, features/ por rol, api/ con hooks de TanStack Query
docs/       decisiones, API y diseño
```

## Levantar con Docker (recomendado)

Requisitos: Docker Desktop.

```bash
cp .env.example .env                       # completa las claves (ver abajo)
docker compose up -d --build               # levanta mailpit, api y web; la base es la de DATABASE_URL (Neon)
docker compose exec api python -m app.cli crear-admin --usuario admin --correo admin@diagnostia.ec
docker compose exec api python -m app.cli cargar-demo   # opcional, solo con APP_ENV=development
```

| Servicio | URL |
|:--|:--|
| Aplicación | <http://localhost:5173> |
| API (documentación OpenAPI) | <http://localhost:8000/api/docs> |
| Correo de desarrollo (Mailpit) | <http://localhost:8025> |

Al iniciar, la API ejecuta `alembic upgrade head`, que crea las 22 tablas, los triggers, las vistas y los datos iniciales (o no hace nada si la base ya está al día). Para comprobarlo:

```bash
curl http://localhost:8000/api/v1/salud    # {"api":"ok","bd":"ok"}
```

### Base de datos en Neon (nube)

La base principal es PostgreSQL en [Neon](https://neon.tech) (proyecto `neon-purple-car`, rama `main`, base `diagnostia`, región AWS US East 1). En `.env`:

```bash
DATABASE_URL=postgresql+psycopg://USUARIO:CLAVE@ep-xxxx.us-east-1.aws.neon.tech/diagnostia?sslmode=require&channel_binding=require
```

- Copia la cadena desde **Connect** en Neon con la base `diagnostia` y **sin** "Connection pooling": el pooler en modo transacción no admite las sentencias preparadas de psycopg. Cambia el inicio `postgresql://` por `postgresql+psycopg://`.
- La clave nunca va al repositorio; compártela por un medio privado.
- La base tiene `ALTER DATABASE diagnostia SET timezone = 'America/Guayaquil'`, igual que la local, para que los indicadores del mes cuenten en hora de Ecuador.
- En el plan gratuito la base se suspende tras unos minutos sin uso; la primera consulta tarda alrededor de un segundo y la API se reconecta sola.

**Base local (opcional).** Para desarrollar sin Internet o volver a la base local, pon en `.env` `DATABASE_URL=postgresql+psycopg://diagnostia:CLAVE@db:5432/diagnostia` y levanta con el perfil `local`:

```bash
docker compose --profile local up -d --build
docker compose exec db psql -U diagnostia -d diagnostia -c "SELECT COUNT(*) FROM MAE_TIPOS_DISPOSITIVO;"   # 4
```

**Copiar datos entre bases** (de la local a Neon, o un respaldo):

```bash
docker compose --profile local up -d db
docker compose exec db pg_dump -U diagnostia -d diagnostia -Fc -f /tmp/diagnostia.dump
docker compose exec -e U="postgresql://USUARIO:CLAVE@HOST/diagnostia?sslmode=require" db \
  sh -c 'pg_restore --no-owner --no-acl -d "$U" /tmp/diagnostia.dump'
```

### Respaldos de la base

Mientras la API está encendida, cada día a las 22:00 se crea un respaldo completo y verificado en `respaldos/` (si el equipo estaba apagado, se crea al encender). Se conservan los 7 últimos y cada intento queda en `respaldos/registro.log`. La carpeta no se sube a git: **contiene datos personales de los clientes**.

```bash
docker compose exec api python -m app.cli respaldar   # crea uno ahora
cat respaldos/registro.log                            # historial
```

**Ver los respaldos en pgAdmin:** en el equipo local, `docker compose up` levanta también un visor (`docker-compose.override.yml`) en `127.0.0.1:5440` (usuario `postgres`, clave `VISOR_CLAVE`, por defecto `visor`). Cada respaldo se carga solo, en un minuto más o menos: `diagnostia` tiene siempre el último y hay además una base por respaldo con su fecha. Es una copia; nunca toca la base real. Producción no lo usa.

**Restaurar:** hazlo siempre en una base **nueva y vacía** (por ejemplo, otra base creada en Neon), compruébala y solo entonces cambia `DATABASE_URL`. No restaures encima de la base en uso.

```bash
docker compose run --rm --no-deps -e U="postgresql://USUARIO:CLAVE@HOST/BASE_NUEVA?sslmode=require" api \
  sh -c 'pg_restore --no-owner --no-acl -d "$U" /app/respaldos/ARCHIVO.dump'
```

### Variables de entorno principales

| Variable | Uso |
|:--|:--|
| `DATABASE_URL` | Conexión a PostgreSQL: la de Neon, o la local `@db:5432` con el perfil `local`. |
| `POSTGRES_PASSWORD` | Clave de la base local (perfil `local`); debe coincidir con la de `DATABASE_URL` cuando apunta a `@db`. |
| `JWT_SECRETO` | Firma de las sesiones. Usa 64 caracteres aleatorios (`python -c "import secrets; print(secrets.token_urlsafe(48))"`). |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Diagnóstico con GPT (`gpt-6.1-terra`) a partir del formulario y las fotos. El modelo se cambia sin tocar código. |
| `OPENAI_RAZONAMIENTO`, `OPENAI_TIMEOUT_S` | Nivel de razonamiento (`low` por defecto) y tiempo máximo de espera del análisis (30 s). |
| `IA_PROVEEDOR` | `openai` (real) o `falso` (respuestas deterministas para pruebas y demostraciones sin clave). |
| `SMTP_*` | Correo. En desarrollo apunta a Mailpit. |
| `WHATSAPP_PROVEEDOR` | `consola` (escribe el mensaje en el log) o `meta` (Cloud API con `WHATSAPP_TOKEN` y `WHATSAPP_PHONE_NUMBER_ID`). En Meta deben existir las plantillas `orden_servicio`, `cambio_estado`, `orden_trabajo_enviada` y `aviso_finalizacion`. |
| `APP_URL_PUBLICA` | Dominio que aparece en los enlaces de los correos y WhatsApp. |
| `FORWARDED_ALLOW_IPS` | IP del proxy de confianza que indica la IP real del cliente (en Compose, `*`). |
| `DOMINIO` | Solo en producción: dominio para el que Caddy obtiene el certificado HTTPS (por ejemplo `diagnostia.duckdns.org`). |

### Producción

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

El archivo `docker-compose.prod.yml` construye el frontend y lo sirve con Caddy, que obtiene y renueva solo el certificado HTTPS de `DOMINIO` (puertos 80 y 443) y redirige `/api` a la API. No publica los puertos de la base ni de la API, omite Mailpit y el visor de respaldos, y reinicia los servicios si se detienen. En producción las cookies son `Secure`, la documentación OpenAPI se desactiva y la API no arranca si `JWT_SECRETO` es el de ejemplo o corto, o si `APP_URL_PUBLICA` no usa `https://`.

El sistema está publicado en <https://diagnostia.duckdns.org>, en una máquina virtual Ubuntu 24.04 de Azure (región Chile Central) con un subdominio gratuito de DuckDNS. La guía paso a paso para publicarlo en un servidor Ubuntu está en [docs/despliegue.md](docs/despliegue.md).

## Credenciales de demostración

`cargar-demo` crea, a través de los servicios:
- 1 administrador: `admin` / `Admin2026!` (si ya existe, lo reutiliza);
- 4 técnicos con especialidades variadas: `mruizp`, `dveram`, `ksalazart` con `Tecnico2026!`, y `acastrol` con la contraseña provisional `Temporal2026`;
- 8 clientes y 10 tickets en todos los estados, con diagnósticos de IA, 2 órdenes con dos versiones (la primera reemplazada) e historial coherente.

Al terminar imprime los códigos de seguimiento y los 4 últimos dígitos del teléfono de cada cliente, para probar el portal.

## Sin Docker

Requisitos: PostgreSQL 16, Python 3.12 con [uv](https://docs.astral.sh/uv/) y Node 22.

```bash
createdb diagnostia
cd backend
uv sync
export DATABASE_URL=postgresql+psycopg://usuario:clave@localhost:5432/diagnostia ALMACENAMIENTO_RUTA=./storage SMTP_HOST=localhost
uv run alembic upgrade head              # o psql -f ../database/0X_*.sql en orden
uv run python -m app.cli crear-admin --usuario admin --correo admin@diagnostia.ec
uv run uvicorn app.main:app --reload     # en Windows: uv run python -m app.servidor

cd ../frontend
npm install
npm run dev                              # http://localhost:5173, con proxy /api -> http://localhost:8000
```

## Pruebas y calidad

```bash
cd backend
uv run pytest --cov            # unitarias e integración (PostgreSQL real con testcontainers; requiere Docker)
uv run ruff check app tests && uv run ruff format --check app tests
uv run mypy app                # modo estricto

cd frontend
npm test                       # Vitest + Testing Library + MSW
npm run lint && npx tsc --noEmit
npx playwright install chromium
npm run e2e                    # E2E 1 a 8 contra docker compose (usar IA_PROVEEDOR=falso)
# Importante: las E2E crean datos y envían correos. Ejecútalas contra un stack aislado con base local y
# Mailpit (E2E_URL y MAILPIT_URL), nunca contra el que usa Neon y el correo real.
```

Estado al cerrar la versión 1.3 (2026-11-07): 103 pruebas del backend, 18 del frontend y los 7 escenarios E2E (flujos 1 a 8, el 7 también en 390 px) en verde, con revisión de accesibilidad axe (WCAG 2.1 AA) en cada pantalla.

Para regenerar los tipos del frontend y la documentación de la API tras cambiar el backend:

```bash
cd frontend && npm run tipos             # con la API corriendo
cd backend && uv run python -m scripts.generar_api_md
```

## Reglas que conviene conocer

- Ninguna reparación avanza sin una orden de trabajo aceptada (RN-13): lo validan el servicio y el trigger `DG012`.
- Una orden enviada no se edita; para corregirla se crea una versión nueva y la pendiente pasa a "Reemplazada".
- Si el cliente rechaza la orden, el ticket se cancela y se informa el costo de revisión (`CFG_COSTO_REVISION`, $10,00 por defecto).
- La orden de trabajo no lleva IVA ni tiene validez tributaria.
- El portal bloquea 15 minutos tras 5 consultas fallidas en 15 minutos, por IP o por código.
