import hashlib
import hmac
import json
import logging
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from django.conf import settings
from django.core import signing
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import APIException, ValidationError


logger = logging.getLogger(__name__)
SALT_CARGA = "tenis.foto-jugador-v2"
DURACION_CARGA = 3600


class CloudinarySinConfigurar(APIException):
    status_code = 503
    default_detail = "La carga de fotos todavía no está configurada."


def _cloud_name():
    nombre = settings.CLOUDINARY_CLOUD_NAME
    return nombre if re.fullmatch(r"[A-Za-z0-9_-]+", nombre) else ""


def _api_url(operacion):
    nombre = _cloud_name()
    if not (nombre and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET):
        raise CloudinarySinConfigurar()
    return f"https://api.cloudinary.com/v1_1/{nombre}/image/{operacion}"


def _firma(parametros):
    datos = "&".join(f"{clave}={valor}" for clave, valor in sorted(parametros.items()))
    return hashlib.sha1((datos + settings.CLOUDINARY_API_SECRET).encode()).hexdigest()


def preparar_carga(jugador, usuario):
    url = _api_url("upload")
    public_id = f"tenis-eec/jugadores/{jugador.pk}/{uuid4().hex}"
    parametros = {
        "allowed_formats": "jpg,jpeg,png,webp",
        "overwrite": "false",
        "public_id": public_id,
        "timestamp": str(int(time.time())),
        "transformation": "c_fill,g_auto,h_512,w_512/f_webp,q_80",
    }
    ticket = signing.dumps({
        "usuario": usuario.pk, "jugador": jugador.pk, "cloud": _cloud_name(),
        "public_id": public_id, "anterior": jugador.foto_cloudinary,
        "revision": jugador.actualizado_en.isoformat(),
    }, salt=SALT_CARGA)
    return {
        "url": url,
        "ticket": ticket,
        "parametros": {**parametros, "api_key": settings.CLOUDINARY_API_KEY, "signature": _firma(parametros)},
    }


def verificar_carga(jugador, usuario, ticket, public_id, version, firma):
    _api_url("upload")
    try:
        carga = signing.loads(ticket, salt=SALT_CARGA, max_age=DURACION_CARGA)
    except signing.BadSignature as exc:
        raise ValidationError("La autorización para subir esta foto venció o es inválida.") from exc

    if (carga["usuario"], carga["jugador"], carga["cloud"], carga["public_id"]) != (
        usuario.pk, jugador.pk, _cloud_name(), public_id,
    ):
        raise ValidationError("La carga no corresponde a este jugador.")

    esperada = _firma({"public_id": public_id, "version": version})
    if not hmac.compare_digest(esperada, firma):
        raise ValidationError("No se pudo verificar la confirmación de Cloudinary.")
    return carga["anterior"], parse_datetime(carga["revision"]), f"v{version}/{public_id}"


def url_foto(referencia, tamano):
    nombre = _cloud_name()
    if not nombre or not referencia:
        return None
    transformacion = "f_auto/q_auto"
    if tamano == 96:
        transformacion = f"c_scale,w_96/{transformacion}"
    return f"https://res.cloudinary.com/{nombre}/image/upload/{transformacion}/{referencia}.webp"


def eliminar_foto_anterior(referencia):
    public_id = referencia.split("/", 1)[1]
    parametros = {"public_id": public_id, "invalidate": "true", "timestamp": str(int(time.time()))}
    cuerpo = urlencode({**parametros, "api_key": settings.CLOUDINARY_API_KEY, "signature": _firma(parametros)})
    try:
        with urlopen(Request(_api_url("destroy"), data=cuerpo.encode()), timeout=5) as respuesta:
            if json.load(respuesta).get("result") in {"ok", "not found"}:
                return
    except (OSError, ValueError, CloudinarySinConfigurar):
        logger.warning("No se pudo borrar la foto anterior de Cloudinary: %s", public_id, exc_info=True)
        return
    logger.warning("Cloudinary no confirmó el borrado de la foto anterior: %s", public_id)
