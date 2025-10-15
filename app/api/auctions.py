"""
API REST para leilões
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from .. import db
from ..models import Role, Auction, CustomerProfile, PrizeRedemption, Bid
from ..models_subscription import AuctionRequest
from ..services import place_bid
from werkzeug.utils import secure_filename
import os

auctions_api_bp = Blueprint("auctions_api", __name__)


@auctions_api_bp.route("/", methods=["GET"])
def list_auctions():
    """API para listar leilões ativos"""
    auctions = Auction.query.filter_by(active=True).order_by(Auction.ends_at.asc()).all()
    
    auctions_data = []
    for auction in auctions:
        auction_data = {
            'id': auction.id,
            'title': auction.title,
            'description': auction.description,
            'points_required': auction.points_required,
            'current_min_bid': auction.current_min_bid,
            'ends_at': auction.ends_at.isoformat() if auction.ends_at else None,
            'active': auction.active,
            'image_path': auction.image_path,
            'winner_customer_id': auction.winner_customer_id,
            'highest_bid': auction.highest_bid
        }
        auctions_data.append(auction_data)
    
    return {'auctions': auctions_data}, 200


@auctions_api_bp.route("/<int:auction_id>", methods=["GET"])
def get_auction(auction_id):
    """API para obter detalhes de um leilão"""
    auction = Auction.query.get_or_404(auction_id)
    
    auction_data = {
        'id': auction.id,
        'title': auction.title,
        'description': auction.description,
        'points_required': auction.points_required,
        'current_min_bid': auction.current_min_bid,
        'ends_at': auction.ends_at.isoformat() if auction.ends_at else None,
        'active': auction.active,
        'image_path': auction.image_path,
        'winner_customer_id': auction.winner_customer_id,
        'highest_bid': auction.highest_bid,
        'bids': []
    }
    
    # Adicionar lances se solicitado
    if request.args.get('include_bids', 'false').lower() == 'true':
        bids = Bid.query.filter_by(auction_id=auction_id).order_by(Bid.created_at.desc()).limit(10).all()
        for bid in bids:
            bid_data = {
                'id': bid.id,
                'points': bid.points,
                'created_at': bid.created_at.isoformat(),
                'customer_name': bid.customer.user.name if bid.customer and bid.customer.user else None
            }
            auction_data['bids'].append(bid_data)
    
    return {'auction': auction_data}, 200


@auctions_api_bp.route("/", methods=["POST"])
@login_required
def create_auction():
    """API para criar leilão"""
    # Verificação básica de permissão
    if current_user.role not in [Role.admin.value, Role.company.value]:
        return {'error': 'Permissão negada'}, 403
    
    # Verificação específica para empresas
    if current_user.role == Role.company.value:
        company = current_user.company_profile
        
        if not company.approved:
            return {'error': 'Sua empresa precisa ser aprovada pelo admin para criar leilões'}, 403
    
    data = request.get_json()
    
    required_fields = ['title', 'description', 'points_required', 'ends_at']
    for field in required_fields:
        if not data or not data.get(field):
            return {'error': f'Campo {field} é obrigatório'}, 400
    
    try:
        ends_at = datetime.fromisoformat(data['ends_at'].replace('Z', '+00:00'))
    except ValueError:
        return {'error': 'Formato de data inválido. Use ISO 8601'}, 400
    
    auction = Auction(
        title=data['title'],
        description=data['description'],
        points_required=data['points_required'],
        ends_at=ends_at,
        active=True
    )
    
    db.session.add(auction)
    db.session.commit()
    
    return {'message': 'Leilão criado!', 'auction_id': auction.id}, 201


@auctions_api_bp.route("/<int:auction_id>/bid", methods=["POST"])
@login_required
def place_bid_api(auction_id):
    """API para dar lance em leilão"""
    auction = Auction.query.get_or_404(auction_id)
    
    customer = getattr(current_user, "customer_profile", None)
    if not customer:
        return {'error': 'Apenas clientes podem dar lances'}, 403
    
    data = request.get_json()
    if not data or not data.get('points'):
        return {'error': 'Quantidade de pontos é obrigatória'}, 400
    
    try:
        place_bid(customer, auction, data['points'])
        return {'message': 'Lance registrado!'}, 200
    except Exception as e:
        db.session.rollback()
        return {'error': str(e)}, 400


@auctions_api_bp.route("/<int:auction_id>/redeem", methods=["POST"])
@login_required
def redeem_prize_api(auction_id):
    """API para resgatar prêmio"""
    auction = Auction.query.get_or_404(auction_id)
    
    # Verifica se o usuário atual é o vencedor
    customer = getattr(current_user, "customer_profile", None)
    if not customer or auction.winner_customer_id != customer.id:
        return {'error': 'Apenas o vencedor do leilão pode resgatar o prêmio'}, 403
    
    # Verifica se já existe um resgate para este leilão
    existing_redemption = PrizeRedemption.query.filter_by(
        auction_id=auction_id,
        customer_id=customer.id
    ).first()
    
    if existing_redemption:
        return {'error': 'Você já solicitou o resgate deste prêmio'}, 400
    
    data = request.get_json()
    required_fields = ['email', 'full_name']
    
    for field in required_fields:
        if not data or not data.get(field):
            return {'error': f'Campo {field} é obrigatório'}, 400
    
    try:
        redemption = PrizeRedemption(
            auction_id=auction_id,
            customer_id=customer.id,
            email=data['email'],
            full_name=data['full_name'],
            address=data.get('address', ''),
            city=data.get('city', ''),
            state=data.get('state', ''),
            zip_code=data.get('zip_code', ''),
            phone=data.get('phone', '')
        )
        db.session.add(redemption)
        db.session.commit()
        
        return {'message': 'Solicitação de resgate enviada!'}, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro ao processar resgate'}, 500


@auctions_api_bp.route("/manage", methods=["GET"])
@login_required
def manage_auctions():
    """API para gerenciar leilões (admin)"""
    if current_user.role != Role.admin.value:
        return {'error': 'Apenas admin pode gerenciar leilões'}, 403
    
    # Parâmetros de filtro
    status = request.args.get("status", "all")
    q = request.args.get("q", "").strip()
    
    query = Auction.query
    
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Auction.title.ilike(like), Auction.description.ilike(like)))
    
    if status == "active":
        query = query.filter_by(active=True)
    elif status == "inactive":
        query = query.filter_by(active=False)
    
    auctions = query.order_by(Auction.ends_at.desc()).all()
    
    auctions_data = []
    for auction in auctions:
        auction_data = {
            'id': auction.id,
            'title': auction.title,
            'description': auction.description,
            'points_required': auction.points_required,
            'current_min_bid': auction.current_min_bid,
            'ends_at': auction.ends_at.isoformat() if auction.ends_at else None,
            'active': auction.active,
            'image_path': auction.image_path,
            'winner_customer_id': auction.winner_customer_id,
            'highest_bid': auction.highest_bid
        }
        auctions_data.append(auction_data)
    
    return {'auctions': auctions_data}, 200


@auctions_api_bp.route("/<int:auction_id>/toggle", methods=["POST"])
@login_required
def toggle_auction(auction_id):
    """API para ativar/desativar leilão (admin)"""
    if current_user.role != Role.admin.value:
        return {'error': 'Apenas admin pode gerenciar leilões'}, 403
    
    auction = Auction.query.get_or_404(auction_id)
    auction.active = not auction.active
    db.session.commit()
    
    status = "ativado" if auction.active else "desativado"
    return {'message': f'Leilão {status} com sucesso!'}, 200


@auctions_api_bp.route("/<int:auction_id>", methods=["DELETE"])
@login_required
def delete_auction(auction_id):
    """API para excluir leilão (admin)"""
    if current_user.role != Role.admin.value:
        return {'error': 'Apenas admin pode excluir leilões'}, 403
    
    auction = Auction.query.get_or_404(auction_id)
    
    # Excluir todos os lances relacionados primeiro
    Bid.query.filter_by(auction_id=auction_id).delete()
    
    # Excluir todos os resgates relacionados
    PrizeRedemption.query.filter_by(auction_id=auction_id).delete()
    
    db.session.delete(auction)
    db.session.commit()
    
    return {'message': 'Leilão removido com sucesso!'}, 200