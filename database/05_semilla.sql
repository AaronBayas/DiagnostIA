-- Datos iniciales obligatorios (el administrador inicial se crea con el comando del backend,
-- porque la contraseña se guarda como hash argon2id)
INSERT INTO MAE_CONFIGURACION_TALLER
  (CFG_ID, CFG_NOMBRE_NEGOCIO, CFG_TELEFONO_CONTACTO, CFG_TELEFONO_WHATSAPP, CFG_CORREO_CONTACTO, CFG_DIRECCION,
   CFG_COSTO_REVISION, CFG_HORAS_EXPIRACION_CIN)
VALUES (1, 'Servitec', '0987654321', '593987654321', 'contacto@servitec.ec',
        'Av. República 412 y Naciones Unidas', 10.00, 24);

INSERT INTO MAE_TIPOS_DISPOSITIVO (TDI_NOMBRE) VALUES ('Laptop'), ('Impresora'), ('CPU'), ('Monitor');
INSERT INTO MAE_MARCAS (MAR_NOMBRE) VALUES ('Apple'), ('Dell'), ('Epson'), ('HP'), ('Lenovo'), ('Samsung'),
  ('Asus'), ('Acer'), ('Canon'), ('Brother'), ('LG');

INSERT INTO MAE_TERMINOS_CONDICIONES (TYC_VERSION, TYC_FECHA_VIGENCIA, TYC_CONTENIDO) VALUES ('1.0', now(),
'TÉRMINOS Y CONDICIONES

a) El costo por revisión y diagnóstico del equipo es de $10,00, valor que deberá cancelarse si el cliente rechaza el presupuesto de reparación enviado a su correo electrónico.
b) No se realizará ninguna reparación sin la autorización previa del cliente.
c) Si se detectan daños adicionales que generen costos extra, se informará al cliente y se solicitará su autorización antes de continuar.
d) El cliente es responsable de respaldar su información y archivos importantes antes de entregar el equipo.
e) El cliente deberá informar sobre fallas, daños físicos, golpes, humedad o reparaciones anteriores que conozca.
f) Los tiempos de reparación pueden variar según la complejidad del daño y la disponibilidad de repuestos.
g) El cliente será notificado cuando el equipo esté listo para su retiro y deberá cancelar los valores pendientes acordados.
h) Las condiciones de garantía del servicio se comunicarán al cliente según el trabajo realizado y la normativa vigente.
i) Al aceptar estas condiciones, el cliente declara haberlas leído y comprendido.');
