from fastapi import APIRouter, Request
from templating import templates
from database import leer_personajes, leer_sagas

router = APIRouter(include_in_schema=True)


@router.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "Inicio - Rastreador de Ki"
        }
    )


@router.get("/personajes-web")
def personajes_page(request: Request):
    personajes = [p for p in leer_personajes() if p["activo"]]
    return templates.TemplateResponse(
        request=request,
        name="personajes.html",
        context={
            "personajes": personajes,
            "title": "Guerreros Registrados"
        }
    )


@router.get("/sagas-web")
def sagas_page(request: Request):
    sagas = [s for s in leer_sagas() if s["activo"]]
    return templates.TemplateResponse(
        request=request,
        name="sagas.html",
        context={
            "sagas": sagas,
            "title": "Sagas de Dragon Ball"
        }
    )