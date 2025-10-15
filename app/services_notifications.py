"""
Sistema avançado de notificações em tempo real
"""
from datetime import datetime, timedelta
from flask import current_app, request
from flask_socketio import SocketIO, emit, join_room, leave_room
from . import db
from .models import User, Notification, NotificationType, CompanyProfile, CustomerProfile, Auction, Bid
import json

# Inicializar SocketIO
socketio = SocketIO(cors_allowed_origins="*")

# Salas de notificação por usuário
user_rooms = {}

class NotificationService:
    """Serviço avançado de notificações"""

    @staticmethod
    def create_notification(user_id: int, notification_type: str, title: str, message: str,
                          action_url: str = None, expires_days: int = None, priority: str = "normal"):
        """Cria uma nova notificação"""
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            action_url=action_url,
            expires_at=datetime.utcnow() + timedelta(days=expires_days) if expires_days else None
        )
        db.session.add(notification)
        db.session.commit()

        # Enviar notificação em tempo real
        NotificationService.send_realtime_notification(user_id, {
            'id': notification.id,
            'type': notification_type,
            'title': title,
            'message': message,
            'action_url': action_url,
            'created_at': notification.created_at.isoformat(),
            'priority': priority
        })

        return notification

    @staticmethod
    def send_realtime_notification(user_id: int, notification_data: dict):
        """Envia notificação em tempo real via WebSocket"""
        try:
            room = f"user_{user_id}"
            socketio.emit('notification', notification_data, room=room)

            # Também enviar para contadores
            socketio.emit('notification_count', {
                'count': NotificationService.get_unread_count(user_id)
            }, room=room)

        except Exception as e:
            print(f"Erro ao enviar notificação em tempo real: {e}")

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """Retorna contagem de notificações não lidas"""
        return Notification.query.filter_by(user_id=user_id, read=False).count()

    @staticmethod
    def mark_as_read(notification_id: int, user_id: int):
        """Marca notificação como lida"""
        notification = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
        if notification:
            notification.read = True
            db.session.commit()

            # Atualizar contador em tempo real
            NotificationService.send_realtime_notification(user_id, {
                'type': 'notification_read',
                'notification_id': notification_id,
                'unread_count': NotificationService.get_unread_count(user_id)
            })

    @staticmethod
    def mark_all_as_read(user_id: int):
        """Marca todas as notificações como lidas"""
        Notification.query.filter_by(user_id=user_id, read=False).update({'read': True})
        db.session.commit()

        # Atualizar contador em tempo real
        NotificationService.send_realtime_notification(user_id, {
            'type': 'all_read',
            'unread_count': 0
        })

    @staticmethod
    def get_user_notifications(user_id: int, limit: int = 50, offset: int = 0):
        """Retorna notificações do usuário com paginação"""
        notifications = Notification.query.filter_by(user_id=user_id)\
            .order_by(Notification.created_at.desc())\
            .limit(limit).offset(offset).all()

        return [{
            'id': n.id,
            'type': n.type,
            'title': n.title,
            'message': n.message,
            'read': n.read,
            'action_url': n.action_url,
            'created_at': n.created_at.isoformat(),
            'expires_at': n.expires_at.isoformat() if n.expires_at else None
        } for n in notifications]

# Eventos automáticos de notificação
class NotificationEvents:
    """Classe para gerenciar eventos automáticos de notificação"""

    @staticmethod
    def on_auction_created(auction: Auction):
        """Notifica quando um leilão é criado"""
        # Notificar empresa sobre criação
        NotificationService.create_notification(
            user_id=auction.company.user_id,
            notification_type=NotificationType.auction,
            title="Leilão Criado",
            message=f"Seu leilão '{auction.title}' foi criado com sucesso!",
            action_url=f"/auctions/{auction.id}",
            priority="normal"
        )

        # Notificar clientes sobre novo leilão (se não for privado)
        if not auction.private:
            customers = CustomerProfile.query.filter_by(subscription__is_active=True).all()
            for customer in customers:
                NotificationService.create_notification(
                    user_id=customer.user_id,
                    notification_type=NotificationType.auction,
                    title="Novo Leilão Disponível",
                    message=f"Novo leilão: {auction.title} - {auction.starting_bid} pontos",
                    action_url=f"/auctions/{auction.id}",
                    priority="low"
                )

    @staticmethod
    def on_bid_placed(bid: Bid, auction: Auction):
        """Notifica quando um lance é feito"""
        # Notificar o licitante sobre seu lance
        NotificationService.create_notification(
            user_id=bid.customer.user_id,
            notification_type=NotificationType.auction,
            title="Lance Realizado",
            message=f"Seu lance de {bid.amount} pontos foi registrado em '{auction.title}'",
            action_url=f"/auctions/{auction.id}",
            priority="normal"
        )

        # Notificar o antigo líder (se houver)
        if auction.highest_bid and auction.highest_bid.id != bid.id:
            NotificationService.create_notification(
                user_id=auction.highest_bid.customer.user_id,
                notification_type=NotificationType.auction,
                title="Lance Superado",
                message=f"Seu lance em '{auction.title}' foi superado. Novo lance: {bid.amount} pontos",
                action_url=f"/auctions/{auction.id}",
                priority="high"
            )

        # Notificar a empresa sobre atividade
        NotificationService.create_notification(
            user_id=auction.company.user_id,
            notification_type=NotificationType.auction,
            title="Novo Lance",
            message=f"Novo lance em '{auction.title}': {bid.amount} pontos",
            action_url=f"/auctions/{auction.id}",
            priority="low"
        )

    @staticmethod
    def on_auction_ending_soon(auction: Auction):
        """Notifica quando leilão está acabando (últimas 2 horas)"""
        if auction.highest_bid:
            # Notificar o líder atual
            NotificationService.create_notification(
                user_id=auction.highest_bid.customer.user_id,
                notification_type=NotificationType.auction,
                title="Leilão Terminando",
                message=f"O leilão '{auction.title}' termina em breve! Seu lance: {auction.highest_bid.amount} pontos",
                action_url=f"/auctions/{auction.id}",
                priority="high"
            )

        # Notificar empresa
        NotificationService.create_notification(
            user_id=auction.company.user_id,
            notification_type=NotificationType.auction,
            title="Leilão Terminando",
            message=f"Seu leilão '{auction.title}' termina em 2 horas",
            action_url=f"/auctions/{auction.id}",
            priority="normal"
        )

    @staticmethod
    def on_auction_won(customer: CustomerProfile, auction: Auction):
        """Notifica quando cliente ganha leilão"""
        NotificationService.create_notification(
            user_id=customer.user_id,
            notification_type=NotificationType.prize,
            title="🎉 Parabéns! Você ganhou!",
            message=f"Você ganhou o leilão '{auction.title}' por {auction.highest_bid.amount} pontos!",
            action_url=f"/auctions/{auction.id}",
            priority="high"
        )

        # Notificar empresa sobre venda
        NotificationService.create_notification(
            user_id=auction.company.user_id,
            notification_type=NotificationType.company,
            title="Leilão Finalizado - Venda Realizada",
            message=f"Seu leilão '{auction.title}' foi arrematado por {customer.user.name}",
            action_url=f"/auctions/{auction.id}",
            priority="normal"
        )

    @staticmethod
    def on_token_redeemed(customer: CustomerProfile, token_points: int, bonus_points: int):
        """Notifica quando token é resgatado"""
        total_points = token_points + bonus_points
        message = f"Token de {token_points} pontos resgatado com sucesso!"
        if bonus_points > 0:
            message += f" + {bonus_points} pontos de bônus!"

        NotificationService.create_notification(
            user_id=customer.user_id,
            notification_type=NotificationType.system,
            title="Token Resgatado",
            message=message,
            priority="normal"
        )

    @staticmethod
    def on_payment_received(user_id: int, amount: float, points: int):
        """Notifica quando pagamento é confirmado"""
        NotificationService.create_notification(
            user_id=user_id,
            notification_type=NotificationType.payment,
            title="Pagamento Confirmado",
            message=f"Pagamento de R$ {amount:.2f} confirmado! {points} pontos adicionados.",
            priority="normal"
        )

    @staticmethod
    def on_subscription_activated(user_id: int, plan_name: str):
        """Notifica quando assinatura é ativada"""
        NotificationService.create_notification(
            user_id=user_id,
            notification_type=NotificationType.system,
            title="Assinatura Ativa",
            message=f"Plano {plan_name} ativado com sucesso! Bônus liberados.",
            priority="high"
        )

    @staticmethod
    def on_company_approved(user_id: int):
        """Notifica quando empresa é aprovada"""
        NotificationService.create_notification(
            user_id=user_id,
            notification_type=NotificationType.company,
            title="Empresa Aprovada",
            message="Sua empresa foi aprovada! Agora você pode criar leilões.",
            priority="high"
        )

# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    """Cliente conectou"""
    print(f"Cliente conectado: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    """Cliente desconectou"""
    print(f"Cliente desconectou: {request.sid}")

@socketio.on('join_user_room')
def handle_join_user_room(data):
    """Cliente entra na sala de seu usuário"""
    user_id = data.get('user_id')
    if user_id:
        room = f"user_{user_id}"
        join_room(room)
        user_rooms[request.sid] = room
        print(f"Cliente {request.sid} entrou na sala {room}")

        # Enviar contagem atual de notificações
        unread_count = NotificationService.get_unread_count(user_id)
        emit('notification_count', {'count': unread_count})

@socketio.on('leave_user_room')
def handle_leave_user_room(data):
    """Cliente sai da sala de seu usuário"""
    user_id = data.get('user_id')
    if user_id:
        room = f"user_{user_id}"
        leave_room(room)
        if request.sid in user_rooms:
            del user_rooms[request.sid]
        print(f"Cliente {request.sid} saiu da sala {room}")

def init_socketio(app):
    """Inicializa SocketIO na aplicação"""
    socketio.init_app(app, cors_allowed_origins="*")
    return socketio