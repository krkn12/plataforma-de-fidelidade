"""
API REST para sistema de avaliações e reputação
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from ..models_reputation import Rating, RatingType, UserReputation, ReputationEvent, ReputationService, ReputationLevel
from ..models import Role

reputation_api_bp = Blueprint("reputation_api", __name__)

@reputation_api_bp.route("/rate", methods=["POST"])
@login_required
def create_rating():
    """Cria uma nova avaliação"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Dados JSON obrigatórios'}), 400

        required_fields = ['rated_user_id', 'rating_type', 'score']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo {field} é obrigatório'}), 400

        rated_user_id = data['rated_user_id']
        rating_type = data['rating_type']
        score = data['score']
        comment = data.get('comment', '').strip()
        auction_id = data.get('auction_id')

        # Verificar se pode avaliar
        if not Rating.can_rate(current_user.id, rated_user_id, rating_type, auction_id):
            return jsonify({'error': 'Não é possível avaliar este usuário neste contexto'}), 400

        # Criar avaliação
        rating = Rating(
            rater_id=current_user.id,
            rated_id=rated_user_id,
            rating_type=rating_type,
            score=score,
            comment=comment if comment else None,
            auction_id=auction_id
        )

        current_app.db.session.add(rating)

        # Atualizar reputação do usuário avaliado
        UserReputation.update_reputation(rated_user_id)

        # Criar evento de reputação
        points = (score - 3) * 10  # -20 a +20 pontos baseado na avaliação
        ReputationEvent.create_event(
            user_id=rated_user_id,
            event_type=f"rating_{rating_type}",
            points=points,
            description=f"Avaliação de {current_user.name}: {score} estrelas",
            reference_id=rating.id,
            reference_type='rating'
        )

        current_app.db.session.commit()

        return jsonify({
            'message': 'Avaliação criada com sucesso',
            'rating': rating.to_dict()
        }), 201

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.db.session.rollback()
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/user/<int:user_id>", methods=["GET"])
def get_user_reputation(user_id):
    """Obtém reputação de um usuário"""
    try:
        reputation = UserReputation.get_or_create(user_id)

        # Calcular reputação atual se necessário
        if (datetime.utcnow() - reputation.last_calculated).days > 1:
            reputation = UserReputation.update_reputation(user_id)

        return jsonify({
            'reputation': reputation.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/user/<int:user_id>/ratings", methods=["GET"])
def get_user_ratings(user_id):
    """Obtém avaliações de um usuário"""
    try:
        # Parâmetros de paginação
        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)
        rating_type = request.args.get('type')

        # Query base
        query = Rating.query.filter_by(rated_id=user_id)

        if rating_type:
            query = query.filter_by(rating_type=rating_type)

        # Ordenar por data (mais recentes primeiro)
        ratings = query.order_by(Rating.created_at.desc())\
                      .limit(limit).offset(offset).all()

        return jsonify({
            'ratings': [rating.to_dict() for rating in ratings],
            'total': query.count(),
            'limit': limit,
            'offset': offset
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/company/<int:company_id>/reputation", methods=["GET"])
def get_company_reputation(company_id):
    """Calcula e retorna reputação detalhada de empresa"""
    try:
        reputation_data = ReputationService.calculate_company_reputation(company_id)

        if reputation_data is None:
            return jsonify({'error': 'Empresa não encontrada'}), 404

        return jsonify({
            'company_reputation': reputation_data
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/customer/<int:customer_id>/reputation", methods=["GET"])
def get_customer_reputation(customer_id):
    """Calcula e retorna reputação detalhada de cliente"""
    try:
        reputation_data = ReputationService.calculate_customer_reputation(customer_id)

        if reputation_data is None:
            return jsonify({'error': 'Cliente não encontrado'}), 404

        return jsonify({
            'customer_reputation': reputation_data
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/leaderboard", methods=["GET"])
def get_reputation_leaderboard():
    """Retorna ranking de reputação"""
    try:
        # Parâmetros
        user_type = request.args.get('type', 'all')  # 'company', 'customer', 'all'
        limit = request.args.get('limit', 50, type=int)

        # Buscar reputações ordenadas por pontuação
        query = UserReputation.query

        if user_type != 'all':
            # Filtrar por tipo de usuário
            if user_type == 'company':
                company_ids = [u.id for u in current_app.models.User.query.filter_by(role=Role.company.value).all()]
                query = query.filter(UserReputation.user_id.in_(company_ids))
            elif user_type == 'customer':
                customer_ids = [u.id for u in current_app.models.User.query.filter_by(role=Role.customer.value).all()]
                query = query.filter(UserReputation.user_id.in_(customer_ids))

        # Ordenar por pontuação ponderada
        reputations = query.order_by(UserReputation.weighted_score.desc())\
                          .limit(limit).all()

        # Adicionar informações do usuário
        leaderboard = []
        for rep in reputations:
            user = rep.user
            leaderboard.append({
                'user_id': user.id,
                'name': user.name,
                'user_type': user.role,
                'reputation': rep.to_dict(),
                'rank': len(leaderboard) + 1
            })

        return jsonify({
            'leaderboard': leaderboard,
            'total': len(leaderboard)
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/events/<int:user_id>", methods=["GET"])
@login_required
def get_user_reputation_events(user_id):
    """Obtém eventos de reputação de um usuário"""
    try:
        # Verificar se pode ver eventos (próprio usuário ou admin)
        if current_user.id != user_id and current_user.role != Role.admin.value:
            return jsonify({'error': 'Não autorizado'}), 403

        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)

        events = ReputationEvent.query.filter_by(user_id=user_id)\
            .order_by(ReputationEvent.created_at.desc())\
            .limit(limit).offset(offset).all()

        return jsonify({
            'events': [event.to_dict() for event in events],
            'total': ReputationEvent.query.filter_by(user_id=user_id).count()
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500

@reputation_api_bp.route("/types", methods=["GET"])
def get_rating_types():
    """Retorna tipos de avaliação disponíveis"""
    return jsonify({
        'rating_types': [
            {
                'value': RatingType.COMPANY_TO_CUSTOMER,
                'label': 'Empresa avalia Cliente',
                'description': 'Avaliação de empresas sobre clientes'
            },
            {
                'value': RatingType.CUSTOMER_TO_COMPANY,
                'label': 'Cliente avalia Empresa',
                'description': 'Avaliação de clientes sobre empresas'
            },
            {
                'value': RatingType.AUCTION_EXPERIENCE,
                'label': 'Experiência no Leilão',
                'description': 'Avaliação da experiência em leilões'
            },
            {
                'value': RatingType.PRIZE_DELIVERY,
                'label': 'Entrega de Prêmio',
                'description': 'Avaliação da entrega de prêmios'
            }
        ]
    }), 200

@reputation_api_bp.route("/levels", methods=["GET"])
def get_reputation_levels():
    """Retorna níveis de reputação e benefícios"""
    return jsonify({
        'levels': {
            'bronze': {
                'name': 'Bronze',
                'min_score': 0,
                'max_score': 59,
                'benefits': ReputationLevel.get_benefits('bronze')
            },
            'silver': {
                'name': 'Prata',
                'min_score': 60,
                'max_score': 74,
                'benefits': ReputationLevel.get_benefits('silver')
            },
            'gold': {
                'name': 'Ouro',
                'min_score': 75,
                'max_score': 84,
                'benefits': ReputationLevel.get_benefits('gold')
            },
            'platinum': {
                'name': 'Platina',
                'min_score': 85,
                'max_score': 94,
                'benefits': ReputationLevel.get_benefits('platinum')
            },
            'diamond': {
                'name': 'Diamante',
                'min_score': 95,
                'max_score': 100,
                'benefits': ReputationLevel.get_benefits('diamond')
            }
        }
    }), 200

@reputation_api_bp.route("/user/<int:user_id>/can-rate", methods=["POST"])
@login_required
def check_can_rate(user_id):
    """Verifica se usuário pode avaliar outro"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Dados JSON obrigatórios'}), 400

        rating_type = data.get('rating_type')
        auction_id = data.get('auction_id')

        if not rating_type:
            return jsonify({'error': 'rating_type é obrigatório'}), 400

        can_rate = Rating.can_rate(current_user.id, user_id, rating_type, auction_id)

        return jsonify({
            'can_rate': can_rate,
            'reason': 'Avaliação permitida' if can_rate else 'Já avaliou este usuário neste contexto'
        }), 200

    except Exception as e:
        return jsonify({'error': f'Erro interno: {str(e)}'}), 500