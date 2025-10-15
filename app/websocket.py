"""
Servidor WebSocket para notificações em tempo real
"""
from flask import Blueprint
from .services_notifications import socketio, NotificationService

# Blueprint para WebSocket
websocket_bp = Blueprint("websocket", __name__)

@websocket_bp.route("/")
def websocket_test():
    """Página de teste para WebSocket"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Teste WebSocket - Notificações</title>
        <script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
    </head>
    <body>
        <h1>Teste de Notificações em Tempo Real</h1>
        <p>Conecte-se e veja as notificações aparecerem automaticamente!</p>
        <div id="notifications"></div>

        <script>
            const socket = io();
            const notificationsDiv = document.getElementById('notifications');

            socket.on('connect', () => {
                console.log('Conectado!');
                socket.emit('join_user_room', { user_id: 1 }); // Teste com user_id 1
            });

            socket.on('notification', (data) => {
                console.log('Nova notificação:', data);
                const notification = document.createElement('div');
                notification.innerHTML = `
                    <strong>${data.title}</strong><br>
                    ${data.message}<br>
                    <small>${new Date(data.created_at).toLocaleString()}</small>
                    <hr>
                `;
                notificationsDiv.prepend(notification);
            });

            socket.on('notification_count', (data) => {
                console.log('Contagem atualizada:', data.count);
            });
        </script>
    </body>
    </html>
    """

def init_websocket(app):
    """Inicializa WebSocket na aplicação"""
    socketio.init_app(app, cors_allowed_origins="*")
    return socketio