"""
API REST para gerenciamento de notificações
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import Notification, NotificationType
from ..services_notifications import NotificationService

notifications_api_bp = Blueprint("notifications_api", __name__)

@notifications_api_bp.route("", methods=["GET"])
@login_required
def get_notifications():
    """Lista notificações do usuário atual"""
    try:
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        unread_only = request.args.get('unread_only', 'false').lower() == 'true'

        if unread_only:
            notifications = Notification.query.filter_by(
                user_id=current_user.id,
                read=False
            ).order_by(Notification.created_at.desc()).limit(limit).offset(offset).all()
        else:
            notifications = Notification.query.filter_by(
                user_id=current_user.id
            ).order_by(Notification.created_at.desc()).limit(limit).offset(offset).all()

        return jsonify({
            'notifications': [{
                'id': n.id,
                'type': n.type,
                'title': n.title,
                'message': n.message,
                'read': n.read,
                'action_url': n.action_url,
                'created_at': n.created_at.isoformat(),
                'expires_at': n.expires_at.isoformat() if n.expires_at else None
            } for n in notifications],
            'total': len(notifications),
            'unread_count': NotificationService.get_unread_count(current_user.id)
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/unread-count", methods=["GET"])
@login_required
def get_unread_count():
    """Retorna contagem de notificações não lidas"""
    try:
        count = NotificationService.get_unread_count(current_user.id)
        return jsonify({'count': count}), 200
    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/<int:notification_id>/read", methods=["PUT"])
@login_required
def mark_notification_read(notification_id):
    """Marca uma notificação específica como lida"""
    try:
        NotificationService.mark_as_read(notification_id, current_user.id)
        return jsonify({'message': 'Notificação marcada como lida'}), 200
    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/mark-all-read", methods=["PUT"])
@login_required
def mark_all_read():
    """Marca todas as notificações como lidas"""
    try:
        NotificationService.mark_all_as_read(current_user.id)
        return jsonify({'message': 'Todas as notificações marcadas como lidas'}), 200
    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/<int:notification_id>", methods=["DELETE"])
@login_required
def delete_notification(notification_id):
    """Remove uma notificação"""
    try:
        notification = Notification.query.filter_by(
            id=notification_id,
            user_id=current_user.id
        ).first()

        if not notification:
            return jsonify({'error': 'Notificação não encontrada'}), 404

        db.session.delete(notification)
        db.session.commit()

        return jsonify({'message': 'Notificação removida com sucesso'}), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/bulk-delete", methods=["DELETE"])
@login_required
def bulk_delete_notifications():
    """Remove múltiplas notificações"""
    try:
        data = request.get_json()
        if not data or 'notification_ids' not in data:
            return jsonify({'error': 'notification_ids é obrigatório'}), 400

        notification_ids = data['notification_ids']

        # Verificar se todas as notificações pertencem ao usuário
        notifications = Notification.query.filter(
            Notification.id.in_(notification_ids),
            Notification.user_id == current_user.id
        ).all()

        if len(notifications) != len(notification_ids):
            return jsonify({'error': 'Algumas notificações não foram encontradas'}), 400

        # Remover notificações
        for notification in notifications:
            db.session.delete(notification)

        db.session.commit()

        return jsonify({
            'message': f'{len(notifications)} notificações removidas com sucesso'
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@notifications_api_bp.route("/types", methods=["GET"])
@login_required
def get_notification_types():
    """Retorna tipos disponíveis de notificação"""
    return jsonify({
        'types': [
            {'value': 'auction', 'label': 'Leilões'},
            {'value': 'prize', 'label': 'Prêmios'},
            {'value': 'system', 'label': 'Sistema'},
            {'value': 'company', 'label': 'Empresa'},
            {'value': 'payment', 'label': 'Pagamentos'}
        ]
    }), 200

@notifications_api_bp.route("/settings", methods=["GET"])
@login_required
def get_notification_settings():
    """Retorna configurações de notificação do usuário"""
    # Por enquanto retorna configurações padrão
    # Futuramente pode ser expandido para permitir customização
    return jsonify({
        'settings': {
            'auction_updates': True,
            'bid_updates': True,
            'prize_notifications': True,
            'payment_notifications': True,
            'system_notifications': True,
            'email_notifications': False,  # Para futuras funcionalidades
            'push_notifications': True
        }
    }), 200

@notifications_api_bp.route("/settings", methods=["PUT"])
@login_required
def update_notification_settings():
    """Atualiza configurações de notificação do usuário"""
    try:
        data = request.get_json()
        if not data or 'settings' not in data:
            return jsonify({'error': 'settings é obrigatório'}), 400

        # Por enquanto apenas valida e retorna sucesso
        # Futuramente implementar armazenamento das configurações
        settings = data['settings']

        # Validação básica
        allowed_settings = [
            'auction_updates', 'bid_updates', 'prize_notifications',
            'payment_notifications', 'system_notifications',
            'email_notifications', 'push_notifications'
        ]

        for setting in settings:
            if setting not in allowed_settings:
                return jsonify({'error': f'Setting inválido: {setting}'}), 400

        return jsonify({
            'message': 'Configurações atualizadas com sucesso',
            'settings': settings
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500