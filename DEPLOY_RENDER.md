# Despliegue en Render con SQLite

El Blueprint configura el servicio Docker `tenis-eec` con 512 MB de RAM y un disco persistente de 1 GB montado en `/var/data`. Django guarda la base en `/var/data/db.sqlite3`. Si Render conserva un `DATABASE_URL` antiguo, `SQLITE_PATH` tiene prioridad.

## Cambiar el servicio existente

1. Antes de sincronizar el Blueprint, confirma si hay datos que conservar en PostgreSQL. Si los hay, exporta la base antes de que expire y prepara y verifica la importación a SQLite antes de cambiar el servicio público. El despliegue no copia datos entre bases.
2. Cuando estés listo para el cambio, sube el Blueprint a la rama conectada a Render y revisa su sincronización. Confirma que el servicio use el plan `0.5c-512mb` y que el disco de 1 GB esté montado en `/var/data`.
3. Comprueba que funcionen el inicio de sesión, el ranking y el registro de resultados. Verifica que un dato de prueba sobreviva a un nuevo despliegue.

El contenedor aplica migraciones y configura el administrador con las variables existentes de Render. La configuración desactiva la carga automática de datos de demostración, por lo que un disco nuevo comienza sin ligas ni resultados. La base PostgreSQL anterior puede seguir apareciendo en Render tras sincronizar el Blueprint.

Para futuros anuncios, guarda los metadatos en SQLite y las imágenes en un directorio persistente o almacenamiento de objetos. Haz copias consistentes de SQLite con su API de respaldo y guarda una copia fuera del servicio.

## Fotos de jugadores con Cloudinary

1. En **Environment** del servicio Render, agrega `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` y `CLOUDINARY_API_SECRET` con los valores del plan gratuito. Usa un entorno de Cloudinary distinto para pruebas si ya tienes fotos de producción. Guarda el secreto en las variables del servicio.
2. Antes de desplegar la rama, guarda una copia consistente de `/var/data/db.sqlite3`. El despliegue ejecuta la migración `0004_jugador_foto_cloudinary`, que agrega un campo opcional para la referencia de la foto.
3. Desde **Admin → Jugadores → Editar**, selecciona una foto JPG, PNG o WebP de hasta 10 MB y pulsa **Guardar**. Comprueba que aparezca en el perfil, el ranking y la tarjeta descargable. Prueba guardar un reemplazo. Luego pulsa **Quitar foto** y **Cancelar** para verificar que se conserve la anterior. Repite con **Guardar** y comprueba que vuelvan las iniciales y se conserven el puntaje y el historial.

El navegador envía el archivo directo a Cloudinary. Allí se guarda como WebP cuadrado de 512 px y se entrega una miniatura de 96 px para el ranking. Ambas variantes se muestran en páginas públicas. Revisa **Quota Usage** en Cloudinary después de la primera semana. Si se interrumpe la confirmación después de subir un archivo, puede quedar una imagen sin vincular en Cloudinary. Las imágenes vinculadas tienen su referencia en la base, y los fallos al borrar una foto reemplazada quedan registrados en los logs del servicio.

## Referencia histórica del despliegue de demostración con PostgreSQL

En la configuración anterior, Django servía la API, el panel y la compilación de Angular, con PostgreSQL como servicio separado. Los pasos siguientes corresponden a esa configuración anterior.

## Antes de desplegar

1. Subir la rama de demostración al repositorio remoto.
2. Crear una cuenta en Render y vincular el repositorio.
3. En Render, elegir **New > Blueprint**.
4. Seleccionar el repositorio y la rama que se desea mostrar.
5. Confirmar que Render detecte `render.yaml`.

Render solicitará estas variables privadas durante la creación:

- `DJANGO_SUPERUSER_USERNAME`: nombre de acceso del administrador.
- `DJANGO_SUPERUSER_PASSWORD`: contraseña del administrador.
- `DJANGO_SUPERUSER_EMAIL`: correo opcional.

`SECRET_KEY` se genera automáticamente y `DATABASE_URL` se conecta automáticamente con PostgreSQL.

## Después del despliegue

- Aplicación: `https://<nombre-del-servicio>.onrender.com/`
- Panel Angular: `https://<nombre-del-servicio>.onrender.com/admin/`
- Django Admin: `https://<nombre-del-servicio>.onrender.com/django-admin/`
- Estado del servicio: `https://<nombre-del-servicio>.onrender.com/health/`

Las migraciones, los datos iniciales de demostración y la creación o actualización del administrador se ejecutan automáticamente al iniciar el contenedor. Los datos sólo se cargan si PostgreSQL todavía no contiene ligas.

## Datos

La imagen incluye un fixture con las ligas, jugadores y partidos preparados para la demostración. Django lo carga automáticamente si la base está vacía y lo omite si ya existen ligas.

La base PostgreSQL gratuita de Render expira a los 30 días. Es apropiada para esta demostración, no para producción permanente.

## Transferir los datos locales a PostgreSQL

Este procedimiento se realiza una vez que la base PostgreSQL y el servicio web ya fueron creados en Render.

Desde PowerShell, dentro de `backend`:

```powershell
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe manage.py dumpdata tenis --exclude tenis.auditoria --indent 2 --output demo_data.json
Remove-Item Env:PYTHONUTF8
```

En Render, abrir PostgreSQL y copiar desde **Connect** su **External Database URL**. No utilizar la URL interna desde el computador local.

```powershell
$renderDbUrl = Read-Host "External Database URL de Render"
$env:DATABASE_URL = $renderDbUrl
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py loaddata demo_data.json
.\.venv\Scripts\python.exe manage.py shell -c "from apps.tenis.models import Liga, Jugador, Partido; print({'ligas': Liga.objects.count(), 'jugadores': Jugador.objects.count(), 'partidos': Partido.objects.count()})"
Remove-Item Env:DATABASE_URL
```

La URL externa contiene la contraseña de PostgreSQL y no debe guardarse en Git, capturas ni documentación. `demo_data.json` también está ignorado por Git.

La auditoría se excluye porque sus registros apuntan a usuarios de la base SQLite local. En Render comenzará una auditoría nueva asociada al administrador creado allí.
