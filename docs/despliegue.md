# Publicar DiagnostIA en un servidor

Guía para dejar DiagnostIA en Internet con HTTPS, en una máquina virtual gratuita de Oracle Cloud ("Always Free") con Ubuntu. Sirve igual para cualquier servidor Ubuntu con Docker (por ejemplo, Hetzner).

```
Usuario ──HTTPS──► Caddy (puertos 80 y 443, certificado automático)
                     ├─► página web compilada
                     └─► /api ─► API de DiagnostIA ──TLS──► Neon
                                   ├─► WhatsApp (Meta) y correo (SMTP)
                                   └─► respaldos/ cada día a las 22:00
```

La base de datos sigue en Neon: no se mueve nada. En el servidor solo corren la API y Caddy.

## 1. Cuenta de Oracle Cloud

1. Crea la cuenta en https://signup.cloud.oracle.com.
2. **Home Region: US East (Ashburn)**, la más cercana a Neon (`us-east-1`). No se puede cambiar después, y la máquina gratuita solo existe en esa región.
3. La tarjeta es solo para verificar. No pases la cuenta a "Pay As You Go".

## 2. Crear la máquina virtual

En la consola: menú ☰ → **Compute → Instances → Create instance**.

| Campo | Valor |
|---|---|
| Name | `diagnostia` |
| Image | **Canonical Ubuntu 24.04** (no la "Minimal") |
| Shape | **Ampere → VM.Standard.A1.Flex**, **2 OCPU y 12 GB** (dentro de lo gratuito) |
| Networking | Crear una VCN nueva con subred **pública** y **Assign a public IPv4 address** |
| SSH keys | **Generate a key pair for me** y descarga la **llave privada** (`.key`). Guárdala bien: sin ella no se entra al servidor |
| Boot volume | El de por defecto (50 GB) |

Si aparece **"Out of capacity"**, prueba otro *Availability Domain* o reintenta más tarde.

Anota la **Public IP address** de la máquina.

## 3. Abrir los puertos 80 y 443

En la página de la instancia: **Subnet → Security Lists → Default Security List → Add Ingress Rules**, tres reglas con *Source CIDR* `0.0.0.0/0`:

| Protocolo | Puerto destino | Para qué |
|---|---|---|
| TCP | 80 | Certificado y redirección a HTTPS |
| TCP | 443 | La aplicación (HTTPS) |
| UDP | 443 | HTTP/3 (opcional, más rápido) |

El puerto 22 (SSH) ya viene abierto. No abras el 8000 ni el 5432.

## 4. Nombre del servidor (DuckDNS, gratis)

1. Entra a https://www.duckdns.org e inicia sesión (GitHub o Google).
2. Crea un subdominio, por ejemplo `diagnostia` → `diagnostia.duckdns.org`.
3. En **current ip** pon la IP pública de la máquina y pulsa **update ip**.

Con un dominio propio, crea un registro **A** que apunte a esa IP.

## 5. Entrar al servidor

En Windows (PowerShell), con la llave descargada:

```powershell
icacls "C:\ruta\ssh-key.key" /inheritance:r /grant:r "$($env:USERNAME):R"
ssh -i "C:\ruta\ssh-key.key" ubuntu@<IP_PUBLICA>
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
sudo usermod -aG docker ubuntu

# Las imágenes de Oracle traen un cortafuegos que solo deja pasar SSH
sudo iptables -I INPUT -p tcp -m multiport --dports 80,443 -j ACCEPT
sudo iptables -I INPUT -p udp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

Sal (`exit`) y vuelve a entrar para que el grupo `docker` tenga efecto.

## 7. Descargar el código

El repositorio es privado. Se usa una **llave de despliegue de solo lectura**: no puede subir cambios y solo sirve para este repositorio.

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/diagnostia -C "servidor-diagnostia"
cat ~/.ssh/diagnostia.pub
```

El dueño del repositorio la agrega en GitHub: **Settings → Deploy keys → Add deploy key**, pega el texto, **sin** marcar "Allow write access".

```bash
printf 'Host github.com\n  IdentityFile ~/.ssh/diagnostia\n' >> ~/.ssh/config
git clone git@github.com:AaronBayas/DiagnostIA.git ~/DiagnostIA
cd ~/DiagnostIA && git checkout main
```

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
scp -i "C:\ruta\ssh-key.key" .env.servidor ubuntu@<IP_PUBLICA>:~/DiagnostIA/.env
```

Y en el servidor: `chmod 600 ~/DiagnostIA/.env`.

La API no arranca en producción si `JWT_SECRETO` es el de ejemplo o tiene menos de 32 caracteres, o si `APP_URL_PUBLICA` no empieza con `https://`.

## 9. Encender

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

## 11. Respaldos

Se guardan en `~/DiagnostIA/respaldos/` (7 días). Si la máquina se pierde, se pierden con ella: de vez en cuando baja una copia a tu computadora:

```powershell
scp -i "C:\ruta\ssh-key.key" "ubuntu@<IP_PUBLICA>:~/DiagnostIA/respaldos/*.dump" .\respaldos\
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

Caddy toma la IP real del usuario de la cabecera `Cf-Connecting-IP` (Cloudflare rechaza las peticiones que intentan enviarla) y descarta el `X-Forwarded-For` que mande el usuario. Para volver al modo de desarrollo: `docker compose up -d`.

## Después de publicar

- Los enlaces de los correos y de WhatsApp los arma el equipo que envía el aviso. Si dejas DiagnostIA encendido también en tu computadora con la misma base de Neon, algunos avisos saldrán desde allí con enlaces a `localhost`. Mientras el servidor esté publicado, apaga la copia local o pon en su `.env` la misma `APP_URL_PUBLICA` del servidor. Un mismo aviso nunca se envía dos veces: la cola bloquea cada fila al tomarla.
- Cambiar `JWT_SECRETO` cierra todas las sesiones abiertas: cada usuario vuelve a iniciar sesión.
