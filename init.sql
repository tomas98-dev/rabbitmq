
CREATE TABLE cursos (
    id                SERIAL PRIMARY KEY,
    nombre            VARCHAR(150) NOT NULL,
    docente           VARCHAR(100) NOT NULL,
    horario           VARCHAR(50)  NOT NULL,
    cupos_disponibles INTEGER      NOT NULL CHECK (cupos_disponibles >= 0)
);

CREATE TABLE inscripciones (
    id                UUID PRIMARY KEY,                 
    curso_id          INTEGER     NOT NULL REFERENCES cursos(id),
    codigo_estudiante VARCHAR(20) NOT NULL,
    fecha_registro    TIMESTAMP   NOT NULL DEFAULT now()
);


INSERT INTO cursos (nombre, docente, horario, cupos_disponibles) VALUES
    ('Compiladores y Lenguajes Formales',  'Dr. Martin Echevarria', 'Lun 09:00-11:00', 3),
    ('Redes de Computadoras',              'Ing. Carla Montenegro', 'Mie 14:00-16:00', 2),
    ('Sistemas Operativos',                'Mg. Eduardo Farias',    'Vie 10:00-12:00', 0);

-- Estado inicial
SELECT * FROM cursos ORDER BY id;
SELECT * FROM inscripciones ORDER BY fecha_registro;
