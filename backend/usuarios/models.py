from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin
)


class UsuarioManager(BaseUserManager):

    def create_user(self, email, nome, password=None):

        if not email:
            raise ValueError(
                "O usuário precisa de um email válido."
            )

        email = self.normalize_email(email)

        user = self.model(
            email=email,
            nome=nome
        )

        user.set_password(password)

        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        email,
        nome,
        password=None
    ):

        user = self.create_user(
            email,
            nome,
            password
        )

        user.is_staff = True
        user.is_superuser = True

        user.save(using=self._db)

        return user


class Usuario(
    AbstractBaseUser,
    PermissionsMixin
):

    nome = models.CharField(
        max_length=150
    )

    email = models.EmailField(
        unique=True
    )

    is_active = models.BooleanField(
        default=True
    )

    is_staff = models.BooleanField(
        default=False
    )

    objects = UsuarioManager()

    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = ["nome"]

    def __str__(self):
        return self.email