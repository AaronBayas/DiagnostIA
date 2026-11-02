"""Catalogo de danios comunes por tipo de equipo, danio reportado en el ticket y danio en la orden de trabajo.

- MAE_CATALOGO_DANIOS (CDA): danios frecuentes de cada tipo de equipo, para elegirlos al registrar el ingreso.
- TRA_TICKETS_SERVICIO: CDA_ID (opcional, si se eligio del catalogo) y TKT_DANIO_REPORTADO (texto que se
  guarda siempre: el nombre del catalogo o lo que escribio el tecnico cuando el danio no estaba en la lista).
- TRA_ORDENES_TRABAJO: ORT_DANIO_REPORTADO (copia del ticket al crear la version) y ORT_DANIO_ENCONTRADO
  (vacio si se confirmo el danio reportado; con texto si en la revision se encontro otro danio).
  Una version enviada no cambia su danio (se amplia la regla DG021).
- DG030: el danio elegido del catalogo debe ser del mismo tipo que el equipo del ticket.

El SQL de la seccion 8 se conserva tal cual; esta migracion lo extiende.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-02
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

CATALOGO: dict[str, list[str]] = {
    "Laptop": [
        "No enciende",
        "Pantalla rota o sin imagen",
        "Teclado dañado",
        "Batería no carga o dura poco",
        "Se calienta y se apaga",
        "Lentitud o sistema operativo dañado",
        "Virus o programas maliciosos",
        "Bisagras rotas",
        "Puerto de carga dañado",
        "Derrame de líquido",
        "Disco duro o SSD dañado",
        "Touchpad no responde",
        "Sin sonido",
        "No se conecta a Wi-Fi",
    ],
    "Impresora": [
        "No imprime",
        "Atasco de papel",
        "Impresión con franjas o manchas",
        "Cabezal obstruido",
        "No toma el papel",
        "Error de cartuchos o de tinta",
        "Fuga en el sistema de tinta continua",
        "No se conecta por Wi-Fi o USB",
        "Almohadillas saturadas (error de mantenimiento)",
        "Escáner no funciona",
        "Ruido anormal al imprimir",
    ],
    "CPU": [
        "No enciende",
        "Se reinicia o se apaga solo",
        "Pantalla azul",
        "Fuente de poder dañada",
        "Lentitud o sistema operativo dañado",
        "Virus o programas maliciosos",
        "Disco duro dañado",
        "Memoria RAM defectuosa",
        "Se calienta demasiado",
        "No da video",
        "Ventilador ruidoso",
        "Puertos USB no funcionan",
    ],
    "Monitor": [
        "No enciende",
        "No muestra imagen",
        "Parpadeo de la pantalla",
        "Líneas en la pantalla",
        "Pantalla rota",
        "Manchas o píxeles muertos",
        "Colores alterados",
        "Retroiluminación dañada",
        "Botones no responden",
        "No detecta la entrada de video",
    ],
}

# Cuerpo de FN_ORT_REGLAS (03_reglas.sql); {extra} agrega columnas que una version enviada no puede cambiar
FN_ORT_REGLAS = """
CREATE OR REPLACE FUNCTION FN_ORT_REGLAS() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado_ticket ESTADO_REPARACION;
BEGIN
  SELECT TKT_ESTADO_REPARACION INTO v_estado_ticket FROM TRA_TICKETS_SERVICIO WHERE TKT_ID = NEW.TKT_ID;

  IF TG_OP = 'INSERT' THEN
    IF v_estado_ticket NOT IN ('DIAGNOSTICO', 'EN_REPARACION') THEN
      RAISE EXCEPTION 'DG020: la orden de trabajo se crea solo en DIAGNOSTICO o EN_REPARACION' USING ERRCODE = 'check_violation';
    END IF;
    NEW.ORT_COSTO_REVISION := (SELECT CFG_COSTO_REVISION FROM MAE_CONFIGURACION_TALLER WHERE CFG_ID = 1);
    RETURN NEW;
  END IF;

  -- UPDATE: una versión enviada no cambia de contenido
  IF OLD.ORT_ESTADO_ORDEN <> 'BORRADOR' AND (
       NEW.ORT_NOMBRE_CLIENTE IS DISTINCT FROM OLD.ORT_NOMBRE_CLIENTE
    OR NEW.ORT_IDENTIFICACION_CLIENTE IS DISTINCT FROM OLD.ORT_IDENTIFICACION_CLIENTE
    OR NEW.ORT_COSTO_REVISION IS DISTINCT FROM OLD.ORT_COSTO_REVISION
    OR NEW.ORT_VERSION IS DISTINCT FROM OLD.ORT_VERSION{extra}) THEN
    RAISE EXCEPTION 'DG021: una versión enviada no se edita; crea una nueva versión' USING ERRCODE = 'check_violation';
  END IF;

  IF NEW.ORT_ESTADO_ORDEN IS DISTINCT FROM OLD.ORT_ESTADO_ORDEN THEN
    IF NOT ((OLD.ORT_ESTADO_ORDEN = 'BORRADOR' AND NEW.ORT_ESTADO_ORDEN = 'ENVIADA')
         OR (OLD.ORT_ESTADO_ORDEN = 'ENVIADA'  AND NEW.ORT_ESTADO_ORDEN IN ('ACEPTADA', 'RECHAZADA', 'REEMPLAZADA'))) THEN
      RAISE EXCEPTION 'DG022: cambio de estado de la orden no permitido (% a %)', OLD.ORT_ESTADO_ORDEN, NEW.ORT_ESTADO_ORDEN
        USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.ORT_ESTADO_ORDEN = 'ENVIADA' THEN
      IF v_estado_ticket NOT IN ('DIAGNOSTICO', 'EN_REPARACION') THEN
        RAISE EXCEPTION 'DG023: la orden se envía solo en DIAGNOSTICO o EN_REPARACION' USING ERRCODE = 'check_violation';
      END IF;
      IF NOT EXISTS (SELECT 1 FROM TRA_ORDENES_TRABAJO_DETALLE WHERE ORT_ID = NEW.ORT_ID AND ODT_ESTADO = 'ACTIVO') THEN
        RAISE EXCEPTION 'DG024: la orden necesita al menos una línea' USING ERRCODE = 'check_violation';
      END IF;
      IF NOT EXISTS (SELECT 1 FROM TRA_DIAGNOSTICOS_FINALES WHERE TKT_ID = NEW.TKT_ID AND DFI_ESTADO = 'ACTIVO') THEN
        RAISE EXCEPTION 'DG025: registra el diagnóstico final antes de enviar la orden' USING ERRCODE = 'check_violation';
      END IF;
      -- La versión anterior pendiente queda reemplazada
      UPDATE TRA_ORDENES_TRABAJO SET ORT_ESTADO_ORDEN = 'REEMPLAZADA'
       WHERE TKT_ID = NEW.TKT_ID AND ORT_ID <> NEW.ORT_ID AND ORT_ESTADO_ORDEN = 'ENVIADA';
      NEW.ORT_COSTO_REVISION := (SELECT CFG_COSTO_REVISION FROM MAE_CONFIGURACION_TALLER WHERE CFG_ID = 1);
    END IF;
  END IF;
  RETURN NEW;
END $$;
"""

EXTRA_DANIO = """
    OR NEW.ORT_DANIO_REPORTADO IS DISTINCT FROM OLD.ORT_DANIO_REPORTADO
    OR NEW.ORT_DANIO_ENCONTRADO IS DISTINCT FROM OLD.ORT_DANIO_ENCONTRADO"""


def _sql(sentencia: str) -> None:
    """Se usa el cursor de psycopg sin parametros (como en 0001) para que `%` y `:` de las funciones
    PL/pgSQL no se interpreten como parametros."""
    conexion = op.get_bind().connection.dbapi_connection
    assert conexion is not None
    with conexion.cursor() as cursor:
        cursor.execute(sentencia)


def _literal(texto: str) -> str:
    return "'" + texto.replace("'", "''") + "'"


def upgrade() -> None:
    _sql(
        """
        CREATE TABLE MAE_CATALOGO_DANIOS (
          CDA_ID BIGINT GENERATED ALWAYS AS IDENTITY,
          TDI_ID BIGINT NOT NULL,
          CDA_NOMBRE VARCHAR(120) NOT NULL CONSTRAINT CHK_CDA_NOMBRE CHECK (length(trim(CDA_NOMBRE)) > 0),
          CDA_ORDEN SMALLINT NOT NULL DEFAULT 0,
          CDA_ESTADO ESTADO_REGISTRO NOT NULL DEFAULT 'ACTIVO',
          CDA_FECHA_CREACION TIMESTAMPTZ NOT NULL DEFAULT now(),
          CDA_FECHA_ACTUALIZACION TIMESTAMPTZ NOT NULL DEFAULT now(),
          CONSTRAINT PK_MAE_CATALOGO_DANIOS PRIMARY KEY (CDA_ID),
          CONSTRAINT FK_CDA_TDI FOREIGN KEY (TDI_ID) REFERENCES MAE_TIPOS_DISPOSITIVO (TDI_ID)
        )
        """
    )
    _sql("CREATE UNIQUE INDEX UQ_CDA_TIPO_NOMBRE ON MAE_CATALOGO_DANIOS (TDI_ID, lower(CDA_NOMBRE))")
    _sql(
        "CREATE TRIGGER TRG_MAE_CATALOGO_DANIOS_FECHA_ACT BEFORE UPDATE ON MAE_CATALOGO_DANIOS "
        "FOR EACH ROW EXECUTE FUNCTION FN_FECHA_ACTUALIZACION('cda_fecha_actualizacion')"
    )
    _sql("COMMENT ON TABLE MAE_CATALOGO_DANIOS IS 'Daños comunes de cada tipo de equipo'")

    for tipo, danios in CATALOGO.items():
        valores = ", ".join(f"({_literal(nombre)}, {orden})" for orden, nombre in enumerate(danios, start=1))
        # Datos fijos de este archivo, escapados con _literal: no hay entrada externa
        _sql(
            "INSERT INTO MAE_CATALOGO_DANIOS (TDI_ID, CDA_NOMBRE, CDA_ORDEN) "  # noqa: S608
            f"SELECT T.TDI_ID, V.NOMBRE, V.ORDEN FROM (VALUES {valores}) AS V(NOMBRE, ORDEN) "
            f"JOIN MAE_TIPOS_DISPOSITIVO T ON T.TDI_NOMBRE = {_literal(tipo)}"
        )

    _sql(
        "ALTER TABLE TRA_TICKETS_SERVICIO "
        "ADD COLUMN CDA_ID BIGINT, "
        "ADD COLUMN TKT_DANIO_REPORTADO VARCHAR(255), "
        "ADD CONSTRAINT FK_TKT_CDA FOREIGN KEY (CDA_ID) REFERENCES MAE_CATALOGO_DANIOS (CDA_ID), "
        "ADD CONSTRAINT CHK_TKT_DANIO_REPORTADO CHECK "
        "((CDA_ID IS NULL OR TKT_DANIO_REPORTADO IS NOT NULL) AND "
        "(TKT_DANIO_REPORTADO IS NULL OR length(trim(TKT_DANIO_REPORTADO)) > 0))"
    )
    _sql("CREATE INDEX IDX_TKT_DANIO ON TRA_TICKETS_SERVICIO (CDA_ID)")
    _sql(
        "COMMENT ON COLUMN TRA_TICKETS_SERVICIO.TKT_DANIO_REPORTADO IS "
        "'Daño reportado al ingreso: nombre del catálogo o texto escrito por el técnico'"
    )
    _sql(
        """
        CREATE FUNCTION FN_TKT_DANIO_DEL_TIPO() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.CDA_ID IS NOT NULL AND NOT EXISTS (
              SELECT 1 FROM MAE_CATALOGO_DANIOS C JOIN MAE_DISPOSITIVOS D ON D.TDI_ID = C.TDI_ID
               WHERE C.CDA_ID = NEW.CDA_ID AND D.DIS_ID = NEW.DIS_ID) THEN
            RAISE EXCEPTION 'DG030: el daño del catálogo debe ser del mismo tipo que el equipo'
              USING ERRCODE = 'check_violation';
          END IF;
          RETURN NEW;
        END $$
        """
    )
    _sql(
        "CREATE TRIGGER TRG_TKT_DANIO_DEL_TIPO BEFORE INSERT OR UPDATE OF CDA_ID, DIS_ID ON TRA_TICKETS_SERVICIO "
        "FOR EACH ROW EXECUTE FUNCTION FN_TKT_DANIO_DEL_TIPO()"
    )

    _sql(
        "ALTER TABLE TRA_ORDENES_TRABAJO "
        "ADD COLUMN ORT_DANIO_REPORTADO VARCHAR(255), "
        "ADD COLUMN ORT_DANIO_ENCONTRADO TEXT, "
        "ADD CONSTRAINT CHK_ORT_DANIO_ENCONTRADO CHECK "
        "(ORT_DANIO_ENCONTRADO IS NULL OR length(trim(ORT_DANIO_ENCONTRADO)) > 0)"
    )
    _sql(
        "COMMENT ON COLUMN TRA_ORDENES_TRABAJO.ORT_DANIO_ENCONTRADO IS "
        "'Daño encontrado en la revisión si es distinto del reportado; vacío si se confirmó el reportado'"
    )
    _sql(FN_ORT_REGLAS.format(extra=EXTRA_DANIO))


def downgrade() -> None:
    _sql(FN_ORT_REGLAS.format(extra=""))
    _sql(
        "ALTER TABLE TRA_ORDENES_TRABAJO DROP CONSTRAINT CHK_ORT_DANIO_ENCONTRADO, "
        "DROP COLUMN ORT_DANIO_REPORTADO, DROP COLUMN ORT_DANIO_ENCONTRADO"
    )
    _sql("DROP TRIGGER TRG_TKT_DANIO_DEL_TIPO ON TRA_TICKETS_SERVICIO")
    _sql("DROP FUNCTION FN_TKT_DANIO_DEL_TIPO()")
    _sql(
        "ALTER TABLE TRA_TICKETS_SERVICIO DROP CONSTRAINT CHK_TKT_DANIO_REPORTADO, DROP CONSTRAINT FK_TKT_CDA, "
        "DROP COLUMN CDA_ID, DROP COLUMN TKT_DANIO_REPORTADO"
    )
    _sql("DROP TABLE MAE_CATALOGO_DANIOS")
