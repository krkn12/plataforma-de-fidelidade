"""
API REST para autenticação
"""
from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from .. import db
from ..models import User, Role, CompanyProfile, CustomerProfile
from ..security import encrypt_cnpj, encrypt_cpf
import uuid

auth_api_bp = Blueprint("auth_api", __name__)


@auth_api_bp.route("/login", methods=["POST"])
def login():
    """API de login"""
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return {'error': 'Email e senha são obrigatórios'}, 400
    
    email = data['email'].lower().strip()
    password = data['password']
    
    # Validação básica de email
    if '@' not in email or '.' not in email:
        return {'error': 'Formato de email inválido'}, 400
    
    user = User.query.filter_by(email=email).first()
    
    if user and user.check_password(password):
        login_user(user)
        
        # Retornar informações do usuário
        user_data = {
            'id': user.id,
            'email': user.email,
            'name': user.name,
            'role': user.role
        }
        
        # Adicionar informações específicas do perfil
        if user.role == Role.company.value:
            company = CompanyProfile.query.filter_by(user_id=user.id).first()
            if company:
                user_data['company_id'] = company.id
                user_data['approved'] = company.approved
                user_data['points_balance'] = company.points_balance
                
        elif user.role == Role.customer.value:
            customer = CustomerProfile.query.filter_by(user_id=user.id).first()
            if customer:
                user_data['customer_id'] = customer.id
                user_data['unique_id'] = customer.unique_id
                user_data['points_balance'] = customer.points_balance
        
        return {'message': 'Login realizado com sucesso!', 'user': user_data}, 200
    else:
        return {'error': 'Credenciais inválidas'}, 401


@auth_api_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """API de logout"""
    logout_user()
    return {'message': 'Logout realizado com sucesso!'}, 200


@auth_api_bp.route("/register/company", methods=["POST"])
def register_company():
    """API de registro de empresa"""
    data = request.get_json()
    
    required_fields = ['name', 'email', 'password', 'cnpj']
    for field in required_fields:
        if not data or not data.get(field):
            return {'error': f'Campo {field} é obrigatório'}, 400
    
    name = data['name'].strip()
    email = data['email'].lower().strip()
    cnpj = ''.join(filter(str.isdigit, data['cnpj'].strip()))
    password = data['password']
    
    # Validações básicas
    if len(name) > 100:
        return {'error': 'Nome muito longo'}, 400
    
    if '@' not in email or '.' not in email:
        return {'error': 'Formato de email inválido'}, 400
    
    if len(password) < 6:
        return {'error': 'Senha deve ter pelo menos 6 caracteres'}, 400
    
    # Verificar se email já existe
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return {'error': 'Este email já está cadastrado'}, 400
    
    # Verificar se CNPJ já existe
    existing_cnpj = CompanyProfile.query.filter_by(cnpj=encrypt_cnpj(cnpj)).first()
    if existing_cnpj:
        return {'error': 'Este CNPJ já está cadastrado'}, 400
    
    try:
        user = User(email=email, name=name, role=Role.company.value)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        profile = CompanyProfile(user_id=user.id, cnpj=encrypt_cnpj(cnpj), approved=False)
        db.session.add(profile)
        db.session.commit()
        
        return {'message': 'Empresa cadastrada! Aguarde aprovação do admin.'}, 201
        
    except Exception as e:
        db.session.rollback()
        return {'error': 'Erro interno do servidor. Tente novamente.'}, 500


@auth_api_bp.route("/register/customer", methods=["POST"])
def register_customer():
    """API de registro de cliente"""
    data = request.get_json()
    
    required_fields = ['name', 'email', 'password', 'cpf']
    for field in required_fields:
        if not data or not data.get(field):
            return {'error': f'Campo {field} é obrigatório'}, 400
    
    # Campos opcionais
    phone = data.get('phone', '').strip() if data.get('phone') else None
    
    name = data['name'].strip()
    email = data['email'].lower().strip()
    cpf = ''.join(filter(str.isdigit, data['cpf'].strip()))
    password = data['password']
    
    # Validações básicas
    if len(name) > 100:
        return {'error': 'Nome muito longo'}, 400
    
    if '@' not in email or '.' not in email:
        return {'error': 'Formato de email inválido'}, 400
    
    if len(password) < 6:
        return {'error': 'Senha deve ter pelo menos 6 caracteres'}, 400
    
    # Verificar se email já existe
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return {'error': 'Este email já está cadastrado'}, 400
    
    # Verificar se CPF já existe
    existing_cpf = CustomerProfile.query.filter_by(cpf=encrypt_cpf(cpf)).first()
    if existing_cpf:
        return {'error': 'Este CPF já está cadastrado'}, 400
    
    try:
        user = User(email=email, name=name, role=Role.customer.value)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        profile = CustomerProfile(user_id=user.id, unique_id=str(uuid.uuid4())[:8], cpf=encrypt_cpf(cpf), phone=phone)
        db.session.add(profile)
        db.session.commit()
        
        return {'message': 'Cliente cadastrado! Faça login.'}, 201
        
    except Exception as e:
        db.session.rollback()
        print(f"Erro no registro de cliente: {e}")
        import traceback
        traceback.print_exc()
        return {'error': f'Erro interno do servidor: {str(e)}'}, 500


@auth_api_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():
    """API para obter informações do usuário atual"""
    user_data = {
        'id': current_user.id,
        'email': current_user.email,
        'name': current_user.name,
        'role': current_user.role
    }
    
    # Adicionar informações específicas do perfil
    if current_user.role == Role.company.value:
        company = current_user.company_profile
        if company:
            user_data['company_id'] = company.id
            user_data['approved'] = company.approved
            user_data['points_balance'] = company.points_balance
            
    elif current_user.role == Role.customer.value:
        customer = current_user.customer_profile
        if customer:
            user_data['customer_id'] = customer.id
            user_data['unique_id'] = customer.unique_id
            user_data['points_balance'] = customer.points_balance
            user_data['phone'] = customer.phone
    
    return {'user': user_data}, 200


# Rota de login para o Flask-Login (não API)
@auth_api_bp.route("/login", methods=["GET", "POST"])
def login_page():
    """Página de login para redirecionamento do Flask-Login"""
    # Esta rota é usada apenas para redirecionamento do Flask-Login
    # A API real está em /api/auth/login (POST)
    
    # Se for uma requisição API, retorna erro adequado
    if request.path.startswith('/api/') or request.headers.get('Content-Type') == 'application/json':
        return {
            'error': 'Use POST /api/auth/login para fazer login via API.',
            'message': 'Esta rota é apenas para redirecionamento do Flask-Login.'
        }, 400
    
    # Se for requisição normal, redireciona para frontend
    return {
        'redirect': 'http://localhost:5173/login',
        'message': 'Redirecionando para página de login...'
    }