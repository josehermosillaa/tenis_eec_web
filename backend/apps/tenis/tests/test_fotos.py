from datetime import date
from hashlib import sha1
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.tenis.models import Categoria, Division, DivisionCategoria, InscripcionDivision, Jugador, Liga, Partido
from apps.tenis.services import cerrar_liga


@override_settings(CLOUDINARY_CLOUD_NAME="tenis-prueba", CLOUDINARY_API_KEY="clave", CLOUDINARY_API_SECRET="secreto")
class FotoJugadorTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        categoria = Categoria.objects.create(nombre="Tercera")
        cls.jugador = Jugador.objects.create(nombre="Ana", categoria=categoria)
        cls.rival = Jugador.objects.create(nombre="Beto", categoria=categoria)
        cls.liga = Liga.objects.create(
            nombre="Liga", fecha_inicio=date.today(), estado=Liga.Estado.ACTIVA, es_principal=True,
        )
        cls.division = Division.objects.create(liga=cls.liga, nombre="Tercera")
        DivisionCategoria.objects.create(division=cls.division, categoria=categoria)
        a = InscripcionDivision.objects.create(division=cls.division, jugador=cls.jugador, categoria=categoria)
        b = InscripcionDivision.objects.create(division=cls.division, jugador=cls.rival, categoria=categoria)
        Partido.objects.create(
            division=cls.division, fecha=date.today(), jugador_a=a, jugador_b=b, set_1="6/4", set_2="6/2",
        )
        cls.admin = get_user_model().objects.create_user(username="admin", is_staff=True)

    def setUp(self):
        self.foto = f"/api/admin/jugadores/{self.jugador.pk}/foto/"
        self.perfil = f"/api/jugadores/{self.jugador.pk}/perfil/"
        self.ranking = f"/api/divisiones/{self.division.pk}/ranking/"

    def recibo(self, version=1234567890):
        carga = self.client.post(self.foto, {})
        self.assertEqual(carga.status_code, 200, carga.data)
        public_id = carga.data["parametros"]["public_id"]
        firma = sha1(f"public_id={public_id}&version={version}secreto".encode()).hexdigest()
        return {"ticket": carga.data["ticket"], "public_id": public_id, "version": version, "signature": firma}

    def test_solo_staff_puede_subir_o_confirmar(self):
        self.assertEqual(self.client.post(self.foto, {}).status_code, 403)
        self.assertEqual(self.client.delete(self.foto).status_code, 403)
        normal = get_user_model().objects.create_user(username="normal")
        self.client.force_authenticate(normal)
        self.assertEqual(self.client.put(self.foto, {}).status_code, 403)
        self.assertEqual(self.client.delete(self.foto).status_code, 403)

    def test_confirma_foto_sin_cambiar_historial_ni_puntaje(self):
        antes = self.client.get(self.perfil).data
        self.assertIsNone(antes["jugador"]["foto_url"])
        self.client.force_authenticate(self.admin)
        recibo = self.recibo()
        confirmacion = self.client.put(self.foto, recibo)
        self.assertEqual(confirmacion.status_code, 200, confirmacion.data)
        # El reintento de la misma confirmación es idempotente.
        self.assertEqual(self.client.put(self.foto, recibo).status_code, 200)

        self.client.force_authenticate(None)
        despues = self.client.get(self.perfil).data
        self.assertEqual(despues["partidos"], antes["partidos"])
        self.assertEqual(despues["estadisticas"], antes["estadisticas"])
        self.assertIn(recibo["public_id"], despues["jugador"]["foto_url"])
        self.assertIsNone(self.client.get(f"/api/jugadores/{self.rival.pk}/").data["foto_url"])
        miniatura = self.client.get(self.ranking).data[0]["foto_miniatura_url"]
        self.assertIn("w_96/", miniatura)

    def test_rechaza_recibo_alterado_o_asociado_a_otro_jugador(self):
        self.client.force_authenticate(self.admin)
        recibo = self.recibo()
        self.assertEqual(self.client.put(self.foto, {**recibo, "version": 12}).status_code, 400)
        self.assertEqual(self.client.put(f"/api/admin/jugadores/{self.rival.pk}/foto/", recibo).status_code, 400)
        self.jugador.refresh_from_db()
        self.assertFalse(self.jugador.foto_cloudinary)

    def test_reemplazo_limpia_la_foto_anterior_y_no_reescribe_snapshot(self):
        self.client.force_authenticate(self.admin)
        primero = self.recibo()
        self.assertEqual(self.client.put(self.foto, primero).status_code, 200)
        cerrar_liga(self.liga, self.admin)
        snapshot = self.division.snapshots_ranking.get(es_final=True)
        datos = snapshot.datos

        segundo = self.recibo()
        with patch("apps.tenis.api.eliminar_foto_anterior") as eliminar:
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.put(self.foto, segundo).status_code, 200)
            eliminar.assert_called_once_with(f"v{primero['version']}/{primero['public_id']}")
            self.assertEqual(self.client.put(self.foto, primero).status_code, 409)

        snapshot.refresh_from_db()
        self.assertEqual(snapshot.datos, datos)
        ranking = self.client.get(self.ranking).data
        self.assertIn(segundo["public_id"], ranking[0]["foto_miniatura_url"])
        self.assertEqual(ranking[0]["puntos_totales"], datos[0]["puntos_totales"])

    def test_quitar_foto_conserva_partidos_y_rechaza_una_confirmacion_anterior(self):
        antes = self.client.get(self.perfil).data
        self.client.force_authenticate(self.admin)
        recibo = self.recibo()
        self.assertEqual(self.client.put(self.foto, recibo).status_code, 200)

        with patch("apps.tenis.api.eliminar_foto_anterior") as eliminar:
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.client.delete(self.foto).status_code, 204)
                self.assertEqual(self.client.delete(self.foto).status_code, 204)
            eliminar.assert_called_once_with(f"v{recibo['version']}/{recibo['public_id']}")
            self.assertEqual(self.client.put(self.foto, recibo).status_code, 409)

        perfil = self.client.get(self.perfil).data
        self.assertIsNone(perfil["jugador"]["foto_url"])
        self.assertIsNone(self.client.get(self.ranking).data[0]["foto_miniatura_url"])
        self.assertEqual(perfil["partidos"], antes["partidos"])
        self.assertEqual(perfil["estadisticas"], antes["estadisticas"])
