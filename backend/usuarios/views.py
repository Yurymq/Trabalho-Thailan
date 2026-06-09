from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import CadastroSerializer, LoginSerializer


@api_view(["POST"])
def cadastro(request):
    serializer = CadastroSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()
        return Response(
            {"mensagem": "Usuário criado com sucesso"},
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def login(request):
    serializer = LoginSerializer(data=request.data)

    if serializer.is_valid():
        usuario = serializer.validated_data["usuario"]

        return Response({
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
        })

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)