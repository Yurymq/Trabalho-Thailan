from rest_framework import serializers
from .models import Usuario


# =========================
# CADASTRO
# =========================
class CadastroSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Usuario
        fields = ["id", "nome", "email", "password"]

    def create(self, validated_data):
        user = Usuario(
            nome=validated_data["nome"],
            email=validated_data["email"],
        )

        user.set_password(validated_data["password"])
        user.save()

        return user


# =========================
# LOGIN (DEBUG VERSION)
# =========================
class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

    def validate(self, data):
        print("\n🔥 LOGIN DEBUG - DADOS RECEBIDOS DO APP:")
        print("DATA:", data)

        email = data.get("email")
        password = data.get("password")

        print("EMAIL:", email)
        print("PASSWORD:", password)

        try:
            user = Usuario.objects.get(email=email)
        except Usuario.DoesNotExist:
            print("❌ USUÁRIO NÃO ENCONTRADO")
            raise serializers.ValidationError("Email ou senha inválidos")

        print("✅ USUÁRIO ENCONTRADO:", user.email)
        print("HASH SENHA SALVA:", user.password)
        print("CHECK PASSWORD RESULT:", user.check_password(password))

        if not user.check_password(password):
            print("❌ SENHA INCORRETA")
            raise serializers.ValidationError("Email ou senha inválidos")

        print("🚀 LOGIN OK\n")

        data["usuario"] = user
        return data

def validate(self, data):
    print("🔥 DADOS RECEBIDOS:", data)
    ...