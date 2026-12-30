-- PostgreSQL ejecuta este archivo solo la primera vez que arranca (volumen vacio).
CREATE TABLE IF NOT EXISTS productos (
    id        SERIAL PRIMARY KEY,
    nombre    TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ventas (
    fecha       DATE NOT NULL,
    producto_id INTEGER NOT NULL REFERENCES productos(id),
    precio      NUMERIC(10,2) NOT NULL CHECK (precio >= 0),
    promocion   BOOLEAN NOT NULL DEFAULT FALSE,
    unidades    INTEGER NOT NULL CHECK (unidades >= 0),
    PRIMARY KEY (fecha, producto_id)
);
