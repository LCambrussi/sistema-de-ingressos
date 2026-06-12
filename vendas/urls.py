from django.urls import path, include
from .views import ListarSetoresView, ComprarIngressoView, pagina_inicial, cadastro

urlpatterns = [
    path('', pagina_inicial, name='home'),
    path('cadastro/', cadastro, name='cadastro'),
    
    # Inclui rotas padrões do Django para login/logout (procura em templates/registration/)
    path('accounts/', include('django.contrib.auth.urls')), 
    
    # APIs do sistema
    path('api/setores/', ListarSetoresView.as_view(), name='listar_setores'),
    path('api/comprar/', ComprarIngressoView.as_view(), name='comprar_ingresso'),
]