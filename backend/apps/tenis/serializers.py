from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from .fotos import url_foto
from .models import (Categoria, Division, DivisionCategoria, InscripcionDivision, Jugador,
                     Liga, Partido, PuntosTorneo, Torneo)

class ModeloValidadoSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        try: return super().create(validated_data)
        except DjangoValidationError as exc: raise serializers.ValidationError(getattr(exc, "message_dict", exc.messages))
    def update(self, instance, validated_data):
        try: return super().update(instance, validated_data)
        except DjangoValidationError as exc: raise serializers.ValidationError(getattr(exc, "message_dict", exc.messages))

class CategoriaSerializer(ModeloValidadoSerializer):
    class Meta: model = Categoria; fields = ("id", "nombre")

class LigaSerializer(ModeloValidadoSerializer):
    class Meta: model = Liga; fields = ("id", "nombre", "fecha_inicio", "fecha_fin", "estado", "es_principal", "descripcion")
    read_only_fields = ("es_principal", "fecha_fin")
    def validate_estado(self, value):
        if value == Liga.Estado.CERRADA: raise serializers.ValidationError("Use la operación específica para cerrar la liga.")
        return value

class DivisionSerializer(ModeloValidadoSerializer):
    categorias = CategoriaSerializer(many=True, read_only=True)
    cantidad_inscripciones = serializers.IntegerField(source="inscripciones.count", read_only=True)
    cantidad_inscripciones_activas = serializers.SerializerMethodField()
    puede_eliminar = serializers.SerializerMethodField()
    class Meta: model = Division; fields = ("id", "liga", "nombre", "orden", "estado", "categorias", "cantidad_inscripciones", "cantidad_inscripciones_activas", "puede_eliminar")

    def get_cantidad_inscripciones_activas(self, division):
        return division.inscripciones.filter(activa=True).count()

    def get_puede_eliminar(self, division):
        return (division.liga.estado == Liga.Estado.ACTIVA and division.liga.es_principal
                and not division.inscripciones.filter(activa=True).exists()
                and not division.partidos.exists() and not division.puntos_torneo.exists()
                and not division.snapshots_ranking.exists())

class JugadorSerializer(ModeloValidadoSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre", read_only=True)
    inscripciones_activas = serializers.SerializerMethodField()
    foto_url = serializers.SerializerMethodField()
    foto_miniatura_url = serializers.SerializerMethodField()

    class Meta:
        model = Jugador
        fields = ("id", "nombre", "categoria", "categoria_nombre", "estado", "inscripciones_activas",
                  "foto_url", "foto_miniatura_url")

    def get_foto_url(self, jugador):
        return url_foto(jugador.foto_cloudinary, 512)

    def get_foto_miniatura_url(self, jugador):
        return url_foto(jugador.foto_cloudinary, 96)

    def update(self, instance, validated_data):
        for campo, valor in validated_data.items():
            setattr(instance, campo, valor)
        # Una edición de nombre, categoría o estado no debe pisar una foto recién cargada.
        if validated_data:
            instance.save(update_fields=[*validated_data, "actualizado_en"])
        instance.refresh_from_db()
        return instance

    def get_inscripciones_activas(self, jugador):
        inscripciones = jugador.inscripciones.filter(
            activa=True, division__liga__estado=Liga.Estado.ACTIVA
        ).select_related("division__liga", "categoria")
        return [{
            "id": inscripcion.pk,
            "division": inscripcion.division_id,
            "division_nombre": inscripcion.division.nombre,
            "liga_nombre": inscripcion.division.liga.nombre,
            "categoria_historica": inscripcion.categoria.nombre,
        } for inscripcion in inscripciones]

    def validate_categoria(self, categoria):
        if not self.instance or categoria.pk == self.instance.categoria_id:
            return categoria
        incompatibles = self.instance.inscripciones.filter(
            activa=True, division__liga__estado=Liga.Estado.ACTIVA
        ).exclude(division__categorias_permitidas__categoria=categoria).select_related("division__liga")
        nombres = [f"{i.division.nombre} ({i.division.liga.nombre})" for i in incompatibles]
        if nombres:
            raise serializers.ValidationError(
                "Primero debes quitar al jugador de: " + ", ".join(nombres) + "."
            )
        return categoria


class ConfirmarFotoSerializer(serializers.Serializer):
    ticket = serializers.CharField(max_length=1000)
    public_id = serializers.CharField(max_length=120)
    version = serializers.IntegerField(min_value=1, max_value=999999999999)
    signature = serializers.RegexField(r"^[a-f0-9]{40}\Z", max_length=40)

class InscripcionSerializer(ModeloValidadoSerializer):
    jugador_detalle = JugadorSerializer(source="jugador", read_only=True)
    categoria_historica = serializers.CharField(source="categoria.nombre", read_only=True)
    class Meta:
        model = InscripcionDivision
        fields = ("id", "division", "jugador", "jugador_detalle", "categoria", "categoria_historica", "activa", "inscrito_en")
        read_only_fields = ("categoria", "categoria_historica", "inscrito_en")

class InscripcionEstadoSerializer(ModeloValidadoSerializer):
    class Meta:
        model = InscripcionDivision
        fields = ("id", "activa")

    def validate_activa(self, value):
        if value:
            raise serializers.ValidationError("La reactivación debe realizarse mediante una nueva inscripción.")
        return value

class PartidoSerializer(ModeloValidadoSerializer):
    jugador_a_nombre = serializers.CharField(source="jugador_a.jugador.nombre", read_only=True)
    jugador_b_nombre = serializers.CharField(source="jugador_b.jugador.nombre", read_only=True)
    ganador_nombre = serializers.CharField(source="ganador.jugador.nombre", read_only=True)
    class Meta:
        model = Partido
        fields = ("id", "division", "fecha", "jugador_a", "jugador_a_nombre", "jugador_b", "jugador_b_nombre",
                  "set_1", "set_2", "super_tiebreak", "ganador", "ganador_nombre", "estado")
        read_only_fields = ("ganador",)

class TorneoSerializer(ModeloValidadoSerializer):
    class Meta: model = Torneo; fields = ("id", "liga", "nombre", "fecha", "descripcion", "anulado")

class PuntosTorneoSerializer(ModeloValidadoSerializer):
    class Meta: model = PuntosTorneo; fields = ("id", "torneo", "division", "inscripcion", "puntos", "anulado")

class ConfigurarCategoriasSerializer(serializers.Serializer):
    categorias = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.filter(activa=True), many=True, allow_empty=False)

class EditarDivisionSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=100)
    orden = serializers.IntegerField(min_value=1)
    categorias = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.filter(activa=True), many=True, allow_empty=False)

class InscribirSerializer(serializers.Serializer):
    jugador = serializers.PrimaryKeyRelatedField(queryset=Jugador.objects.all())

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False, write_only=True)
