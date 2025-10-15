"""
API REST para clientes
"""
from flask import Blueprint, request, jsonify, Response
from flask_login import login_required, current_user
from .. import db
from ..models import Role, CustomerProfile, Auction, PointsTransaction, PointToken, BonusTransaction
from ..services import customer_purchase_points, CUSTOMER_MIN_PURCHASE_BRL, redeem_point_token, calculate_loyalty_bonus, credit_bonus_points, get_customer_bonus_info
from ..security import decrypt_cpf
from ..qr_utils import generate_customer_qr_payload, generate_qr_code_image, parse_token_qr_code_data
from werkzeug.security import check_password_hash

customers_api_bp = Blueprint("customers_api", __name__)


def _require_customer():
    """Verifica se o usuário é um cliente"""
    if current_user.is_anonymous or current_user.role != Role.customer.value:
        return False
    return True


@customers_api_bp.route("/profile", methods=["GET"])
@login_required
def get_profile():
    """API para obter perfil do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    profile_data = {
        'id': profile.id,
        'user_id': profile.user_id,
        'unique_id': profile.unique_id,
        'points_balance': profile.points_balance,
        'phone': profile.phone,
        'name': profile.user.name,
        'email': profile.user.email
    }
    
    # Descriptografar CPF para exibição
    if profile.cpf:
        try:
            profile_data['cpf'] = decrypt_cpf(profile.cpf)
        except Exception:
            profile_data['cpf'] = 'Erro ao descriptografar CPF'
    
    return {'profile': profile_data}, 200


@customers_api_bp.route("/profile", methods=["PUT"])
@login_required
def update_profile():
    """API para atualizar perfil do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    data = request.get_json()
    if not data:
        return {'error': 'Dados JSON são obrigatórios'}, 400
    
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    
    if not name:
        return {'error': 'Nome é obrigatório'}, 400
    
    # Atualizar dados
    profile.user.name = name
    profile.phone = phone
    
    try:
        db.session.commit()
        
        # Retornar dados atualizados do perfil
        profile_data = {
            'id': profile.id,
            'user_id': profile.user_id,
            'unique_id': profile.unique_id,
            'points_balance': profile.points_balance,
            'phone': profile.phone,
            'name': profile.user.name,
            'email': profile.user.email
        }
        
        # Descriptografar CPF para exibição
        if profile.cpf:
            try:
                profile_data['cpf'] = decrypt_cpf(profile.cpf)
            except Exception:
                profile_data['cpf'] = 'Erro ao descriptografar CPF'
        
        return {
            'message': 'Perfil atualizado com sucesso!',
            'profile': profile_data
        }, 200
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao atualizar perfil'}, 500


@customers_api_bp.route("/change-password", methods=["POST"])
@login_required
def change_password():
    """API para alterar senha do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    data = request.get_json()
    if not data:
        return {'error': 'Dados JSON são obrigatórios'}, 400
    
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')
    
    if not current_password or not new_password or not confirm_password:
        return {'error': 'Todos os campos são obrigatórios'}, 400
    
    if new_password != confirm_password:
        return {'error': 'A nova senha e confirmação não coincidem'}, 400
    
    if len(new_password) < 6:
        return {'error': 'A nova senha deve ter pelo menos 6 caracteres'}, 400
    
    # Verificar senha atual
    if not check_password_hash(current_user.password_hash, current_password):
        return {'error': 'Senha atual incorreta'}, 400
    
    # Atualizar senha
    current_user.set_password(new_password)
    
    try:
        db.session.commit()
        return {'message': 'Senha alterada com sucesso!'}, 200
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao alterar senha'}, 500


@customers_api_bp.route("/transactions", methods=["GET"])
@login_required
def get_transactions():
    """API para obter histórico de transações do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    transactions = PointsTransaction.query.filter_by(
        customer_id=profile.id
    ).order_by(PointsTransaction.created_at.desc()).limit(50).all()
    
    transactions_data = []
    for tx in transactions:
        tx_data = {
            'id': tx.id,
            'type': tx.type,
            'points': tx.points,
            'price_per_point': tx.price_per_point,
            'total_value': tx.total_value,
            'created_at': tx.created_at.isoformat(),
            'company_name': tx.company.user.name if tx.company and tx.company.user else None
        }
        transactions_data.append(tx_data)
    
    return {'transactions': transactions_data}, 200


@customers_api_bp.route("/tokens", methods=["GET"])
@login_required
def get_tokens():
    """API para obter tokens do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    redeemed_tokens = PointToken.query.filter_by(
        customer_id=profile.id,
        status='redeemed'
    ).order_by(PointToken.redeemed_at.desc()).limit(50).all()
    
    tokens_data = []
    for token in redeemed_tokens:
        token_data = {
            'id': token.id,
            'token': token.token,
            'points': token.points,
            'redeemed_at': token.redeemed_at.isoformat() if token.redeemed_at else None,
            'company_name': token.company.user.name if token.company and token.company.user else None
        }
        tokens_data.append(token_data)
    
    return {'tokens': tokens_data}, 200


@customers_api_bp.route("/redeem-token", methods=["POST"])
@login_required
def redeem_token():
    """API para resgatar token"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    data = request.get_json()
    if not data or not data.get('token_code'):
        return {'error': 'Código do token é obrigatório'}, 400
    
    try:
        token, total_points, bonus_points = redeem_point_token(profile, data['token_code'])
        
        token_data = {
            'id': token.id,
            'token': token.token,
            'points': token.points,
            'company_name': token.company.user.name if token.company and token.company.user else None
        }
        
        return {
            'message': f'Token resgatado! {total_points} pontos adicionados à sua conta ({token.points} + {bonus_points} de bônus).',
            'token': token_data,
            'new_balance': profile.points_balance,
            'points_earned': token.points,
            'bonus_points': bonus_points,
            'total_points': total_points
        }, 200
        
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 400


@customers_api_bp.route("/qr-code", methods=["GET"])
@login_required
def get_qr_code():
    """API para gerar QR Code com ID único do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado'}, 403
    
    profile = current_user.customer_profile
    
    # Gerar payload seguro
    payload = generate_customer_qr_payload(profile.unique_id)
    
    # Gerar imagem do QR Code
    qr_image = generate_qr_code_image(payload)
    
    return Response(qr_image, mimetype='image/png')


@customers_api_bp.route("/qr-data", methods=["GET"])
@login_required
def get_qr_data():
    """API para retornar dados do QR Code para debug"""
    if not _require_customer():
        return {'error': 'Acesso negado'}, 403
    
    profile = current_user.customer_profile
    payload = generate_customer_qr_payload(profile.unique_id)
    
    # Adicionar informações de validação
    from ..qr_utils import is_qr_code_expired
    payload["valid"] = not is_qr_code_expired(payload["timestamp"])
    payload["expired"] = not payload["valid"]
    
    return payload, 200


@customers_api_bp.route("/process-token-qr", methods=["POST"])
@login_required
def process_token_qr():
    """API para processar QR Code de token escaneado"""
    if not _require_customer():
        return {'error': 'Acesso negado'}, 403
    
    try:
        profile = current_user.customer_profile
        
        data = request.get_json()
        if not data or not data.get("qr_data"):
            return {'error': 'Dados do QR Code são obrigatórios'}, 400
        
        qr_data = data["qr_data"]
        
        # Validar dados do QR Code de token
        is_valid, payload, message = parse_token_qr_code_data(qr_data)
        
        if not is_valid:
            return {'error': f'QR Code inválido: {message}'}, 400
        
        # Usar a função unificada de resgate de token
        try:
            old_balance = profile.points_balance
            token, total_points, bonus_points = redeem_point_token(profile, payload["token_code"])
            new_balance = profile.points_balance
            
            # Retornar sucesso com informações completas
            return {
                "success": True,
                "points_earned": token.points,
                "bonus_points": bonus_points,
                "total_points": total_points,
                "new_balance": profile.points_balance,
                "company_name": token.company.user.name,
                "customer_name": profile.user.name,
                "message": f"🎉 {total_points} pontos adicionados da empresa {token.company.user.name}! ({token.points} + {bonus_points} de bônus) Saldo atual: {profile.points_balance}"
            }, 200
            
        except Exception as e:
            db.session.rollback()
            return {'error': str(e)}, 400
    
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro interno no processamento do QR Code'}, 500


@customers_api_bp.route("/token-history", methods=["GET"])
@login_required
def get_token_history():
    """API para obter histórico completo de tokens"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    # Buscar tokens resgatados pelo cliente
    redeemed_tokens = PointToken.query.filter_by(
        customer_id=profile.id,
        status='redeemed'
    ).order_by(PointToken.redeemed_at.desc()).all()
    
    tokens_data = []
    for token in redeemed_tokens:
        token_data = {
            'id': token.id,
            'token': token.token,
            'points': token.points,
            'redeemed_at': token.redeemed_at.isoformat() if token.redeemed_at else None,
            'company_name': token.company.user.name if token.company and token.company.user else None
        }
        tokens_data.append(token_data)
    
    # Buscar estatísticas
    total_tokens_redeemed = len(redeemed_tokens)
    total_points_earned = sum(token.points for token in redeemed_tokens)
    
    return {
        'tokens': tokens_data,
        'statistics': {
            'total_tokens_redeemed': total_tokens_redeemed,
            'total_points_earned': total_points_earned
        }
    }, 200


@customers_api_bp.route("/delete-account", methods=["POST"])
@login_required
def delete_account():
    """API para deletar conta do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    data = request.get_json()
    if not data or not data.get('password'):
        return {'error': 'Senha de confirmação é obrigatória'}, 400
    
    # Verificar senha para confirmar exclusão
    password = data['password']
    if not current_user.check_password(password):
        return {'error': 'Senha incorreta. A exclusão da conta requer confirmação da senha.'}, 400
    
    try:
        # Obter perfil do cliente
        profile = current_user.customer_profile
        
        # Excluir em ordem para respeitar as foreign keys
        # 1. Excluir transações de pontos
        PointsTransaction.query.filter_by(customer_id=profile.id).delete()
        
        # 2. Excluir lances
        from ..models import Bid
        Bid.query.filter_by(customer_id=profile.id).delete()
        
        # 3. Excluir resgates de prêmios
        from ..models import PrizeRedemption
        PrizeRedemption.query.filter_by(customer_id=profile.id).delete()
        
        # 4. Excluir pontos congelados
        from ..models import FrozenPoints
        FrozenPoints.query.filter_by(customer_id=profile.id).delete()
        
        # 5. Excluir tokens resgatados
        PointToken.query.filter_by(customer_id=profile.id).delete()
        
        # 6. Excluir perfil do cliente
        db.session.delete(profile)
        
        # 7. Excluir usuário
        db.session.delete(current_user)
        
        # Commit de todas as exclusões
        db.session.commit()
        
        return {'message': 'Conta excluída com sucesso. Obrigado por usar nossa plataforma!'}, 200
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao excluir conta. Tente novamente ou contate o suporte.'}, 500


@customers_api_bp.route("/bonus-info", methods=["GET"])
@login_required
def get_bonus_info():
    """API para obter informações sobre bônus disponíveis"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403

    profile = current_user.customer_profile

    # Usar a função consolidada que inclui informações sobre bônus de tokens
    bonus_info = get_customer_bonus_info(profile)

    return {'bonus_info': bonus_info}, 200


@customers_api_bp.route("/stats", methods=["GET"])
@login_required
def get_customer_stats():
    """API para obter estatísticas do cliente"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    # Calcular pontos congelados
    from ..models import FrozenPoints
    frozen_points = db.session.query(db.func.sum(FrozenPoints.points)).filter(
        FrozenPoints.customer_id == profile.id
    ).scalar() or 0
    
    # Calcular pontos de bônus
    total_bonus_points = db.session.query(db.func.sum(BonusTransaction.points)).filter(
        BonusTransaction.customer_id == profile.id
    ).scalar() or 0
    
    # Informações da assinatura
    subscription_plan = "Nenhum"
    subscription_status = "inactive"
    
    if profile.subscription and profile.subscription.is_active:
        subscription_plan = profile.subscription.plan.name
        subscription_status = "active"
    
    stats = {
        'total_points': profile.points_balance + int(total_bonus_points),
        'frozen_points': int(frozen_points),
        'available_points': profile.points_balance - int(frozen_points),
        'total_bonus_points': int(total_bonus_points),
        'subscription_plan': subscription_plan,
        'subscription_status': subscription_status
    }
    
    return stats, 200


@customers_api_bp.route("/bonus-history", methods=["GET"])
@login_required
def get_bonus_history():
    """API para obter histórico de bônus recebidos"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    page = request.args.get('page', 1, type=int)
    bonuses_query = BonusTransaction.query.filter_by(
        customer_id=profile.id
    ).order_by(BonusTransaction.created_at.desc())
    
    bonuses = bonuses_query.paginate(page=page, per_page=20, error_out=False)
    
    bonuses_data = []
    for bonus in bonuses.items:
        bonus_data = {
            'id': bonus.id,
            'points': bonus.points,
            'bonus_type': bonus.bonus_type,
            'description': bonus.description,
            'created_at': bonus.created_at.isoformat()
        }
        bonuses_data.append(bonus_data)
    
    # Estatísticas
    total_bonus_points = sum(bonus.points for bonus in bonuses.items)
    
    return {
        'bonuses': bonuses_data,
        'pagination': {
            'page': bonuses.page,
            'pages': bonuses.pages,
            'per_page': bonuses.per_page,
            'total': bonuses.total
        },
        'statistics': {
            'total_bonus_points': total_bonus_points,
            'total_bonus_transactions': bonuses.total
        }
    }, 200


@customers_api_bp.route("/claim-loyalty-bonus", methods=["POST"])
@login_required
def claim_loyalty_bonus():
    """API para resgatar bônus de fidelidade"""
    if not _require_customer():
        return {'error': 'Acesso negado: apenas clientes'}, 403
    
    profile = current_user.customer_profile
    
    # Verificar se tem assinatura ativa
    if not profile.subscription or not profile.subscription.is_active:
        return {'error': 'Você precisa ter uma assinatura ativa para resgatar bônus de fidelidade'}, 400
    
    # Calcular bônus de fidelidade
    loyalty_bonus = calculate_loyalty_bonus(profile)
    
    if loyalty_bonus <= 0:
        return {'error': 'Nenhum bônus de fidelidade disponível no momento'}, 400
    
    try:
        # Creditar bônus de fidelidade
        bonus_tx = credit_bonus_points(
            profile,
            profile.subscription,
            loyalty_bonus,
            "loyalty",
            f"Bônus de fidelidade - {loyalty_bonus} pontos"
        )
        
        return {
            'message': f'Bônus de fidelidade resgatado! {loyalty_bonus} pontos adicionados à sua conta.',
            'bonus_points': loyalty_bonus,
            'new_balance': profile.points_balance
        }, 200
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao resgatar bônus de fidelidade'}, 500