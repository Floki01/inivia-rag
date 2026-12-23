"""Esquema de la base de datos: tablas del esquema Postgres `content` (SQLAlchemy Core).

Es la fuente de verdad de la base. Lo usan indexing (chapter, page, chunk), y
lo usarán querying y el quiz (question, question_option).

    chapter ◄── page ◄── chunk ◄── question ◄── question_option
               (cara)  (derivado)

Versión actual SIN imágenes del PDF: solo texto. Las tablas image,
traffic_sign, exam_question y question_judgment se sacaron por ahora
(ver historial de git para recuperarlas).

Las tablas se crean con app/core/database.py → init_db().
"""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

metadata = sa.MetaData(schema="content")

chapter = sa.Table(
    "chapter", metadata,
    sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
    sa.Column("number", sa.SmallInteger, nullable=False, unique=True),
    sa.Column("title", sa.Text, nullable=False, unique=True),
)

# Transcripción a markdown de cada página del PDF (capa "procesada").
# Es cara y no determinista, así que se persiste para poder re-chunkear sin re-transcribir.
page = sa.Table(
    "page", metadata,
    sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
    sa.Column("chapter_id", sa.ForeignKey("content.chapter.id"), nullable=False, index=True),
    sa.Column("page_number", sa.SmallInteger, nullable=False, unique=True),
    sa.Column("markdown", sa.Text, nullable=False),
    # Linaje: con qué se generó la transcripción.
    sa.Column("model", sa.Text, nullable=False),
    sa.Column("prompt_version", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True),
              nullable=False, server_default=sa.func.now()),
)

# Fragmento de texto para generar preguntas. Se corta por capítulo, así que puede
# abarcar varias páginas (page_start..page_end) pero nunca dos capítulos.
# El capítulo se obtiene vía page.chapter_id.
chunk = sa.Table(
    "chunk", metadata,
    sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
    sa.Column("page_start", sa.ForeignKey("content.page.page_number", ondelete="CASCADE"),
              nullable=False, index=True),
    sa.Column("page_end", sa.ForeignKey("content.page.page_number", ondelete="CASCADE"),
              nullable=False),
    # Ruta de títulos donde cae el chunk, p. ej. "Capítulo 1: ... > Estadísticas ..."
    sa.Column("heading", sa.Text),
    sa.Column("content", sa.Text, nullable=False),
    # Embedding de "heading + content" (app/indexing/chunking/embeddings.py), para la búsqueda.
    # Si se cambia de modelo de embedding, la dimensión debe coincidir (config.embedding_dimensions).
    sa.Column("embedding", Vector(1536)),
    sa.Column("embedding_model", sa.Text),
    sa.CheckConstraint("page_end >= page_start", name="ck_chunk_page_range"),
)

# Pregunta generada a partir de UN chunk (su evidencia: páginas y ruta de títulos).
question = sa.Table(
    "question", metadata,
    sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
    # RESTRICT: no se puede borrar un chunk con preguntas (protege re-chunkear).
    sa.Column("chunk_id", sa.ForeignKey("content.chunk.id", ondelete="RESTRICT"),
              nullable=False, index=True),
    sa.Column("statement", sa.Text, nullable=False),
    sa.Column("explanation", sa.Text),
    # Nivel de Bloom con el que se pidió generar la pregunta (se confirma al revisarla).
    sa.Column("bloom_level", sa.Text, nullable=False),
    sa.Column("status", sa.Text, nullable=False, server_default="pending"),
    # Embedding de enunciado + respuesta correcta, para detectar preguntas duplicadas.
    sa.Column("embedding", Vector(1536)),
    sa.Column("embedding_model", sa.Text),
    # Linaje: con qué se generó. NULL si la pregunta se escribió a mano.
    sa.Column("model", sa.Text),
    sa.Column("prompt_version", sa.Text),
    sa.Column("created_at", sa.DateTime(timezone=True),
              nullable=False, server_default=sa.func.now()),
    sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')",
                       name="ck_question_status"),
    sa.CheckConstraint("bloom_level IN ('recordar', 'comprender', 'aplicar', 'analizar')",
                       name="ck_question_bloom_level"),
)

question_option = sa.Table(
    "question_option", metadata,
    sa.Column("id", sa.Integer, sa.Identity(always=True), primary_key=True),
    sa.Column("question_id", sa.ForeignKey("content.question.id", ondelete="CASCADE"),
              nullable=False),
    sa.Column("text", sa.Text, nullable=False),
    sa.Column("is_correct", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("position", sa.SmallInteger, nullable=False),
    sa.UniqueConstraint("question_id", "position"),
    # Índice único parcial: como máximo UNA alternativa correcta por pregunta.
    sa.Index("uq_one_correct_option", "question_id",
             unique=True, postgresql_where=sa.text("is_correct")),
)
