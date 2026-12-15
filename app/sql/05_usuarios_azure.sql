-- Usuarios de la app. La contraseña nunca se guarda: solo su hash.
CREATE TABLE taller.usuarios (
    id INT IDENTITY(1,1) PRIMARY KEY,
    correo VARCHAR(120) NOT NULL UNIQUE,
    clave VARCHAR(300) NOT NULL,
    rol VARCHAR(10) NOT NULL CHECK (rol IN ('ADMIN','CLIENTE')),
    nombre NVARCHAR(120) NOT NULL,
    cliente_id INT NULL REFERENCES taller.clientes(id),
    creado DATETIME2(0) NOT NULL
);
