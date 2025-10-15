from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from flask import current_app
from . import create_app
from .services import check_and_finalize_expired_auctions, distribute_monthly_bonuses

def create_scheduler():
    """Cria e configura o agendador de tarefas"""
    scheduler = BackgroundScheduler()
    
    # Tarefa para verificar leilões expirados a cada minuto
    scheduler.add_job(
        func=check_expired_auctions_job,
        trigger=IntervalTrigger(minutes=1),
        id='check_expired_auctions',
        name='Verificar leilões expirados a cada minuto',
        replace_existing=True
    )
    
    # Tarefa para distribuir bônus mensais no primeiro dia do mês às 09:00
    scheduler.add_job(
        func=distribute_monthly_bonuses_job,
        trigger=CronTrigger(day=1, hour=9, minute=0),
        id='distribute_monthly_bonuses',
        name='Distribuir bônus mensais no primeiro dia do mês',
        replace_existing=True
    )
    
    return scheduler

def check_expired_auctions_job():
    """Job para verificar e finalizar leilões expirados"""
    try:
        # Criar uma nova instância da aplicação para o contexto
        app = create_app()
        with app.app_context():
            app.logger.info("🔄 Executando verificação de leilões expirados...")
            check_and_finalize_expired_auctions()
            app.logger.info("✅ Verificação de leilões expirados concluída")
    except Exception as e:
        # Log seguro sem depender do contexto da aplicação
        print(f"❌ Erro crítico no agendador de leilões: {e}")
        import traceback
        traceback.print_exc()

def distribute_monthly_bonuses_job():
    """Job para distribuir bônus mensais"""
    try:
        # Criar uma nova instância da aplicação para o contexto
        app = create_app()
        with app.app_context():
            app.logger.info("🔄 Iniciando distribuição de bônus mensais...")
            distribute_monthly_bonuses()
            app.logger.info("✅ Distribuição de bônus mensais concluída")
    except Exception as e:
        # Log seguro sem depender do contexto da aplicação
        print(f"❌ Erro crítico na distribuição de bônus: {e}")
        import traceback
        traceback.print_exc()


# Inicializa o scheduler quando o módulo é importado
scheduler = create_scheduler()

def start_scheduler():
    """Inicia o agendador de tarefas"""
    if not scheduler.running:
        scheduler.start()
        print("Agendador de tarefas iniciado")

def stop_scheduler():
    """Para o agendador de tarefas"""
    if scheduler.running:
        scheduler.shutdown()
        print("Agendador de tarefas parado")