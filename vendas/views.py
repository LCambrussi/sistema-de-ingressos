from django.shortcuts import render, redirect
from django.core.cache import cache
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication # 🆕 Importado

from .models import Setor
from .serializers import SetorSerializer
from .tasks import processar_compra_ingresso

# 🆕 Força o Django a aceitar as requisições do JavaScript sem exigir o token CSRF
class CsrfExemptSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        return  # Não faz nada, liberando o JS

class UserCadastroForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Obrigatório para receber o comprovante do ingresso.")
    
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

@login_required
def pagina_inicial(request):
    """View que renderiza a interface do Cliente (HTML/JS) - Apenas para usuários logados"""
    return render(request, 'vendas/index.html')

def cadastro(request):
    """View para criação de conta de novos usuários"""
    if request.method == 'POST':
        form = UserCadastroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  
            return redirect('home')
    else:
        form = UserCadastroForm()
    return render(request, 'registration/cadastro.html', {'form': form})

class ListarSetoresView(APIView):
    """
    Rota da API para listar todos os setores do estádio e a
    quantidade atualizada de ingressos em tempo real.
    """
    def get(self, request):
        setores = Setor.objects.all()
        serializer = SetorSerializer(setores, many=True)
        return Response(serializer.data)

class ComprarIngressoView(APIView):
    """
    View que trata a concorrência usando REDIS (Catraca) 
    e envia o processamento para o RabbitMQ (Fila).
    """
    # 🆕 Usamos a nossa autenticação customizada que libera o JavaScript do frontend
    authentication_classes = [CsrfExemptSessionAuthentication]
    permission_classes = [IsAuthenticated]  

    def post(self, request):
        setor_id = request.data.get('setor_id')
        user_id = request.user.id  # Captura o ID do usuário logado de forma segura
        
        if not setor_id:
            return Response({"erro": "ID do setor é obrigatório."}, status=status.HTTP_400_BAD_REQUEST)
        
        # Criamos uma chave única no Redis para este setor
        redis_key = f"setor_qtd_{setor_id}"
        
        if cache.get(redis_key) is None:
            try:
                setor = Setor.objects.get(id=setor_id)
                cache.set(redis_key, setor.ingressos_disponiveis)
            except Setor.DoesNotExist:
                return Response({"erro": "Setor não existe."}, status=status.HTTP_404_NOT_FOUND)

        # OPERAÇÃO ATÔMICA DO REDIS
        vendas_restantes = cache.decr(redis_key)
        
        if vendas_restantes >= 0:
            # Envia para a fila do RabbitMQ
            processar_compra_ingresso.delay(setor_id, user_id)
            return Response({
                "mensagem": "Sua requisição foi recebida e está na fila de processamento!",
                "status": "processando"
            }, status=status.HTTP_202_ACCEPTED)
        else:
            cache.incr(redis_key)
            return Response({
                "erro": "Ingressos esgotados para este setor!",
                "status": "esgotado"
            }, status=status.HTTP_400_BAD_REQUEST)