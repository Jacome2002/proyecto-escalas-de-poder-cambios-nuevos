import os
import uuid
from collections import Counter
from typing import Optional
from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlmodel import Session
from database import (
    engine,
    PersonajeDB,
    SagaDB,
    TransformacionDB,
    CombateDB,
    leer_personajes,
    leer_sagas,
    leer_transformaciones,
    leer_combates,
)

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory="templates")


def asegurar_columna_imagen():
    with Session(engine) as session:
        try:
            session.execute(text("ALTER TABLE personajes ADD COLUMN imagen_url VARCHAR(255) NULL"))
            session.commit()
        except Exception:
            session.rollback()


def guardar_archivo_imagen(contenido: bytes, nombre_original: str, content_type: str) -> str:
    nombre_lower = nombre_original.lower()
    if not nombre_lower.endswith((".jpg", ".jpeg", ".png")) or content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=400, detail="Solo se permiten archivos .jpg o .png")
    if len(contenido) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="El archivo supera el máximo de 2 MB")

    os.makedirs("static/uploads", exist_ok=True)
    extension = nombre_lower.split(".")[-1]
    nombre_guardado = f"{uuid.uuid4().hex}.{extension}"
    ruta_fisica = os.path.join("static", "uploads", nombre_guardado)

    with open(ruta_fisica, "wb") as f:
        f.write(contenido)

    return f"/static/uploads/{nombre_guardado}"


@router.get("/")
def panel_principal(request: Request, tab: str = "inicio", q: str = "", msg: str = ""):
    asegurar_columna_imagen()

    todos_personajes = leer_personajes()
    personajes_activos = [p for p in todos_personajes if p.get("activo", True)]
    todas_sagas = leer_sagas()
    sagas = [s for s in todas_sagas if s.get("activo", True)]
    transformaciones = [t for t in leer_transformaciones() if t.get("activo", True)]
    combates = [c for c in leer_combates() if c.get("activo", True)]

    mapa_imagenes = {}
    try:
        with Session(engine) as session:
            filas = session.execute(text("SELECT id, imagen_url FROM personajes")).all()
            mapa_imagenes = {fila[0]: fila[1] for fila in filas}
    except Exception:
        mapa_imagenes = {}

    for p in todos_personajes:
        p["imagen_url"] = mapa_imagenes.get(p["id"])

    if q.strip():
        termino = q.strip().lower()
        personajes_filtrados = [
            p for p in todos_personajes
            if termino in p["nombre"].lower() or termino in p["raza"].lower()
        ]
        tab = "personajes"
    else:
        personajes_filtrados = todos_personajes

    # --- DATOS PARA LOS 4 GRÁFICOS DEL DASHBOARD ---
    ki_lista = [p["ki_base"] for p in todos_personajes]
    ki_maximo = max(ki_lista, default=0)
    ki_promedio = int(sum(ki_lista) / len(ki_lista)) if ki_lista else 0
    mult_maximo = max([t["multiplicador_ki"] for t in transformaciones], default=1.0)
    rastreadores_explotados = sum(1 for c in combates if c.get("rastreador_explota"))

    conteo_ganadores = Counter(c.get("ganador_nombre", "N/A") for c in combates)
    ganadores_labels = list(conteo_ganadores.keys()) if conteo_ganadores else ["Sin combates"]
    ganadores_vals = list(conteo_ganadores.values()) if conteo_ganadores else [0]

    dashboard_data = {
        "ki_maximo": ki_maximo,
        "ki_promedio": ki_promedio,
        "mult_maximo": mult_maximo,
        "rastreadores_explotados": rastreadores_explotados,
        "sagas_labels": [s["nombre"] for s in sagas] or ["Sin sagas"],
        "sagas_conteo": [sum(1 for p in todos_personajes if p["saga_id"] == s["id"]) for s in sagas] or [0],
        "combates_ganadores_labels": ganadores_labels,
        "combates_ganadores_vals": ganadores_vals,
    }

    mensajes_map = {
        "p_ok": "Guerrero creado y guardado en MySQL.",
        "p_del": "Estado del guerrero actualizado en MySQL.",
        "img_ok": "Imagen guardada en el proyecto y registrada en MySQL.",
        "s_ok": "Saga creada y guardada en MySQL.",
        "s_del": "Saga eliminada correctamente.",
        "t_ok": "Transformación creada y guardada en MySQL.",
        "t_del": "Transformación eliminada correctamente.",
        "c_ok": "Combate simulado y registrado en MySQL.",
        "c_del": "Combate eliminado correctamente.",
    }

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "active_tab": tab,
            "q": q,
            "mensaje": mensajes_map.get(msg),
            "personajes": personajes_activos,
            "todos_personajes": todos_personajes,
            "personajes_filtrados": personajes_filtrados,
            "sagas": sagas,
            "todas_sagas": todas_sagas,
            "transformaciones": transformaciones,
            "combates": combates,
            "dashboard_data": dashboard_data,
        },
    )


# --- RUTAS ANTERIORES REDIRIGIDAS AL PANEL ÚNICO ---
@router.get("/personajes-web")
def redir_personajes(q: str = ""):
    return RedirectResponse(url=f"/?tab=personajes&q={q}", status_code=302)


@router.get("/sagas-web")
def redir_sagas():
    return RedirectResponse(url="/?tab=sagas", status_code=302)


@router.get("/subir-imagen-web")
def redir_subir_imagen():
    return RedirectResponse(url="/?tab=personajes", status_code=302)


# --- ACCIONES PERSONAJES E IMÁGENES ---
@router.post("/web/personajes/crear")
async def crear_personaje_web(
    nombre: str = Form(...),
    raza: str = Form(...),
    ki_base: int = Form(...),
    saga_id: int = Form(...),
    activo: bool = Form(True),
    archivo: Optional[UploadFile] = File(None),
):
    asegurar_columna_imagen()
    ruta_imagen = None
    if archivo and archivo.filename:
        contenido = await archivo.read()
        ruta_imagen = guardar_archivo_imagen(contenido, archivo.filename, archivo.content_type)

    with Session(engine) as session:
        nuevo = PersonajeDB(
            nombre=nombre.strip(),
            raza=raza.strip(),
            ki_base=ki_base,
            saga_id=saga_id,
            activo=activo,
        )
        session.add(nuevo)
        session.commit()
        session.refresh(nuevo)

        if ruta_imagen:
            session.execute(
                text("UPDATE personajes SET imagen_url = :url WHERE id = :id"),
                {"url": ruta_imagen, "id": nuevo.id},
            )
            session.commit()

    return RedirectResponse(url="/?tab=personajes&msg=p_ok", status_code=303)


@router.post("/web/personajes/estado/{personaje_id}")
def alternar_estado_personaje_web(personaje_id: int):
    with Session(engine) as session:
        personaje = session.get(PersonajeDB, personaje_id)
        if personaje:
            personaje.activo = not personaje.activo
            session.add(personaje)
            session.commit()
    return RedirectResponse(url="/?tab=personajes&msg=p_del", status_code=303)


@router.post("/web/personajes/eliminar/{personaje_id}")
def eliminar_personaje_web(personaje_id: int):
    with Session(engine) as session:
        personaje = session.get(PersonajeDB, personaje_id)
        if personaje:
            personaje.activo = False
            session.add(personaje)
            session.commit()
    return RedirectResponse(url="/?tab=personajes&msg=p_del", status_code=303)


@router.post("/subir-imagen-web")
async def procesar_subida_imagen(
    personaje_id: int = Form(...),
    archivo: UploadFile = File(...),
):
    asegurar_columna_imagen()
    contenido = await archivo.read()
    ruta_web = guardar_archivo_imagen(contenido, archivo.filename, archivo.content_type)

    with Session(engine) as session:
        personaje = session.get(PersonajeDB, personaje_id)
        if not personaje:
            raise HTTPException(status_code=404, detail="Guerrero no encontrado")
        session.execute(
            text("UPDATE personajes SET imagen_url = :url WHERE id = :id"),
            {"url": ruta_web, "id": personaje_id},
        )
        session.commit()

    return RedirectResponse(url="/?tab=personajes&msg=img_ok", status_code=303)


# --- ACCIONES SAGAS ---
@router.post("/web/sagas/crear")
def crear_saga_web(nombre: str = Form(...), orden_cronologico: int = Form(...)):
    with Session(engine) as session:
        session.add(SagaDB(nombre=nombre.strip(), orden_cronologico=orden_cronologico, activo=True))
        session.commit()
    return RedirectResponse(url="/?tab=sagas&msg=s_ok", status_code=303)


@router.post("/web/sagas/eliminar/{saga_id}")
def eliminar_saga_web(saga_id: int):
    with Session(engine) as session:
        saga = session.get(SagaDB, saga_id)
        if saga:
            saga.activo = False
            session.add(saga)
            session.commit()
    return RedirectResponse(url="/?tab=sagas&msg=s_del", status_code=303)


# --- ACCIONES TRANSFORMACIONES ---
@router.post("/web/transformaciones/crear")
def crear_transformacion_web(nombre: str = Form(...), multiplicador_ki: float = Form(...)):
    with Session(engine) as session:
        session.add(TransformacionDB(nombre=nombre.strip(), multiplicador_ki=multiplicador_ki, activo=True))
        session.commit()
    return RedirectResponse(url="/?tab=transformaciones&msg=t_ok", status_code=303)


@router.post("/web/transformaciones/eliminar/{trans_id}")
def eliminar_transformacion_web(trans_id: int):
    with Session(engine) as session:
        trans = session.get(TransformacionDB, trans_id)
        if trans:
            trans.activo = False
            session.add(trans)
            session.commit()
    return RedirectResponse(url="/?tab=transformaciones&msg=t_del", status_code=303)


# --- ACCIONES COMBATES ---
@router.post("/web/combates/crear")
def crear_combate_web(
    personaje_atacante_id: int = Form(...),
    multiplicador_atacante: float = Form(...),
    personaje_defensor_id: int = Form(...),
    multiplicador_defensor: float = Form(...),
):
    with Session(engine) as session:
        atacante = session.get(PersonajeDB, personaje_atacante_id)
        defensor = session.get(PersonajeDB, personaje_defensor_id)
        if not atacante or not defensor:
            raise HTTPException(status_code=404, detail="Guerrero no encontrado")

        ki_atk = int(atacante.ki_base * multiplicador_atacante)
        ki_def = int(defensor.ki_base * multiplicador_defensor)
        diferencia = abs(ki_atk - ki_def)
        ganador = atacante.nombre if ki_atk >= ki_def else defensor.nombre
        explota = max(ki_atk, ki_def) > 22000
        mensaje = f"¡{ganador} gana el combate con una ventaja de {diferencia:,} unidades de Ki!"
        if explota:
            mensaje += " 💥 ¡PÍIII... BUM! El rastreador ha explotado por sobrecarga de Ki."

        session.add(
            CombateDB(
                personaje_atacante_id=personaje_atacante_id,
                multiplicador_atacante=multiplicador_atacante,
                personaje_defensor_id=personaje_defensor_id,
                multiplicador_defensor=multiplicador_defensor,
                ganador_nombre=ganador,
                ki_efectivo_atacante=ki_atk,
                ki_efectivo_defensor=ki_def,
                diferencia_ki=diferencia,
                rastreador_explota=explota,
                mensaje_combate=mensaje,
                activo=True,
            )
        )
        session.commit()

    return RedirectResponse(url="/?tab=combates&msg=c_ok", status_code=303)


@router.post("/web/combates/eliminar/{combate_id}")
def eliminar_combate_web(combate_id: int):
    with Session(engine) as session:
        combate = session.get(CombateDB, combate_id)
        if combate:
            combate.activo = False
            session.add(combate)
            session.commit()
    return RedirectResponse(url="/?tab=combates&msg=c_del", status_code=303)