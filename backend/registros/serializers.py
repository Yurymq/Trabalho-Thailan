from rest_framework import serializers
from .models import Veiculo, Registro
from usuarios.models import Usuario

class UsuarioResumidoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ['id', 'nome', 'email']

class VeiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = '__all__'

class RegistroSerializer(serializers.ModelSerializer):
    veiculo_detalhe = VeiculoSerializer(source='veiculo', read_only=True)
    operador_detalhe = UsuarioResumidoSerializer(source='operador', read_only=True)
    permanencia_str = serializers.SerializerMethodField()

    class Meta:
        model = Registro
        fields = ['id', 'veiculo', 'veiculo_detalhe', 'operador', 'operador_detalhe', 'entrada', 'saida', 'permanencia', 'permanencia_str']
        read_only_fields = ['operador', 'permanencia']

    def get_permanencia_str(self, obj):
        if obj.permanencia:
            horas, resto = divmod(obj.permanencia.total_seconds(), 3600)
            minutos, _ = divmod(resto, 60)
            return f"{int(horas)}h {int(minutos)}m"
        return None
