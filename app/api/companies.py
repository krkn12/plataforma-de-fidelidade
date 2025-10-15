"""
API REST para empresas
"""
from flask import Blueprint, request, jsonify, make_response
from flask_login import login_required, current_user
from .. import db
from ..models import Role, CompanyProfile, CustomerProfile, PointsTransaction, PointToken
from ..services import generate_point_tokens, COMPANY_POINT_COST
from ..security import decrypt_cnpj
from ..qr_utils import generate_token_qr_code_image, parse_token_qr_code_data
import zipfile
import io as zip_io

companies_api_bp = Blueprint("companies_api", __name__)


def _require_company():
    """Verifica se o usuário é uma empresa"""
    if current_user.is_anonymous or current_user.role != Role.company.value:
        return False
    return True


@companies_api_bp.route("/profile", methods=["GET"])
@login_required
def get_profile():
    """API para obter perfil da empresa"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    profile = current_user.company_profile
    
    profile_data = {
        'id': profile.id,
        'user_id': profile.user_id,
        'approved': profile.approved,
        'points_balance': profile.points_balance,
        'subscription_status': profile.subscription_status,
        'auctions_used': profile.auctions_used,
        'auctions_remaining': profile.auctions_remaining,
        'can_create_auctions': profile.can_create_auctions
    }
    
    # Descriptografar CNPJ para exibição
    if profile.cnpj:
        try:
            profile_data['cnpj'] = decrypt_cnpj(profile.cnpj)
        except Exception:
            profile_data['cnpj'] = 'Erro ao descriptografar CNPJ'
    
    return {'profile': profile_data}, 200


@companies_api_bp.route("/customers", methods=["GET"])
@login_required
def get_customers():
    """API para listar clientes"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    customers = CustomerProfile.query.order_by(CustomerProfile.id.desc()).limit(50).all()
    
    customers_data = []
    for customer in customers:
        customer_data = {
            'id': customer.id,
            'unique_id': customer.unique_id,
            'name': customer.user.name if customer.user else None,
            'points_balance': customer.points_balance
        }
        customers_data.append(customer_data)
    
    return {'customers': customers_data}, 200


@companies_api_bp.route("/transactions", methods=["GET"])
@login_required
def get_transactions():
    """API para obter histórico de transações da empresa"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    profile = current_user.company_profile
    
    transactions = PointsTransaction.query.filter_by(
        company_id=profile.id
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
            'customer_name': tx.customer.user.name if tx.customer and tx.customer.user else None
        }
        transactions_data.append(tx_data)
    
    return {'transactions': transactions_data}, 200


@companies_api_bp.route("/tokens", methods=["GET"])
@login_required
def get_tokens():
    """API para obter tokens gerados pela empresa"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    profile = current_user.company_profile
    
    page = request.args.get('page', 1, type=int)
    tokens_query = PointToken.query.filter_by(
        company_id=profile.id
    ).order_by(PointToken.created_at.desc())
    
    tokens = tokens_query.paginate(page=page, per_page=20, error_out=False)
    
    tokens_data = []
    for token in tokens.items:
        token_data = {
            'id': token.id,
            'token': token.token,
            'points': token.points,
            'status': token.status,
            'created_at': token.created_at.isoformat(),
            'expires_at': token.expires_at.isoformat() if token.expires_at else None,
            'redeemed_at': token.redeemed_at.isoformat() if token.redeemed_at else None,
            'customer_name': token.customer.user.name if token.customer and token.customer.user else None
        }
        tokens_data.append(token_data)
    
    return {
        'tokens': tokens_data,
        'pagination': {
            'page': tokens.page,
            'pages': tokens.pages,
            'per_page': tokens.per_page,
            'total': tokens.total
        }
    }, 200


@companies_api_bp.route("/tokens", methods=["POST"])
@login_required
def generate_tokens():
    """API para gerar tokens"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    profile = current_user.company_profile
    
    if not profile.approved:
        return {'error': 'Empresa não aprovada para gerar tokens'}, 403
    
    data = request.get_json()
    
    required_fields = ['quantity', 'points_per_token']
    for field in required_fields:
        if not data or not data.get(field):
            return {'error': f'Campo {field} é obrigatório'}, 400
    
    quantity = data['quantity']
    points_per_token = data['points_per_token']
    
    if quantity < 1 or quantity > 100:
        return {'error': 'Quantidade deve estar entre 1 e 100'}, 400
    
    if points_per_token < 1 or points_per_token > 1000:
        return {'error': 'Pontos por token deve estar entre 1 e 1000'}, 400
    
    try:
        tokens = generate_point_tokens(profile, quantity, points_per_token)
        
        tokens_data = []
        for token in tokens:
            token_data = {
                'id': token.id,
                'token': token.token,
                'points': token.points,
                'status': token.status,
                'created_at': token.created_at.isoformat(),
                'expires_at': token.expires_at.isoformat() if token.expires_at else None
            }
            tokens_data.append(token_data)
        
        return {
            'message': f'{len(tokens)} tokens gerados com sucesso!',
            'tokens': tokens_data
        }, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao gerar tokens'}, 500


@companies_api_bp.route("/tokens/<int:token_id>/qr-code", methods=["GET"])
@login_required
def generate_token_qr(token_id):
    """API para gerar QR Code de um token"""
    if not _require_company():
        return {'error': 'Acesso negado'}, 403
    
    try:
        token = PointToken.query.get_or_404(token_id)
        
        # Verificar se é token da empresa logada
        if token.company.user_id != current_user.id:
            return {'error': 'Token não pertence à sua empresa'}, 403
        
        # Verificar se token está ativo
        if token.status != 'active':
            return {'error': 'Token não está ativo'}, 400
        
        # Gerar QR Code
        qr_image = generate_token_qr_code_image(
            token_code=token.token,
            points=token.points,
            company_name=token.company.user.name,
            expires_at=token.expires_at.isoformat() if token.expires_at else None
        )
        
        # Retornar imagem para download
        response = make_response(qr_image)
        response.headers.set('Content-Type', 'image/png')
        response.headers.set('Content-Disposition', 'attachment', filename=f'qr_token_{token.token}.png')
        
        return response
        
    except Exception as e:
        return {'error': 'Erro interno ao gerar QR Code'}, 500


@companies_api_bp.route("/qr-transfer", methods=["POST"])
@login_required
def qr_transfer():
    """API para processar transferência via QR Code"""
    if not _require_company():
        return {'error': 'Acesso negado'}, 403
    
    profile = current_user.company_profile
    
    data = request.get_json()
    if not data:
        return {'error': 'Dados JSON são obrigatórios'}, 400
    
    qr_data = data.get("qr_data")
    points = data.get("points")
    
    if not qr_data or not points:
        return {'error': 'Dados do QR Code e pontos são obrigatórios'}, 400
    
    try:
        # Validar QR Code
        import json
        try:
            payload = json.loads(qr_data)
            qr_type = payload.get("type", "unknown")
        except json.JSONDecodeError:
            return {'error': 'QR Code com formato JSON inválido'}, 400
        
        # Escolher função de validação baseada no tipo
        if qr_type == "customer_qr":
            from ..qr_utils import parse_qr_code_data
            is_valid, payload, message = parse_qr_code_data(qr_data)
            if is_valid:
                customer_unique_id = payload.get("customer_unique_id")
        elif qr_type == "token_qr":
            from ..qr_utils import parse_token_qr_code_data
            is_valid, payload, message = parse_token_qr_code_data(qr_data)
            if is_valid:
                customer_unique_id = payload.get("token_code")
        else:
            return {'error': f'Tipo de QR Code não suportado: {qr_type}'}, 400
        
        if not is_valid:
            return {'error': f'QR Code inválido: {message}'}, 400
        
        # Buscar cliente pelo ID único
        if not customer_unique_id:
            return {'error': 'ID do cliente não encontrado no QR Code'}, 400
        
        customer = CustomerProfile.query.filter_by(unique_id=customer_unique_id).first()
        
        if not customer:
            return {'error': f'Cliente não encontrado: {customer_unique_id}'}, 404
        
        # Verificar se a empresa está aprovada
        if not profile.approved:
            return {'error': 'Empresa não aprovada para transferências'}, 403
        
        # Verificar se pontos é um número válido
        try:
            points = int(points)
            if points < 10:
                return {'error': 'Mínimo 10 pontos por transferência'}, 400
        except (ValueError, TypeError):
            return {'error': 'Quantidade de pontos inválida'}, 400
        
        # Retornar dados para processamento
        result = {
            "success": True,
            "customer_unique_id": customer_unique_id,
            "customer_name": customer.user.name if customer.user else "Cliente",
            "points": points,
            "amount_brl": points * COMPANY_POINT_COST,
            "message": f"Transferência de {points} pontos para {customer.user.name if customer.user else 'Cliente'} - R$ {points * COMPANY_POINT_COST:.2f}"
        }
        
        return result, 200
        
    except Exception as e:
        return {'error': 'Erro interno no processamento do QR Code'}, 500


@companies_api_bp.route("/redeemed-tokens", methods=["GET"])
@login_required
def get_redeemed_tokens():
    """API para obter tokens resgatados"""
    if not _require_company():
        return {'error': 'Acesso negado: apenas empresas'}, 403
    
    profile = current_user.company_profile
    
    page = request.args.get('page', 1, type=int)
    tokens_query = PointToken.query.filter_by(
        company_id=profile.id,
        status='redeemed'
    ).order_by(PointToken.redeemed_at.desc())
    
    tokens = tokens_query.paginate(page=page, per_page=20, error_out=False)
    
    tokens_data = []
    for token in tokens.items:
        token_data = {
            'id': token.id,
            'token': token.token,
            'points': token.points,
            'redeemed_at': token.redeemed_at.isoformat() if token.redeemed_at else None,
            'customer_name': token.customer.user.name if token.customer and token.customer.user else None
        }
        tokens_data.append(token_data)
    
    # Estatísticas
    total_redeemed = tokens_query.count()
    total_points_redeemed = sum(token.points for token in tokens.items)
    
    return {
        'tokens': tokens_data,
        'pagination': {
            'page': tokens.page,
            'pages': tokens.pages,
            'per_page': tokens.per_page,
            'total': tokens.total
        },
        'statistics': {
            'total_redeemed': total_redeemed,
            'total_points_redeemed': total_points_redeemed
        }
    }, 200


@companies_api_bp.route("/scan-customer-qr", methods=["POST"])
@login_required
def scan_customer_qr():
    """API para escanear QR Code do cliente"""
    # Verificar se o usuário é uma empresa
    if not _require_company():
        return {'error': 'Apenas empresas podem escanear QR Codes de clientes'}, 403
    
    profile = current_user.company_profile
    if not profile.approved:
        return {'error': 'Sua empresa precisa ser aprovada para escanear QR Codes'}, 403
    
    data = request.get_json()
    if not data or not data.get('qr_data'):
        return {'error': 'Dados do QR Code são obrigatórios'}, 400
    
    qr_data = data['qr_data']
    
    # Validar dados do QR Code do cliente
    try:
        from ..qr_utils import parse_customer_qr_data
        customer_unique_id = parse_customer_qr_data(qr_data)
        
        # Buscar cliente pelo unique_id
        customer = CustomerProfile.query.filter_by(unique_id=customer_unique_id).first()
        if not customer:
            return {'error': 'Cliente não encontrado'}, 404
        
        # Verificar se o QR Code ainda é válido
        from ..qr_utils import is_qr_code_expired
        if is_qr_code_expired(qr_data):
            return {'error': 'QR Code expirado. Peça para o cliente gerar um novo.'}, 400
        
        # Retornar dados do cliente
        customer_data = {
            'id': customer.id,
            'user_id': customer.user_id,
            'unique_id': customer.unique_id,
            'points_balance': customer.points_balance,
            'phone': customer.phone,
            'name': customer.user.name,
            'email': customer.user.email,
            'valid': True,
            'expired': False
        }
        
        return {'customer': customer_data}, 200
        
    except Exception as e:
        return {'error': f'QR Code inválido: {str(e)}'}, 400


@companies_api_bp.route("/generate-token-for-customer", methods=["POST"])
@login_required
def generate_token_for_customer():
    """API para gerar token para um cliente específico"""
    # Verificar se o usuário é uma empresa
    if not _require_company():
        return {'error': 'Apenas empresas podem gerar tokens'}, 403
    
    profile = current_user.company_profile
    if not profile.approved:
        return {'error': 'Sua empresa precisa ser aprovada para gerar tokens'}, 403
    
    data = request.get_json()
    if not data or not data.get('customer_id'):
        return {'error': 'ID do cliente é obrigatório'}, 400
    
    points = data.get('points', 50)  # Padrão de 50 pontos
    
    try:
        # Verificar se a empresa tem pontos suficientes
        if profile.points_balance < points:
            return {'error': 'Saldo de pontos insuficiente'}, 400
        
        # Gerar token
        tokens = generate_point_tokens(profile, 1, points)
        
        if not tokens:
            return {'error': 'Erro ao gerar token'}, 500
        
        # Marcar token como resgatado pelo cliente (simulação)
        token = tokens[0]
        token.customer_id = data['customer_id']
        token.status = 'redeemed'
        token.redeemed_at = db.func.now()
        
        # Deduzir pontos da empresa
        profile.points_balance -= points
        
        # Adicionar pontos ao cliente
        customer = CustomerProfile.query.get(data['customer_id'])
        if customer:
            customer.points_balance += points
            
            # Criar transação
            transaction = PointsTransaction(
                customer_id=customer.id,
                company_id=profile.id,
                points=points,
                type='token_redemption',
                description=f'Token {token.token} resgatado'
            )
            db.session.add(transaction)
        
        db.session.commit()
        
        return {
            'message': f'Token gerado com sucesso! {points} pontos adicionados ao cliente.',
            'token': token.token
        }, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': f'Erro ao gerar token: {str(e)}'}, 500