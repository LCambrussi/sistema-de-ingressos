import os
from celery import Celery

# Define o arquivo de configurações padrão do Django para o celery
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ingressos.settings')

app = Celery('ingressos')

# Lê as configurações do settings.py (com o prefixo CELERY_)
app.config_from_object('django.conf:settings', namespace='CELERY')

# Carrega as tarefas (tasks) de todos os apps registrados
app.autodiscover_tasks()