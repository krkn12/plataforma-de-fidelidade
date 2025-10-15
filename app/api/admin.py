"""
API REST para admin
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import Role, CompanyProfile, PrizeRedemption, User
from ..security import decrypt_cnpj

admin_api_bp = Blueprint("admin_api", __name__)


def _require_admin():
    """Verifica se o usuário é admin"""
    if not current_user.is_authenticated or current_user.role != Role.admin.value:
        return False
    return True


@admin_api_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    """API para obter estatísticas do dashboard admin"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    # Estatísticas básicas para o dashboard admin
    total_companies = CompanyProfile.query.count()
    approved_companies = CompanyProfile.query.filter_by(approved=True).count()
    pending_companies = CompanyProfile.query.filter_by(approved=False).count()
    
    total_redemptions = PrizeRedemption.query.count()
    pending_redemptions = PrizeRedemption.query.filter_by(status='pending').count()
    
    dashboard_data = {
        'companies': {
            'total': total_companies,
            'approved': approved_companies,
            'pending': pending_companies
        },
        'redemptions': {
            'total': total_redemptions,
            'pending': pending_redemptions
        }
    }
    
    return {'dashboard': dashboard_data}, 200


@admin_api_bp.route("/companies", methods=["GET"])
@login_required
def get_companies():
    """API para listar empresas"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    pending = CompanyProfile.query.filter_by(approved=False).all()
    approved = CompanyProfile.query.filter_by(approved=True).all()
    
    companies_data = {
        'pending': [],
        'approved': []
    }
    
    # Descriptografar CNPJ para exibição
    for company in pending:
        company_data = {
            'id': company.id,
            'user_id': company.user_id,
            'name': company.user.name if company.user else None,
            'email': company.user.email if company.user else None,
            'cnpj': decrypt_cnpj(company.cnpj) if company.cnpj else "N/A",
            'approved': company.approved,
            'created_at': company.created_at.isoformat() if company.created_at else None
        }
        companies_data['pending'].append(company_data)
    
    for company in approved:
        company_data = {
            'id': company.id,
            'user_id': company.user_id,
            'name': company.user.name if company.user else None,
            'email': company.user.email if company.user else None,
            'cnpj': decrypt_cnpj(company.cnpj) if company.cnpj else "N/A",
            'approved': company.approved,
            'points_balance': company.points_balance,
            'created_at': company.created_at.isoformat() if company.created_at else None
        }
        companies_data['approved'].append(company_data)
    
    return companies_data, 200


@admin_api_bp.route("/companies/<int:company_id>/approve", methods=["POST"])
@login_required
def approve_company(company_id):
    """API para aprovar empresa"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    company = CompanyProfile.query.get_or_404(company_id)
    company.approved = True
    db.session.commit()
    
    return {'message': 'Empresa aprovada'}, 200


@admin_api_bp.route("/companies/<int:company_id>/revoke", methods=["POST"])
@login_required
def revoke_company(company_id):
    """API para revogar aprovação de empresa"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    company = CompanyProfile.query.get_or_404(company_id)
    company.approved = False
    db.session.commit()
    
    return {'message': 'Aprovação revogada'}, 200


@admin_api_bp.route("/prize-redemptions", methods=["GET"])
@login_required
def get_prize_redemptions():
    """API para listar resgates de prêmios"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    pending = PrizeRedemption.query.filter_by(status='pending').order_by(PrizeRedemption.created_at.desc()).all()
    shipped = PrizeRedemption.query.filter_by(status='shipped').order_by(PrizeRedemption.created_at.desc()).all()
    delivered = PrizeRedemption.query.filter_by(status='delivered').order_by(PrizeRedemption.created_at.desc()).all()
    
    redemptions_data = {
        'pending': [],
        'shipped': [],
        'delivered': []
    }
    
    for redemption in pending:
        redemption_data = {
            'id': redemption.id,
            'auction_id': redemption.auction_id,
            'customer_id': redemption.customer_id,
            'customer_name': redemption.customer.user.name if redemption.customer and redemption.customer.user else None,
            'email': redemption.email,
            'full_name': redemption.full_name,
            'address': redemption.address,
            'city': redemption.city,
            'state': redemption.state,
            'zip_code': redemption.zip_code,
            'phone': redemption.phone,
            'status': redemption.status,
            'created_at': redemption.created_at.isoformat() if redemption.created_at else None
        }
        redemptions_data['pending'].append(redemption_data)
    
    for redemption in shipped:
        redemption_data = {
            'id': redemption.id,
            'auction_id': redemption.auction_id,
            'customer_id': redemption.customer_id,
            'customer_name': redemption.customer.user.name if redemption.customer and redemption.customer.user else None,
            'email': redemption.email,
            'full_name': redemption.full_name,
            'address': redemption.address,
            'city': redemption.city,
            'state': redemption.state,
            'zip_code': redemption.zip_code,
            'phone': redemption.phone,
            'status': redemption.status,
            'created_at': redemption.created_at.isoformat() if redemption.created_at else None
        }
        redemptions_data['shipped'].append(redemption_data)
    
    for redemption in delivered:
        redemption_data = {
            'id': redemption.id,
            'auction_id': redemption.auction_id,
            'customer_id': redemption.customer_id,
            'customer_name': redemption.customer.user.name if redemption.customer and redemption.customer.user else None,
            'email': redemption.email,
            'full_name': redemption.full_name,
            'address': redemption.address,
            'city': redemption.city,
            'state': redemption.state,
            'zip_code': redemption.zip_code,
            'phone': redemption.phone,
            'status': redemption.status,
            'created_at': redemption.created_at.isoformat() if redemption.created_at else None
        }
        redemptions_data['delivered'].append(redemption_data)
    
    return redemptions_data, 200


@admin_api_bp.route("/prize-redemptions/<int:redemption_id>/mark-shipped", methods=["POST"])
@login_required
def mark_redemption_shipped(redemption_id):
    """API para marcar resgate como enviado"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    redemption = PrizeRedemption.query.get_or_404(redemption_id)
    redemption.status = 'shipped'
    db.session.commit()
    
    return {'message': 'Prêmio marcado como enviado'}, 200


@admin_api_bp.route("/prize-redemptions/<int:redemption_id>/mark-delivered", methods=["POST"])
@login_required
def mark_redemption_delivered(redemption_id):
    """API para marcar resgate como entregue"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    redemption = PrizeRedemption.query.get_or_404(redemption_id)
    redemption.status = 'delivered'
    db.session.commit()
    
    return {'message': 'Prêmio marcado como entregue'}, 200


@admin_api_bp.route("/prize-redemptions/<int:redemption_id>/delete", methods=["DELETE"])
@login_required
def delete_redemption(redemption_id):
    """API para deletar resgate"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    redemption = PrizeRedemption.query.get_or_404(redemption_id)
    db.session.delete(redemption)
    db.session.commit()
    
    return {'message': 'Solicitação de resgate removida'}, 200


@admin_api_bp.route("/users", methods=["GET"])
@login_required
def get_users():
    """API para listar usuários"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    # Parâmetros de filtro
    role = request.args.get("role", "all")
    page = request.args.get('page', 1, type=int)
    
    query = User.query
    
    if role != "all":
        query = query.filter_by(role=role)
    
    users = query.order_by(User.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    
    users_data = []
    for user in users.items:
        user_data = {
            'id': user.id,
            'email': user.email,
            'name': user.name,
            'role': user.role,
            'created_at': user.created_at.isoformat() if user.created_at else None
        }
        
        # Adicionar informações específicas do perfil
        if user.role == Role.company.value:
            company = CompanyProfile.query.filter_by(user_id=user.id).first()
            if company:
                user_data['company_id'] = company.id
                user_data['approved'] = company.approved
                user_data['points_balance'] = company.points_balance
        elif user.role == Role.customer.value:
            from ..models import CustomerProfile
            customer = CustomerProfile.query.filter_by(user_id=user.id).first()
            if customer:
                user_data['customer_id'] = customer.id
                user_data['unique_id'] = customer.unique_id
                user_data['points_balance'] = customer.points_balance
        
        users_data.append(user_data)
    
    return {
        'users': users_data,
        'pagination': {
            'page': users.page,
            'pages': users.pages,
            'per_page': users.per_page,
            'total': users.total
        }
    }, 200


@admin_api_bp.route("/users/<int:user_id>", methods=["GET"])
@login_required
def get_user(user_id):
    """API para obter detalhes de um usuário"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    user = User.query.get_or_404(user_id)
    
    user_data = {
        'id': user.id,
        'email': user.email,
        'name': user.name,
        'role': user.role,
        'created_at': user.created_at.isoformat() if user.created_at else None
    }
    
    # Adicionar informações específicas do perfil
    if user.role == Role.company.value:
        company = CompanyProfile.query.filter_by(user_id=user.id).first()
        if company:
            user_data['company'] = {
                'id': company.id,
                'approved': company.approved,
                'points_balance': company.points_balance,
                'subscription_status': company.subscription_status,
                'auctions_used': company.auctions_used,
                'auctions_remaining': company.auctions_remaining
            }
    elif user.role == Role.customer.value:
        from ..models import CustomerProfile
        customer = CustomerProfile.query.filter_by(user_id=user.id).first()
        if customer:
            user_data['customer'] = {
                'id': customer.id,
                'unique_id': customer.unique_id,
                'points_balance': customer.points_balance,
                'phone': customer.phone
            }
    
    return {'user': user_data}, 200


@admin_api_bp.route("/stats", methods=["GET"])
@login_required
def get_stats():
    """API para obter estatísticas gerais"""
    if not _require_admin():
        return {'error': 'Apenas admin'}, 403
    
    # Estatísticas de usuários
    total_users = User.query.count()
    admin_users = User.query.filter_by(role=Role.admin.value).count()
    company_users = User.query.filter_by(role=Role.company.value).count()
    customer_users = User.query.filter_by(role=Role.customer.value).count()
    
    # Estatísticas de empresas
    total_companies = CompanyProfile.query.count()
    approved_companies = CompanyProfile.query.filter_by(approved=True).count()
    
    # Estatísticas de resgates
    total_redemptions = PrizeRedemption.query.count()
    pending_redemptions = PrizeRedemption.query.filter_by(status='pending').count()
    shipped_redemptions = PrizeRedemption.query.filter_by(status='shipped').count()
    delivered_redemptions = PrizeRedemption.query.filter_by(status='delivered').count()
    
    stats_data = {
        'users': {
            'total': total_users,
            'admin': admin_users,
            'company': company_users,
            'customer': customer_users
        },
        'companies': {
            'total': total_companies,
            'approved': approved_companies,
            'pending': total_companies - approved_companies
        },
        'redemptions': {
            'total': total_redemptions,
            'pending': pending_redemptions,
            'shipped': shipped_redemptions,
            'delivered': delivered_redemptions
        }
    }
    
    return {'stats': stats_data}, 200