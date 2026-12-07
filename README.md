# Ranking General de Tenis

Primera etapa del sistema web que migra la lógica de `legacy/codigo.gs` a Django. Incluye ligas con múltiples divisiones, inscripciones con categoría histórica y ranking independiente por división. Angular se inicia en una etapa posterior.

## Requisitos

- Python 3.11 o superior
- Django 5.2 LTS
- SQLite3 (incluido con Python)

## Instalación y ejecución

En PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

El administrador Django queda en `http://127.0.0.1:8000/django-admin/` y la API bajo `http://127.0.0.1:8000/api/`.

En otra terminal, inicia Angular:

```powershell
cd frontend
npm install
npm start
```

La interfaz queda en `http://localhost:4200/`; el servidor de desarrollo redirige `/api` a Django mediante `proxy.conf.json`.

### Fotos de jugadores en local

Si todavía no existe `backend/.env`, copia `backend/.env.example` como `backend/.env`. Completa `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` y `CLOUDINARY_API_SECRET` con los datos de tu entorno de Cloudinary para pruebas. El archivo `.env` está excluido de Git y Docker. Django lo carga al arrancar en local y da prioridad a las variables ya presentes en el entorno.

Instala las dependencias, aplica las migraciones y reinicia Django si ya estaba ejecutándose. Desde `http://localhost:4200/admin/`, entra a **Jugadores → Editar**, selecciona una foto de prueba y pulsa **Guardar**. Comprueba que aparezca en el ranking y en el perfil. Luego selecciona otra foto y pulsa **Cancelar** para verificar que se conserve la anterior.

Para integrar el cambio, sube `feature/up-image` y abre el PR con destino a `test`. Si la rama `test` tiene un servicio propio en Render, configura allí las tres variables una vez desde **Environment**. Consulta [DEPLOY_RENDER.md](DEPLOY_RENDER.md#fotos-de-jugadores-con-cloudinary) para validar el despliegue.

## Pruebas

```powershell
cd backend
python manage.py test
```

Las pruebas cubren reglas deportivas, aislamiento de rankings, operaciones transaccionales, snapshots, auditoría, endpoints públicos, permisos administrativos, login de sesión, rotación CSRF y respuestas de validación.

## Arquitectura

El dominio vive en `apps.tenis`. Los validadores y el ranking están en `services.py`; cada cálculo recibe una división explícita y nunca mezcla datos de otras divisiones o ligas.

Consulta [PLAN.md](PLAN.md) para el análisis del legado, diferencias y siguientes etapas.
