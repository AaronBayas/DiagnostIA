# Publicar DiagnostIA en un servidor

Guía para dejar DiagnostIA en Internet con HTTPS, en una máquina virtual de Azure con Ubuntu, usando el crédito gratuito de **Azure for Students**. Desde el paso 5 sirve igual para cualquier servidor Ubuntu con Docker.

Publicado hoy en **<https://diagnostia.duckdns.org>** (máquina `diagnostia`, región Chile Central).

```
Usuario ──HTTPS──► Caddy (puertos 80 y 443, certificado automático)
                     ├─► página web compilada
                     └─► /api ─► API de DiagnostIA ──TLS──► Neon
                                   ├─► WhatsApp (Meta) y correo (SMTP)
                                   └─► respaldos/ cada día a las 22:00
```

La base de datos sigue en Neon: no se mueve nada. En el servidor solo corren la API y Caddy.

## 1. Cuenta de Azure for Students

1. Entra a https://azure.microsoft.com/es-es/free/students y regístrate con el correo institucional (`@unemi.edu.ec`).
2. Microsoft verifica que eres estudiante y activa la suscripción **Azure for Students**: 100 USD de crédito durante 12 meses, **sin tarjeta**.
3. Si el crédito se acaba o pasan los 12 meses, los recursos se detienen; no se cobra nada. No pases la suscripción a "pago por uso".
4. El saldo se ve en el portal: **Education → Créditos disponibles**.

La suscripción de estudiante solo permite crear recursos en algunas regiones (directiva **Allowed resource deployment regions**): `spaincentral`, `brazilsouth`, `chilecentral`, `switzerlandnorth` y `belgiumcentral`. **Chile Central** es la más cercana a Ecuador.

## 2. Llave SSH

Genera la llave en tu computadora (o reutiliza la que ya tengas) y guárdala fuera del repositorio:

```powershell
ssh-keygen -t rsa -b 4096 -f "$HOME\Documents\DiagnostIA-servidor\diagnostia-servidor.key"
```

Al servidor solo se le entrega la **pública** (`.key.pub`). La privada nunca se comparte ni se sube a GitHub.

## 3. Crear la máquina virtual

En https://portal.azure.com: **Crear un recurso → Máquina virtual**.

| Pestaña | Campo | Valor |
|---|---|---|
| Datos básicos | Suscripción | Azure for Students |
| | Grupo de recursos | Nuevo: `diagnostia-rg` |
| | Nombre | `diagnostia` |
| | Región | **(South America) Chile Central** |
| | Imagen | **Ubuntu Server 24.04 LTS - x64 Gen2** |
| | Tamaño | **Standard_B2als_v2** (2 vCPU, 4 GB, unos 38 USD/mes) |
| | Autenticación | Clave pública SSH, usuario `azureuser`, **Usar la clave pública existente** y pega el contenido del `.key.pub` |
| | Puertos de entrada | **HTTP (80), HTTPS (443) y SSH (22)** |
| Discos | Disco del SO | El de por defecto (30 GB) |

**Revisar y crear → Crear.** En uno o dos minutos la máquina queda **En ejecución**; anota su **IP pública** en la página de información general.

Notas:
- En Chile Central no existen los tamaños de 2 GB (B1ms). Los de 1 GB (B2ats_v2) entran en las horas gratuitas, pero quedan justos para construir el proyecto.
- Azure crea un grupo de seguridad de red (`diagnostia-nsg`) con las reglas de los puertos elegidos. No abras el 8000 ni el 5432.
- Ubuntu en Azure no trae cortafuegos interno activo: basta con las reglas del grupo de seguridad.

## 4. Nombre del servidor (DuckDNS, gratis)

1. Entra a https://www.duckdns.org e inicia sesión (GitHub o Google).
2. Crea un subdominio, por ejemplo `diagnostia` → `diagnostia.duckdns.org`.
3. En **current ip** pon la IP pública de la máquina y pulsa **update ip**. Recarga la página y comprueba que la IP quedó guardada.
4. El **token** que muestra DuckDNS es una clave de tu cuenta: no lo compartas. Si se expone, recréalo.

Con un dominio propio, crea un registro **A** que apunte a esa IP.

## 5. Entrar al servidor

En Windows (PowerShell), con la llave privada:

```powershell
icacls "$HOME\Documents\DiagnostIA-servidor\diagnostia-servidor.key" /inheritance:r /grant:r "$($env:USERNAME):R"
ssh -i "$HOME\Documents\DiagnostIA-servidor\diagnostia-servidor.key" azureuser@<IP_PUBLICA>
```

## 6. Preparar Ubuntu (una sola vez)

```bash
# Actualizaciones, y que las de seguridad se instalen solas
sudo apt update && sudo apt -y upgrade
sudo apt -y install unattended-upgrades git
sudo dpkg-reconfigure -f noninteractive unattended-upgrades

# Docker desde el repositorio oficial
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update && sudo apt -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker azureuser
```

Sal (`exit`) y vuelve a entrar para que el grupo `docker` tenga efecto.

## 7. Descargar el código

El repositorio es público, así que se clona sin llaves:

```bash
git clone https://github.com/AaronBayas/DiagnostIA.git ~/DiagnostIA
cd ~/DiagnostIA && git checkout main
```

Usa la rama que se va a publicar: `main` cuando esté todo fusionado (mientras tanto, `feat/despliegue`).

## 8. El archivo `.env` del servidor

Parte del `.env` de tu computadora y cambia solo estas líneas:

```ini
APP_ENV=production
APP_URL_PUBLICA=https://diagnostia.duckdns.org
DOMINIO=diagnostia.duckdns.org
JWT_SECRETO=<uno nuevo: python3 -c "import secrets; print(secrets.token_urlsafe(48))">
```

Lo demás (Neon, SMTP, WhatsApp, OpenAI) queda igual. Cópialo desde tu computadora sin pasar por GitHub:

```powershell
scp -i "$HOME\Documents\DiagnostIA-servidor\diagnostia-servidor.key" .env.servidor azureuser@<IP_PUBLICA>:~/DiagnostIA/.env
```

Y en el servidor: `chmod 600 ~/DiagnostIA/.env`. Borra la copia `.env.servidor` de tu computadora.

La API no arranca en producción si `JWT_SECRETO` es el de ejemplo o tiene menos de 32 caracteres, o si `APP_URL_PUBLICA` no empieza con `https://`.

## 9. Encender

Antes, comprueba que el dominio ya apunta al servidor (si no, Caddy no puede obtener el certificado):

```bash
dig +short diagnostia.duckdns.org @ns1.duckdns.org    # debe mostrar la IP de la máquina
```

```bash
cd ~/DiagnostIA
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

La primera construcción tarda varios minutos. Al arrancar, Caddy pide el certificado HTTPS (unos segundos). Abre `https://diagnostia.duckdns.org`.

Comprobaciones:

```bash
curl -s https://diagnostia.duckdns.org/api/v1/salud          # {"api":"ok","bd":"ok"}
curl -sI http://diagnostia.duckdns.org | head -3             # 308 hacia https
tail -3 ~/DiagnostIA/respaldos/registro.log                  # primer respaldo CORRECTO
```

Envía un correo de prueba (por ejemplo, "Olvidé mi contraseña"). Si no llega y el registro muestra un tiempo de espera con el SMTP, el proveedor bloquea el puerto 587: hay que enviar el correo por la API de un servicio como Brevo.

## 10. Actualizar a una versión nueva

```bash
cd ~/DiagnostIA && git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Las migraciones de la base se aplican solas al arrancar la API.

## 11. Cuidar el crédito: detener y encender

Encendida todo el mes, la máquina gasta unos 38 USD del crédito (0,05 USD por hora). Si no se va a usar durante días:

- **Detener:** en el portal, página de la máquina → **Detener**. Mientras está detenida (desasignada) no se cobra la máquina; solo el disco y la IP, que cuestan centavos.
- **Encender:** **Iniciar**. Docker arranca solo y los contenedores se levantan con él (`restart: unless-stopped`): en uno o dos minutos la página vuelve a responder.
- La IP pública es estática: se conserva al detener y encender, así que DuckDNS no cambia. Solo se pierde si se elimina el recurso de IP (`diagnostia-ip`).
- Mientras está detenida, no salen avisos ni se crean respaldos; los avisos pendientes se envían al encender.

## 12. Respaldos

Se guardan en `~/DiagnostIA/respaldos/` (7 días). Si la máquina se pierde, se pierden con ella: de vez en cuando baja una copia a tu computadora:

```powershell
scp -i "$HOME\Documents\DiagnostIA-servidor\diagnostia-servidor.key" "azureuser@<IP_PUBLICA>:~/DiagnostIA/respaldos/*.dump" .\respaldos\
```

## Publicación temporal desde tu computadora (Cloudflare Tunnel)

Sirve mientras no hay servidor: publica DiagnostIA con HTTPS desde tu equipo, sin dominio ni cuenta. Funciona solo mientras el equipo esté encendido, con Docker abierto y con Internet, y la dirección cambia cada vez que el túnel se reinicia.

```bash
# 1. Encender en modo producción con el túnel (la dirección real aún no se conoce)
DOMINIO=:80 APP_URL_PUBLICA_TUNEL=https://pendiente.invalid \
docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.tunel.yml up -d --build

# 2. Leer la dirección del túnel
docker logs diagnostia-tunel-1 2>&1 | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1

# 3. Reiniciar solo la API con esa dirección (para los enlaces de correos y WhatsApp)
DOMINIO=:80 APP_URL_PUBLICA_TUNEL=https://<la-direccion> \
docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.tunel.yml up -d --no-deps api
```

Caddy toma la IP real del usuario de la cabecera `Cf-Connecting-IP` (Cloudflare rechaza las peticiones que intentan enviarla) y descarta el `X-Forwarded-For` que mande el usuario.

Para apagarlo del todo (sus contenedores se reinician solos al abrir Docker Desktop):

```bash
DOMINIO=:80 APP_URL_PUBLICA_TUNEL=https://pendiente.invalid \
docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.tunel.yml down
```

## Después de publicar

- Los enlaces de los correos y de WhatsApp los arma el equipo que envía el aviso. Si dejas DiagnostIA encendido también en tu computadora con la misma base de Neon, algunos avisos saldrán desde allí con enlaces a `localhost`. Mientras el servidor esté publicado, apaga la copia local o pon en su `.env` la misma `APP_URL_PUBLICA` del servidor. Un mismo aviso nunca se envía dos veces: la cola bloquea cada fila al tomarla.
- Cambiar `JWT_SECRETO` cierra todas las sesiones abiertas: cada usuario vuelve a iniciar sesión.
