-- Usuarios de la app. No hay contraseñas: clave guarda la identidad de Microsoft.
CREATE TABLE taller.usuarios (
    id INT IDENTITY(1,1) PRIMARY KEY,
    correo VARCHAR(120) NOT NULL UNIQUE,
    clave VARCHAR(300) NOT NULL,
    rol VARCHAR(10) NOT NULL CHECK (rol IN ('ADMIN','ASESOR')),
    nombre NVARCHAR(120) NOT NULL,
    asesor_id INT NULL REFERENCES taller.asesores(id),
    creado DATETIME2(0) NOT NULL
);
