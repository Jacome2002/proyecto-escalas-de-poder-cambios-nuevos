import os
from typing import List, Dict, Optional
from dotenv import load_dotenv
from sqlmodel import SQLModel, Field, create_engine, Session, select

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("Falta la variable DATABASE_URL en el archivo .env")

# SQLAlchemy/SQLModel requiere el driver pymysql para MySQL
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)

# --- MODELOS DE TABLAS SQLMODEL ---
class SagaDB(SQLModel, table=True):
    __tablename__ = "sagas"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100)
    orden_cronologico: int
    activo: bool = True

class TransformacionDB(SQLModel, table=True):
    __tablename__ = "transformaciones"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100)
    multiplicador_ki: float
    activo: bool = True

class PersonajeDB(SQLModel, table=True):
    __tablename__ = "personajes"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100)
    raza: str = Field(max_length=50)
    ki_base: int
    saga_id: int
    activo: bool = True
    imagen_url: Optional[str] = Field(default=None, max_length=255)

class CombateDB(SQLModel, table=True):
    __tablename__ = "combates"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    personaje_atacante_id: int
    multiplicador_atacante: float
    personaje_defensor_id: int
    multiplicador_defensor: float
    ganador_nombre: str = Field(max_length=100)
    ki_efectivo_atacante: int
    ki_efectivo_defensor: int
    diferencia_ki: int
    rastreador_explota: bool
    mensaje_combate: str = Field(max_length=500)
    activo: bool = True


def inicializar_db():
    """Crea las tablas en MySQL e inserta datos semilla si están vacías."""
    SQLModel.metadata.create_all(engine)
    from sqlalchemy import text
    with Session(engine) as session:
        try:
            session.exec(text("ALTER TABLE personajes ADD COLUMN imagen_url VARCHAR(255) NULL"))
            session.commit()
        except Exception:
            session.rollback()
    with Session(engine) as session:
        if not session.exec(select(SagaDB)).first():
            session.add_all([
                SagaDB(id=1, nombre="Saga Saiyajin", orden_cronologico=1, activo=True),
                SagaDB(id=2, nombre="Saga de Freezer", orden_cronologico=2, activo=True),
                SagaDB(id=3, nombre="Saga de Cell", orden_cronologico=3, activo=True),
            ])
        if not session.exec(select(TransformacionDB)).first():
            session.add_all([
                TransformacionDB(id=1, nombre="Kaio-ken x2", multiplicador_ki=2.0, activo=True),
                TransformacionDB(id=2, nombre="Kaio-ken x4", multiplicador_ki=4.0, activo=True),
                TransformacionDB(id=3, nombre="Super Saiyajin", multiplicador_ki=50.0, activo=True),
            ])
        if not session.exec(select(PersonajeDB)).first():
            session.add_all([
                PersonajeDB(id=1, nombre="Goku", raza="Saiyajin", ki_base=416, saga_id=1, activo=True),
                PersonajeDB(id=2, nombre="Vegeta", raza="Saiyajin", ki_base=18000, saga_id=1, activo=True),
                PersonajeDB(id=3, nombre="Raditz", raza="Saiyajin", ki_base=1500, saga_id=1, activo=False),
                PersonajeDB(id=4, nombre="Nappa", raza="Saiyajin", ki_base=4000, saga_id=1, activo=True),
            ])
        if not session.exec(select(CombateDB)).first():
            session.add(
                CombateDB(
                    id=1, personaje_atacante_id=1, multiplicador_atacante=60.0,
                    personaje_defensor_id=2, multiplicador_defensor=1.0,
                    ganador_nombre="Goku", ki_efectivo_atacante=24960,
                    ki_efectivo_defensor=18000, diferencia_ki=6960,
                    rastreador_explota=True,
                    mensaje_combate="¡Goku gana el combate con una ventaja de 6,960 unidades de Ki! 💥 ¡PÍIII... BUM! El rastreador ha explotado por sobrecarga de Ki.",
                    activo=True
                )
            )
        session.commit()


# Inicializa al arrancar
inicializar_db()


# --- FUNCIONES COMPATIBLES CON TUS ROUTERS ---
def leer_sagas() -> List[Dict]:
    with Session(engine) as session:
        return [s.model_dump() for s in session.exec(select(SagaDB)).all()]

def escribir_sagas(sagas: List[Dict]):
    with Session(engine) as session:
        for s in sagas:
            session.merge(SagaDB(**s))
        session.commit()

def leer_transformaciones() -> List[Dict]:
    with Session(engine) as session:
        return [t.model_dump() for t in session.exec(select(TransformacionDB)).all()]

def escribir_transformaciones(trans: List[Dict]):
    with Session(engine) as session:
        for t in trans:
            session.merge(TransformacionDB(**t))
        session.commit()

def leer_personajes() -> List[Dict]:
    with Session(engine) as session:
        return [p.model_dump() for p in session.exec(select(PersonajeDB)).all()]

def escribir_personajes(personajes: List[Dict]):
    with Session(engine) as session:
        for p in personajes:
            session.merge(PersonajeDB(**p))
        session.commit()

def leer_combates() -> List[Dict]:
    with Session(engine) as session:
        return [c.model_dump() for c in session.exec(select(CombateDB)).all()]

def escribir_combates(combates: List[Dict]):
    with Session(engine) as session:
        for c in combates:
            session.merge(CombateDB(**c))
        session.commit()