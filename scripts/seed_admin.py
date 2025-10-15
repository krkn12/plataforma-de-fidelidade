"""
Script para criar usuário admin padrão
"""
from app.models import User

def create_admin_user():
    """Cria usuário admin padrão no banco"""

    # Verificar se admin já existe
    existing_admin = User.query.filter_by(email="admin@local").first()
    if existing_admin:
        print("ℹ️ Usuário admin já existe")
        return

    # Criar novo admin
    admin = User(
        email="admin@local",
        name="Administrador",
        role="admin"
    )
    admin.set_password("admin123")

    from app.models import db
    db.session.add(admin)
    db.session.commit()

    print("✅ Usuário admin criado com sucesso!")
    print("   📧 Email: admin@local")
    print("   🔑 Senha: admin123")
    print("   ⚠️  Mude a senha em produção!")