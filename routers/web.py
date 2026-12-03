import os
import uuid
from collections import Counter
from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlmodel import Session
from database import (
    engine,
    PersonajeDB,
    leer_personajes,
    leer_sagas,
    leer_transformaciones,
    leer_combates,
)

router = APIRouter(include_in_schema=True)
templates = Jinja2Templates(directory="templates")


@router.get("/")
def home(request: Request):
    personajes = [p for p in leer_personajes() if p.get("activo", True)]
    sagas = [s for s in leer_sagas() if s.get("activo", True)]
    transformaciones = [t for t in leer_transformaciones() if t.get("activo", True)]
    combates = [c for c in leer_combates() if c.get("activo", True)]

    total_p = len(personajes)
    conteo_razas = Counter(p.get("raza", "Desconocida") for p in personajes)
    max_val = max(conteo_razas.values(), default=1)

    razas_stats = [
        {
            "raza": raza,
            "cantidad": cant,
            "porcentaje": int((cant / max_val) * 100),
        }
        for raza, cant in conteo_razas.most_common()
    ]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "DBZ Scales - Inicio",
            "total_personajes": total_p,
            "total_sagas": len(sagas),
            "total_transformaciones": len(transformaciones),
            "total_combates": len(combates),
            "razas_stats": razas_stats,
        },
    )


@router.get("/personajes-web")
def personajes_page(request: Request, q: str = ""):
    personajes = [p for p in leer_personajes() if p.get("activo", True)]
    if q.strip():
        termino = q.strip().lower()
        personajes = [
            p for p in personajes
            if termino in p["nombre"].lower() or termino in p["raza"].lower()
        ]
    return templates.TemplateResponse(
        request=request,
        name="personajes.html",
        context={
            "personajes": personajes,
            "title": "Guerreros Registrados",
            "q": q,
        },
    )


@router.get("/sagas-web")
def sagas_page(request: Request):
    sagas = [s for s in leer_sagas() if s.get("activo", True)]
    return templates.TemplateResponse(
        request=request,
        name="sagas.html",
        context={
            "sagas": sagas,
            "title": "Sagas de Dragon Ball",
        },
    )


@router.get("/subir-imagen-web")
def vista_subir_imagen(request: Request, ok: int = 0):
    personajes = [p for p in leer_personajes() if p.get("activo", True)]
    mensaje = "Imagen guardada en el proyecto y registrada en la base de datos." if ok == 1 else None
    return templates.TemplateResponse(
        request=request,
        name="subir_imagen.html",
        context={
            "personajes": personajes,
            "mensaje": mensaje,
            "title": "Subir Imagen - DBZ Scales",
        },
    )


@router.post("/subir-imagen-web")
async def procesar_subida_imagen(
    personaje_id: int = Form(...),
    archivo: UploadFile = File(...),
):
    nombre_original = archivo.filename.lower()
    if not nombre_original.endswith((".jpg", ".jpeg", ".png")) or archivo.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=400, detail="Solo se permiten archivos .jpg o .png")

    contenido = await archivo.read()
    if len(contenido) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="El archivo supera el máximo de 2 MB")

    os.makedirs("static/uploads", exist_ok=True)
    extension = nombre_original.split(".")[-1]
    nombre_guardado = f"{uuid.uuid4().hex}.{extension}"
    ruta_fisica = os.path.join("static", "uploads", nombre_guardado)

    with open(ruta_fisica, "wb") as f:
        f.write(contenido)

    with Session(engine) as session:
        try:
            session.exec(text("ALTER TABLE personajes ADD COLUMN imagen_url VARCHAR(255) NULL"))
            session.commit()
        except Exception:
            session.rollback()

        personaje = session.get(PersonajeDB, personaje_id)
        if not personaje:
            raise HTTPException(status_code=404, detail="Guerrero no encontrado")
        personaje.imagen_url = f"/static/uploads/{nombre_guardado}"
        session.add(personaje)
        session.commit()

    return RedirectResponse(url="/subir-imagen-web?ok=1", status_code=303)