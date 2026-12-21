-- Se ejecuta una sola vez, al crear la base por primera vez (volumen vacío).
-- Activa pgvector: habilita el tipo VECTOR y los operadores <=>, <->, <#>.
CREATE EXTENSION IF NOT EXISTS vector;
