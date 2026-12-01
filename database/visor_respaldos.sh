#!/bin/sh
# Carga en el visor (pgAdmin) cada respaldo nuevo de /respaldos, sin tocar la base real:
#  - una base por respaldo, con su fecha en el nombre;
#  - la base "diagnostia", siempre con el ultimo respaldo;
#  - quita las bases cuyo archivo ya no existe (la API conserva solo los 7 ultimos).
# Seguro: este script borra y recrea bases, asi que solo puede apuntar al visor
[ "$PGHOST" = visor ] || { echo "Solo funciona con el visor"; exit 1; }

PATRON='^diagnostia_[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{6}$'

sql() { psql -X -q -At -v ON_ERROR_STOP=1 -d postgres -c "$1"; }

# Se restaura con un nombre provisional: en pgAdmin nunca aparece una base a medias
cargar() {
  sql 'DROP DATABASE IF EXISTS cargando WITH (FORCE)' && sql 'CREATE DATABASE cargando' || return 1
  if pg_restore --exit-on-error --no-owner --no-acl -d cargando "/respaldos/$1.dump"; then
    sql "ALTER DATABASE cargando RENAME TO \"$1\"" && echo "Cargado $1"
  else
    sql 'DROP DATABASE IF EXISTS cargando WITH (FORCE)'
    echo "No se pudo cargar $1; se reintenta"
    return 1
  fi
}

# Reemplaza el contenido en una sola transaccion, sin cerrar las conexiones de pgAdmin. Primero se extrae
# el respaldo completo: si algo falla o hay una consulta abierta, "diagnostia" queda como estaba y se reintenta.
actualizar_ultimo() {
  existe=$(sql "SELECT 1 FROM pg_database WHERE datname = 'diagnostia'")
  [ "$existe" = 1 ] || sql 'CREATE DATABASE diagnostia' || return 1
  actual=$(sql "SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname = 'diagnostia'")
  [ "$actual" = "$1" ] && return 0
  if pg_restore --no-owner --no-acl -f /tmp/ultimo.sql "/respaldos/$1.dump" &&
    { echo "SET LOCAL client_min_messages = warning; SET LOCAL lock_timeout = '10s'; DROP SCHEMA public CASCADE; CREATE SCHEMA public;" && cat /tmp/ultimo.sql; } |
    psql -X -q -o /dev/null -v ON_ERROR_STOP=1 --single-transaction -d diagnostia; then
    sql "COMMENT ON DATABASE diagnostia IS '$1'" && echo "diagnostia = $1"
  else
    echo "No se pudo actualizar diagnostia; se reintenta"
  fi
  rm -f /tmp/ultimo.sql
}

revisar() {
  bases=$(sql "SELECT datname FROM pg_database WHERE datname ~ '$PATRON'") || return
  archivos=$(ls /respaldos 2>/dev/null | sed -n 's/\.dump$//p' | grep -E "$PATRON" | sort)
  # Carpeta vacia o sin montar: no se quita nada
  [ -n "$archivos" ] || return
  for a in $archivos; do
    echo "$bases" | grep -qx "$a" || cargar "$a"
  done
  for b in $bases; do
    echo "$archivos" | grep -qx "$b" || { sql "DROP DATABASE IF EXISTS \"$b\" WITH (FORCE)" && echo "Quitado $b"; }
  done
  actualizar_ultimo "$(echo "$archivos" | tail -n 1)"
}

while true; do
  revisar
  sleep "${SEGUNDOS_VISOR:-60}"
done
