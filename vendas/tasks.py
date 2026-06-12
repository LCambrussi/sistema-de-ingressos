from celery import shared_task
from django.core.mail import send_mail
from django.contrib.auth.models import User
from .models import Setor
import time

@shared_task
def processar_compra_ingresso(setor_id, user_id):
    """
    Consome a mensagem da fila do RabbitMQ, atualiza o banco de dados
    relacional em segundo plano e envia uma notificação por e-mail.
    """
    # Simulando um processamento de pagamento pesado (ex: 2 segundos)
    time.sleep(2)
    
    try:
        setor = Setor.objects.get(id=setor_id)
        user = User.objects.get(id=user_id)
        
        if setor.ingressos_disponiveis > 0:
            setor.ingressos_disponiveis -= 1
            setor.save()
            
            print(f"[SUCESSO] Ingresso processado para o setor: {setor.nome} (Comprador: {user.username})")
            
            # Disparo do e-mail assíncrono
            if user.email:
                assunto = '🎟️ Seu ingresso para a Copa do Mundo está confirmado!'
                mensagem = (
                    f"Olá, {user.username}!\n\n"
                    f"Parabéns! O seu ingresso para o setor '{setor.nome}' foi emitido com sucesso.\n"
                    f"O processamento foi concluído com segurança através da nossa fila assíncrona.\n\n"
                    f"Prepare as malas e nos vemos no estádio com o Fuleco! ⚽"
                )
                remetente = 'bilheteria@copa2026.com'
                destinatario = [user.email]
                
                send_mail(assunto, mensagem, remetente, destinatario, fail_silently=False)
                print(f"[EMAIL] Notificação enviada para {user.email}")
            else:
                print(f"[AVISO] O utilizador {user.username} não possui e-mail cadastrado.")
                
            return f"Sucesso: {setor.nome} para {user.username}"
        else:
            print(f"[ALERTA] Setor esgotado no banco de dados: {setor.nome}")
            return "Erro: Ingressos esgotados"
            
    except Setor.DoesNotExist:
        print("[ERRO] Setor não encontrado.")
        return "Erro: Setor não encontrado"
    except User.DoesNotExist:
        print("[ERRO] Utilizador não encontrado.")
        return "Erro: Utilizador não encontrado"