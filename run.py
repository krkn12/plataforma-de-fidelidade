from app import create_app
from app.tasks import start_scheduler

app = create_app()

if __name__ == "__main__":
    # Inicia o agendador de tarefas em background
    start_scheduler()
    app.run(debug=True)
