from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from routers import sagas, transformaciones, personajes, combates, web

BASE_DIR = Path(__file__).resolve().parent

# 1. Primero se crea la app
app = FastAPI(title="Escalas de Poder - Dragon Ball Z")

# 2. Después se montan los archivos estáticos
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# 3. Luego se incluyen los routers
app.include_router(sagas.router)
app.include_router(transformaciones.router)
app.include_router(personajes.router)
app.include_router(combates.router)
app.include_router(web.router)