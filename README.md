# ⚡ DBZ Power Scales — Rastreador de Ki (FastAPI + MySQL)

Aplicación web y API REST desarrollada exclusivamente con **FastAPI** para gestionar guerreros, sagas, transformaciones y simulaciones de combate del universo Dragon Ball Z, con persistencia en **MySQL** y despliegue en la nube con **Railway**.

## 🌐 Enlaces en Producción
* **Aplicación Web:** [https://proyecto-escalas-de-poder-cambios-nuevos-production.up.railway.app](https://proyecto-escalas-de-poder-cambios-nuevos-production.up.railway.app)
* **Documentación Interactiva (Swagger UI):** [https://proyecto-escalas-de-poder-cambios-nuevos-production.up.railway.app/docs](https://proyecto-escalas-de-poder-cambios-nuevos-production.up.railway.app/docs)

---

## 🛠️ Stack Tecnológico
* **Backend & Framework Principal:** FastAPI (Python 3.13)
* **ORM y Validación:** SQLModel + Pydantic
* **Base de Datos:** MySQL (alojada en Railway, conector `PyMySQL`)
* **Frontend:** Plantillas HTML renderizadas en servidor con Jinja2 y CSS personalizado (`static/style.css`)
* **Despliegue:** Railway + Uvicorn

---

## 🏗️ Arquitectura del Sistema

El proyecto sigue una arquitectura modular separada por responsabilidades:
* **Capa de Rutas (`routers/`):** Endpoints REST independientes por dominio (`sagas`, `transformaciones`, `personajes`, `combates`) y vistas HTML (`web`).
* **Capa de Presentación (`templates/` y `static/`):** Vistas dinámicas con herencia de plantillas (`base.html`) y estilos CSS propios sin frameworks externos.
* **Capa de Datos (`database.py`):** Modelos relacionales con SQLModel, conexión segura mediante variables de entorno (`DATABASE_URL`) y reconexión automática (`pool_pre_ping=True`).

### Diagrama Entidad-Relación (Base de Datos)

```mermaid
erDiagram
    SAGAS ||--o{ PERSONAJES : contiene
    PERSONAJES ||--o{ COMBATES : participa

    SAGAS {
        int id PK
        string nombre
        int orden_cronologico
        boolean activo
    }
    TRANSFORMACIONES {
        int id PK
        string nombre
        float multiplicador_ki
        boolean activo
    }
    PERSONAJES {
        int id PK
        string nombre
        string raza
        int ki_base
        int saga_id FK
        boolean activo
    }
    COMBATES {
        int id PK
        int personaje_atacante_id FK
        float multiplicador_atacante
        int personaje_defensor_id FK
        float multiplicador_defensor
        string ganador_nombre
        int ki_efectivo_atacante
        int ki_efectivo_defensor
        int diferencia_ki
        boolean rastreador_explota
        string mensaje_combate
        boolean activo
    }'''

---


## Project structure

'''text
fastapi-dbz/
├── routers/
│   ├── sagas.py             # CRUD de sagas
│   ├── transformaciones.py  # CRUD de transformaciones y multiplicadores
│   ├── personajes.py        # CRUD de guerreros
│   ├── combates.py          # Simulador de combates y lógica de negocio
│   └── web.py               # Rutas HTML (Jinja2)
├── static/
│   └── style.css            # Estilos CSS personalizados
├── templates/
│   ├── base.html            # Plantilla base
│   ├── index.html           # Página de inicio
│   ├── personajes.html      # Vista de guerreros
│   └── sagas.html           # Vista de sagas
├── database.py              # Configuración de MySQL, modelos SQLModel y datos semilla
├── main.py                  # Punto de entrada de FastAPI
├── Procfile                 # Comando de arranque para Railway
├── requirements.txt         # Dependencias del proyecto
└── .gitignore               # Exclusión de .env, .venv y caché

main endpoints

Método,Ruta,Descripción
GET,/,Página de inicio del sistema
GET,/personajes-web,Catálogo visual de guerreros desde MySQL
GET,/sagas-web,Listado cronológico de sagas

API REST (JSON)

Recurso,Rutas CRUD,Descripción
Sagas,"GET, POST, PUT, DELETE /sagas",Gestión de arcos cronológicos (con borrado lógico)
Transformaciones,"GET, POST, PUT, DELETE /transformaciones",Gestión de multiplicadores de Ki
Personajes,"GET, POST, PUT, DELETE /personajes",Gestión de guerreros vinculados a una saga
Combates,"GET, POST, DELETE /combates", "Simulación de batallas, cálculo de Ki efectivo y alerta de explosión de rastreador


Instalacion y ejecucion local

clonar el repositorio: git clone [https://github.com/Jacome2002/proyecto-escalas-de-poder-cambios-nuevos.git](https://github.com/Jacome2002/proyecto-escalas-de-poder-cambios-nuevos.git)

crear y activar el entorno virtual: (Git Bash): python -m venv .venv
# En Windows: source .venv/Scripts/activate

instalar dependencias: pip install -r requirements.txt

configurar variables de entorno: DATABASE_URL="mysql://usuario:contraseña@host:puerto/base_de_datos"

iniciar el servidor: uvicorn main:app --reload

accede al navegador: http://127.0.0.1:8000 o http://127.0.0.1:8000/docs

Materia: Desarrollo de software

Juan David Jácome — Ingeniería de Sistemas y Computación, Universidad Católica de Colombia.

