-- Base transaccional del taller (Azure SQL). Ejecutar una sola vez en una base vacía.
-- Maestras
CREATE TABLE clientes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    documento VARCHAR(15) NOT NULL UNIQUE,
    nombre NVARCHAR(120) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    telefono VARCHAR(20) NULL,
    creado DATETIME2(0) NOT NULL
);
CREATE TABLE vehiculos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    cliente_id INT NOT NULL REFERENCES clientes(id),
    placa VARCHAR(10) NOT NULL UNIQUE,
    marca NVARCHAR(40) NOT NULL,
    modelo NVARCHAR(40) NOT NULL,
    anio INT NOT NULL CHECK (anio BETWEEN 1980 AND 2100)
);
CREATE TABLE asesores (
    id INT IDENTITY(1,1) PRIMARY KEY,
    nombre NVARCHAR(120) NOT NULL
);
CREATE TABLE servicios (
    id INT IDENTITY(1,1) PRIMARY KEY,
    nombre NVARCHAR(80) NOT NULL,
    precio DECIMAL(10,2) NOT NULL CHECK (precio > 0),
    es_adicional INT NOT NULL DEFAULT 0   -- 1 = venta cruzada
);
-- Transaccionales
CREATE TABLE ordenes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    vehiculo_id INT NOT NULL REFERENCES vehiculos(id),
    asesor_id INT NOT NULL REFERENCES asesores(id),
    estado VARCHAR(12) NOT NULL CHECK (estado IN ('COTIZADA','EN_TALLER','LISTA','PAGADA','ENTREGADA','RECHAZADA')),
    notas NVARCHAR(400) NULL,
    ingreso DATETIME2(0) NOT NULL,
    entrega DATETIME2(0) NULL
);
CREATE TABLE orden_detalle (
    id INT IDENTITY(1,1) PRIMARY KEY,
    orden_id INT NOT NULL REFERENCES ordenes(id),
    servicio_id INT NOT NULL REFERENCES servicios(id),
    precio DECIMAL(10,2) NOT NULL,
    CONSTRAINT uq_detalle UNIQUE (orden_id, servicio_id)
);
CREATE TABLE pagos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    orden_id INT NOT NULL UNIQUE REFERENCES ordenes(id),
    monto DECIMAL(10,2) NOT NULL,
    medio NVARCHAR(20) NOT NULL,
    fecha DATETIME2(0) NOT NULL
);
CREATE TABLE orden_eventos (
    id INT IDENTITY(1,1) PRIMARY KEY,
    orden_id INT NOT NULL REFERENCES ordenes(id),
    estado VARCHAR(12) NOT NULL,
    quien NVARCHAR(120) NOT NULL,
    fecha DATETIME2(0) NOT NULL
);
CREATE TABLE notificaciones (
    id INT IDENTITY(1,1) PRIMARY KEY,
    orden_id INT NOT NULL REFERENCES ordenes(id),
    para VARCHAR(120) NOT NULL,
    asunto NVARCHAR(120) NOT NULL,
    mensaje NVARCHAR(600) NOT NULL,
    evento VARCHAR(12) NOT NULL,              -- paso del proceso que la disparó
    canal VARCHAR(10) NOT NULL CHECK (canal IN ('PYTHON','LOGIC_APP')),
    estado VARCHAR(10) NOT NULL CHECK (estado IN ('PENDIENTE','ENVIADO','SIMULADO','ERROR')),
    detalle NVARCHAR(200) NULL,
    fecha DATETIME2(0) NOT NULL
);
