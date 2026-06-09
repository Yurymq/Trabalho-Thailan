from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from registros.views import (
    VeiculoViewSet,
    RegistroViewSet
)

router = DefaultRouter()

router.register(
    r'veiculos',
    VeiculoViewSet,
    basename='veiculos'
)

router.register(
    r'registros',
    RegistroViewSet,
    basename='registros'
)

urlpatterns = [
    path(
        'admin/',
        admin.site.urls
    ),

    path(
        'api/',
        include(router.urls)
    ),

    path(
        'api/',
        include('usuarios.urls')
    ),
]