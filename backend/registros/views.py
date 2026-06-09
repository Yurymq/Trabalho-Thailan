from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from .models import Veiculo, Registro
from .serializers import VeiculoSerializer, RegistroSerializer
import requests


class VeiculoViewSet(viewsets.ModelViewSet):
    queryset = Veiculo.objects.all()
    serializer_class = VeiculoSerializer


class RegistroViewSet(viewsets.ModelViewSet):
    queryset = Registro.objects.all().order_by('-entrada')
    serializer_class = RegistroSerializer

    def perform_create(self, serializer):
        serializer.save(operador=self.request.user)

    @action(detail=False, methods=['post'], url_path='entrada')
    def registrar_entrada(self, request):
        placa = request.data.get('placa', '').upper().strip()
        colaborador = request.data.get('colaborador', '')
        foto = request.FILES.get('foto')

        if not placa:
            return Response(
                {"error": "Placa é obrigatória."},
                status=status.HTTP_400_BAD_REQUEST
            )

        veiculo, _ = Veiculo.objects.get_or_create(placa=placa)

        if colaborador:
            veiculo.colaborador = colaborador

        if foto:
            veiculo.foto = foto

        veiculo.save()

        if Registro.objects.filter(
            veiculo=veiculo,
            saida__isnull=True
        ).exists():
            return Response(
                {"error": "Este veículo já possui uma entrada ativa."},
                status=status.HTTP_400_BAD_REQUEST
            )

        registro = Registro.objects.create(
            veiculo=veiculo,
            entrada=timezone.now()
        )

        return Response(
            RegistroSerializer(registro).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['post'], url_path='saida')
    def registrar_saida(self, request):
        placa = request.data.get('placa', '').upper().strip()

        try:
            veiculo = Veiculo.objects.get(placa=placa)

            registro = Registro.objects.get(
                veiculo=veiculo,
                saida__isnull=True
            )

        except (Veiculo.DoesNotExist, Registro.DoesNotExist):
            return Response(
                {"error": "Veículo com entrada ativa não encontrado."},
                status=status.HTTP_404_NOT_FOUND
            )

        registro.saida = timezone.now()
        registro.save()

        return Response(
            RegistroSerializer(registro).data,
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'], url_path='dashboard')
    def dashboard_stats(self, request):
        veiculos_estacionados = Registro.objects.filter(
            saida__isnull=True
        ).count()

        vagas_totais = 50

        return Response({
            "veiculos_estacionados": veiculos_estacionados,
            "vagas_ocupadas": veiculos_estacionados,
            "vagas_livres": max(
                0,
                vagas_totais - veiculos_estacionados
            ),
            "ultimos_registros": RegistroSerializer(
                Registro.objects.all().order_by('-entrada')[:5],
                many=True
            ).data
        })

    @action(detail=False, methods=['post'], url_path='ocr')
    def processar_ocr(self, request):
        foto = request.FILES.get('foto')

        if not foto:
            return Response(
                {"error": "Nenhuma imagem enviada."},
                status=status.HTTP_400_BAD_REQUEST
            )

        token = "d278d7549460d80756786a8a6eddd05dc1e9ebd5"

        try:
            response = requests.post(
                "https://api.platerecognizer.com/v1/plate-reader/",
                files={
                    "upload": foto
                },
                headers={
                    "Authorization": f"Token {token}"
                }
            )

            res_data = response.json()

            if not res_data or not res_data.get("results"):
                return Response(
                    {"error": "Não foi possível detectar a placa."},
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY
                )

            placa = (
                res_data["results"][0]["plate"]
                .upper()
                .replace(" ", "")
            )

            return Response(
                {
                    "placa": placa
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )