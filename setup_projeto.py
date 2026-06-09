import os

# Definição da estrutura de arquivos e seus respectivos conteúdos
arquivos = {
    # BACKEND
    "backend/requirements.txt": """django==5.0.6
djangorestframework==3.15.1
djangorestframework-simplejwt==5.3.1
django-cors-headers==4.3.1
pillow==10.3.0
requests==2.31.0""",

    "backend/api/settings.py": """import os
from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'django-insecure-sua-chave-secreta-aqui'
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'usuarios',
    'registros',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'api.urls'
CORS_ALLOW_ALL_ORIGINS = True

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_USER_MODEL = 'usuarios.Usuario'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
STATIC_URL = 'static/'
""",

    "backend/usuarios/models.py": """from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin

class UsuarioManager(BaseUserManager):
    def create_user(self, email, nome, password=None):
        if not email:
            raise ValueError('O usuário precisa de um email válido.')
        email = self.normalize_email(email)
        user = self.model(email=email, nome=nome)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, nome, password=None):
        user = self.create_user(email, nome, password)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user

class Usuario(AbstractBaseUser, PermissionsMixin):
    nome = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UsuarioManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nome']

    def __str__(self):
        return self.email
""",

    "backend/registros/models.py": """from django.db import models
from django.conf import settings
from django.utils import timezone

class Veiculo(models.Model):
    placa = models.CharField(max_length=10, unique=True)
    foto = models.ImageField(upload_to='veiculos/', blank=True, null=True)
    colaborador = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.placa

class Registro(models.Model):
    veiculo = models.ForeignKey(Veiculo, on_delete=models.CASCADE, related_name='registros')
    operador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    entrada = models.DateTimeField(default=timezone.now)
    saida = models.DateTimeField(null=True, blank=True)
    permanencia = models.DurationField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.saida and self.entrada:
            self.permanencia = self.saida - self.entrada
        super().save(*args, **kwargs)
""",

    "backend/registros/serializers.py": """from rest_framework import serializers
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
""",

    "backend/registros/views.py": """from rest_framework import viewsets, status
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
            return Response({"error": "Placa é obrigatória."}, status=status.HTTP_400_BAD_REQUEST)

        veiculo, _ = Veiculo.objects.get_or_create(placa=placa)
        if colaborador:
            veiculo.colaborador = colaborador
        if foto:
            veiculo.foto = foto
        veiculo.save()

        if Registro.objects.filter(veiculo=veiculo, saida__isnull=True).exists():
            return Response({"error": "Este veículo já possui uma entrada ativa."}, status=status.HTTP_400_BAD_REQUEST)

        registro = Registro.objects.create(
            veiculo=veiculo,
            operador=request.user,
            entrada=timezone.now()
        )
        return Response(RegistroSerializer(registro).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='saida')
    def registrar_saida(self, request):
        placa = request.data.get('placa', '').upper().strip()
        
        try:
            veiculo = Veiculo.objects.get(placa=placa)
            registro = Registro.objects.get(veiculo=veiculo, saida__isnull=True)
        except (Veiculo.DoesNotExist, Registro.DoesNotExist):
            return Response({"error": "Veículo com entrada ativa não encontrado."}, status=status.HTTP_404_NOT_FOUND)

        registro.saida = timezone.now()
        registro.save()
        return Response(RegistroSerializer(registro).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='dashboard')
    def dashboard_stats(self, request):
        veiculos_estacionados = Registro.objects.filter(saida__isnull=True).count()
        vagas_totais = 50
        
        return Response({
            "veiculos_estacionados": veiculos_estacionados,
            "vagas_ocupadas": veiculos_estacionados,
            "vagas_livres": max(0, vagas_totais - veiculos_estacionados),
            "ultimos_registros": RegistroSerializer(Registro.objects.all().order_by('-entrada')[:5], many=True).data
        })

    @action(detail=False, methods=['post'], url_path='ocr')
    def processar_ocr(self, request):
        foto = request.FILES.get('foto')
        if not foto:
            return Response({"error": "Nenhuma imagem enviada."}, status=status.HTTP_400_BAD_REQUEST)
        
        token = "SEU_PLATE_RECOGNIZER_TOKEN_AQUI"
        try:
            response = requests.post(
                'https://api.platerecognizer.com/v1/plate-reader/',
                files={'upload': foto},
                headers={'Authorization': f'Token {token}'}
            )
            res_data = response.json()
            if response.status_code in [200, 201] and res_data.get('results'):
                placa = res_data['results'][0]['plate'].upper()
                return Response({"placa": placa}, status=status.HTTP_200_OK)
            return Response({"error": "Não foi possível detectar a placa."}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
""",

    "backend/api/urls.py": """from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from registros.views import VeiculoViewSet, RegistroViewSet

router = DefaultRouter()
router.register(r'veiculos', VeiculoViewSet)
router.register(r'registros', RegistroViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/login', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/', include(router.urls)),
]
""",

    # FRONTEND
    "frontend/src/types/index.ts": """export interface Usuario { id: number; nome: string; email: string; }
export interface Veiculo { id: number; placa: string; foto?: string; colaborador?: string; }
export interface Registro { id: number; veiculo: number; veiculo_detalhe: Veiculo; operador_detalhe: Usuario; entrada: string; saida?: string; permanencia_str?: string; }
export interface DashboardStats { veiculos_estacionados: number; vagas_ocupadas: number; vagas_livres: number; ultimos_registros: Registro[]; }""",

    "frontend/src/services/api.ts": """import axios from 'axios';
const api = axios.create({ baseURL: 'http://localhost:8000/api' });
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('@Estacionamento:token');
  if (token && config.headers) { config.headers.Authorization = `Bearer ${token}`; }
  return config;
});
export default api;""",

    "frontend/src/contexts/AuthContext.tsx": """'use client';
import React, { createContext, useState, useEffect, useContext } from 'react';
import { useRouter } from 'next/navigation';
import api from '@/services/api';
import { Usuario } from '@/types';

interface AuthContextType { authenticated: boolean; user: Usuario | null; login: (email: string, senha: string) => Promise<void>; logout: () => void; loading: boolean; }
const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const token = localStorage.getItem('@Estacionamento:token');
    const savedUser = localStorage.getItem('@Estacionamento:user');
    if (token && savedUser) { setUser(JSON.parse(savedUser)); api.defaults.headers.Authorization = `Bearer ${token}`; }
    setLoading(false);
  }, []);

  const login = async (email: string, senha: string) => {
    const response = await api.post('/login', { email, password: senha });
    const { access } = response.data;
    const mockUser: Usuario = { id: 1, nome: 'Administrador', email };
    localStorage.setItem('@Estacionamento:token', access);
    localStorage.setItem('@Estacionamento:user', JSON.stringify(mockUser));
    setUser(mockUser);
    router.push('/dashboard');
  };

  const logout = () => {
    localStorage.removeItem('@Estacionamento:token');
    localStorage.removeItem('@Estacionamento:user');
    setUser(null);
    router.push('/login');
  };

  return <AuthContext.Provider value={{ authenticated: !!user, user, login, logout, loading }}>{children}</AuthContext.Provider>;
}
export const useAuth = () => useContext(AuthContext);""",

    "frontend/src/app/login/page.tsx": """'use client';
import { useForm } from 'react-hook-form';
import { useAuth } from '@/contexts/AuthContext';
import { useState } from 'react';
import { CarFront, Loader2 } from 'lucide-react';

export default function Login() {
  const { register, handleSubmit, formState: { errors } } = useForm();
  const { login } = useAuth();
  const [apiError, setApiError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const onSubmit = async (data: any) => {
    try { setApiError(''); setIsSubmitting(true); await login(data.email, data.senha); }
    catch { setApiError('Credenciais inválidas ou erro no servidor.'); }
    finally { setIsSubmitting(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100 px-4">
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-xl">
        <div className="flex flex-col items-center mb-8">
          <div className="p-3 bg-emerald-500/10 rounded-xl text-emerald-400 mb-3"><CarFront size={32} /></div>
          <h1 className="text-2xl font-bold tracking-tight text-white">ParkVision</h1>
        </div>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
          {apiError && <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-sm text-red-400 text-center">{apiError}</div>}
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-400 mb-2">E-mail</label>
            <input type="email" {...register('email', { required: true })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-3" />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-400 mb-2">Senha</label>
            <input type="password" {...register('senha', { required: true })} className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-3" />
          </div>
          <button type="submit" disabled={isSubmitting} className="w-full bg-emerald-500 hover:bg-emerald-600 py-3 text-slate-950 font-semibold rounded-lg flex justify-center items-center">
            {isSubmitting ? <Loader2 className="animate-spin" size={20} /> : 'Acessar Sistema'}
          </button>
        </form>
      </div>
    </div>
  );
}""",

    "frontend/src/app/dashboard/layout.tsx": """'use client';
import { useAuth } from '@/contexts/AuthContext';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { authenticated, loading } = useAuth();
  const router = useRouter();

  useEffect(() => { if (!loading && !authenticated) router.push('/login'); }, [authenticated, loading]);

  if (loading || !authenticated) return <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400">Autenticando...</div>;

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <main className="flex-1 p-6 md:p-8 overflow-y-auto max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}""",

    "frontend/src/components/Sidebar.tsx": """'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { LayoutDashboard, ArrowUpDown, History, LogOut, Car } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

export default function Sidebar() {
  const pathname = usePathname();
  const { logout } = useAuth();
  const links = [
    { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { href: '/dashboard/entrada', label: 'Entradas', icon: ArrowUpDown },
    { href: '/dashboard/saida', label: 'Saídas', icon: ArrowUpDown },
    { href: '/dashboard/historico', label: 'Histórico', icon: History },
  ];

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col hidden md:flex">
      <div className="p-6 border-b border-slate-800 flex items-center gap-3"><Car className="text-emerald-400" size={24} /><span className="font-bold text-white">ParkVision</span></div>
      <nav className="flex-1 p-4 space-y-1">
        {links.map((link) => {
          const Icon = link.icon; const isActive = pathname === link.href;
          return (
            <Link key={link.href} href={link.href} className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm ${isActive ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:bg-slate-800'}`}>
              <Icon size={18} />{link.label}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t border-slate-800"><button onClick={logout} className="w-full flex items-center gap-3 px-4 py-3 text-slate-400 hover:text-red-400"><LogOut size={18} />Sair</button></div>
    </aside>
  );
}""",

    "frontend/src/components/Header.tsx": """'use client';
import { useAuth } from '@/contexts/AuthContext';
import { User } from 'lucide-react';

export default function Header() {
  const { user } = useAuth();
  return (
    <header className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md px-6 flex items-center justify-between">
      <div className="text-slate-400 text-sm">Monitor de Operações Ativo</div>
      <div className="flex items-center gap-3">
        <span className="text-sm font-semibold text-slate-200">{user?.nome}</span>
        <div className="p-2 bg-slate-800 rounded-full text-slate-300"><User size={18} /></div>
      </div>
    </header>
  );
}""",

    "frontend/src/app/dashboard/page.tsx": """'use client';
import { useEffect, useState } from 'react';
import api from '@/services/api';
import { DashboardStats } from '@/types';
import { Car, Unlock, ShieldAlert, Clock } from 'lucide-react';
import Link from 'next/link';

export default function DashboardIndex() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/registros/dashboard/').then(res => setStats(res.data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-12 text-slate-400">Carregando painel...</div>;

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div><h2 className="text-2xl font-bold text-white">Dashboard</h2></div>
        <div className="flex gap-3">
          <Link href="/dashboard/entrada" className="bg-emerald-500 text-slate-950 px-4 py-2 rounded-lg font-semibold text-sm">Entrada</Link>
          <Link href="/dashboard/saida" className="bg-slate-800 text-white px-4 py-2 rounded-lg font-semibold text-sm border border-slate-700">Saída</Link>
        </div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl flex justify-between items-center"><div><p className="text-xs text-slate-400 uppercase">Estacionados</p><p className="text-3xl font-bold text-white">{stats?.veiculos_estacionados}</p></div><Car className="text-emerald-400" size={24} /></div>
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl flex justify-between items-center"><div><p className="text-xs text-slate-400 uppercase">Vagas Ocupadas</p><p className="text-3xl font-bold text-white">{stats?.vagas_ocupadas}</p></div><ShieldAlert className="text-amber-400" size={24} /></div>
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl flex justify-between items-center"><div><p className="text-xs text-slate-400 uppercase">Vagas Livres</p><p className="text-3xl font-bold text-white">{stats?.vagas_livres}</p></div><Unlock className="text-blue-400" size={24} /></div>
      </div>
    </div>
  );
}""",

    "frontend/src/app/dashboard/entrada/page.tsx": """'use client';
import { useState, useRef } from 'react';
import api from '@/services/api';
import { Camera, Loader2, CheckCircle2 } from 'lucide-react';

export default function EntradaVeiculo() {
  const [foto, setFoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [placa, setPlaca] = useState('');
  const [colaborador, setColaborador] = useState('');
  const [loadingOcr, setLoadingOcr] = useState(false);
  const [loadingSubmit, setLoadingSubmit] = useState(false);
  const [success, setSuccess] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFotoChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0]; setFoto(file); setPreview(URL.createObjectURL(file));
      setLoadingOcr(true); const formData = new FormData(); formData.append('foto', file);
      try { const res = await api.post('/registros/ocr/', formData); setPlaca(res.data.placa); }
      catch { alert('Falha no OCR'); } finally { setLoadingOcr(false); }
    }
  };

  const handleSalvar = async (e: React.FormEvent) => {
    e.preventDefault(); setLoadingSubmit(true);
    const formData = new FormData(); formData.append('placa', placa); formData.append('colaborador', colaborador);
    if (foto) formData.append('foto', foto);
    try { await api.post('/registros/entrada/', formData); setSuccess(true); setPlaca(''); setColaborador(''); setPreview(null); }
    catch { alert('Erro ao salvar entrada'); } finally { setLoadingSubmit(false); }
  };

  return (
    <form onSubmit={handleSalvar} className="max-w-xl mx-auto bg-slate-900 p-6 rounded-xl border border-slate-800 space-y-6">
      <h2 className="text-xl font-bold text-white">Check-in OCR</h2>
      {success && <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-lg">Entrada realizada!</div>}
      <div className="border border-dashed border-slate-700 p-6 text-center cursor-pointer" onClick={() => fileInputRef.current?.click()}>
        <input type="file" ref={fileInputRef} className="hidden" onChange={handleFotoChange} />
        {preview ? <img src={preview} className="max-h-40 mx-auto" /> : <div className="text-slate-400"><Camera size={32} className="mx-auto mb-2" />Adicionar Foto</div>}
      </div>
      <input type="text" placeholder="Placa" value={placa} onChange={e => setPlaca(e.target.value.toUpperCase())} className="w-full bg-slate-950 border border-slate-800 p-3 rounded" />
      <input type="text" placeholder="Colaborador" value={colaborador} onChange={e => setColaborador(e.target.value)} className="w-full bg-slate-950 border border-slate-800 p-3 rounded" />
      <button type="submit" className="w-full bg-emerald-500 text-slate-950 p-3 rounded font-bold">{loadingSubmit ? 'Salvando...' : 'Registrar Entrada'}</button>
    </form>
  );
}""",

    "frontend/src/app/dashboard/saida/page.tsx": """'use client';
import { useState } from 'react';
import api from '@/services/api';
import { Registro } from '@/types';

export default function SaidaVeiculo() {
  const [placa, setPlaca] = useState('');
  const [registro, setRegistro] = useState<Registro | null>(null);
  const [success, setSuccess] = useState(false);

  const buscar = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.get('/registros/');
    const ativo = res.data.find((r: Registro) => r.veiculo_detalhe.placa === placa.toUpperCase() && !r.saida);
    if (ativo) setRegistro(ativo); else alert('Registro ativo não encontrado.');
  };

  const checkout = async () => {
    if (!registro) return;
    await api.post('/registros/saida/', { placa: registro.veiculo_detalhe.placa });
    setSuccess(true); setRegistro(null); setPlaca('');
  };

  return (
    <div className="max-w-xl mx-auto bg-slate-900 p-6 rounded-xl border border-slate-800 space-y-6">
      <h2 className="text-xl font-bold text-white">Check-out</h2>
      {success && <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-lg">Saída confirmada!</div>}
      <form onSubmit={buscar} className="flex gap-2">
        <input type="text" placeholder="Placa" value={placa} onChange={e => setPlaca(e.target.value.toUpperCase())} className="flex-1 bg-slate-950 border border-slate-800 p-3 rounded" />
        <button type="submit" className="bg-slate-800 text-white px-4 rounded">Buscar</button>
      </form>
      {registro && (
        <div className="p-4 bg-slate-950 rounded border border-slate-800 space-y-3">
          <p className="text-sm text-slate-300">Veículo: <span className="font-mono text-white">{registro.veiculo_detalhe.placa}</span></p>
          <button onClick={checkout} className="w-full bg-red-500 text-white p-3 rounded font-bold">Confirmar Saída</button>
        </div>
      )}
    </div>
  );
}""",

    "frontend/src/app/dashboard/historico/page.tsx": """'use client';
import { useEffect, useState } from 'react';
import api from '@/services/api';
import { Registro } from '@/types';

export default function HistoricoGlobal() {
  const [registros, setRegistros] = useState<Registro[]>([]);
  useEffect(() => { api.get('/registros/').then(res => setRegistros(res.data)); }, []);

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-white">Histórico Geral</h2>
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="bg-slate-950 text-slate-400 uppercase text-xs">
            <tr>
              <th className="p-4">Placa</th>
              <th className="p-4">Condutor</th>
              <th className="p-4">Entrada</th>
              <th className="p-4">Saída</th>
              <th className="p-4">Permanência</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {registros.map(r => (
              <tr key={r.id}>
                <td className="p-4 font-mono text-white">{r.veiculo_detalhe.placa}</td>
                <td className="p-4">{r.veiculo_detalhe.colaborador || 'Visitante'}</td>
                <td className="p-4">{new Date(r.entrada).toLocaleString()}</td>
                <td className="p-4">{r.saida ? new Date(r.saida).toLocaleString() : 'Em aberto'}</td>
                <td className="p-4 text-emerald-400">{r.permanencia_str || 'Ativo'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}"""
}

# Criando pastas e gravando arquivos
for caminho, conteudo in arquivos.items():
    diretorio = os.path.dirname(caminho)
    if diretorio and not os.path.exists(diretorio):
        os.makedirs(diretorio)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo)

print("¡Estrutura corporativa criada com absoluto sucesso!")