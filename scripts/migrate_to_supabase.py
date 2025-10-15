#!/usr/bin/env python3
"""
Script para migrar dados do SQLite para Supabase
"""
import os
import sys
from pathlib import Path

# Adicionar diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app, db
from app.models import User, CompanyProfile, CustomerProfile, PointsTransaction, Auction, Bid, PrizeRedemption, FrozenPoints, PointToken, Notification
from app.models_subscription import SubscriptionPlan, CompanySubscription, SubscriptionPayment, AuctionRequest, CustomerSubscription, CustomerSubscriptionPayment, BonusTransaction
from config.supabase_config import SupabaseConfig
import json

def export_sqlite_data():
    """Exporta todos os dados do SQLite para JSON"""
    app = create_app()
    with app.app_context():
        print("📤 Exportando dados do SQLite...")
        
        data = {}
        
        # Exportar todos os modelos
        models = [
            User, CompanyProfile, CustomerProfile, PointsTransaction,
            Auction, Bid, PrizeRedemption, FrozenPoints, PointToken,
            Notification, SubscriptionPlan, CompanySubscription,
            SubscriptionPayment, AuctionRequest, CustomerSubscription,
            CustomerSubscriptionPayment, BonusTransaction
        ]
        
        for model in models:
            table_name = model.__tablename__
            records = model.query.all()
            
            data[table_name] = []
            for record in records:
                # Converter para dicionário
                record_dict = {}
                for column in record.__table__.columns:
                    value = getattr(record, column.name)
                    # Converter datetime para string
                    if hasattr(value, 'isoformat'):
                        value = value.isoformat()
                    record_dict[column.name] = value
                
                data[table_name].append(record_dict)
            
            print(f"  ✓ {table_name}: {len(records)} registros")
        
        # Salvar em arquivo JSON
        with open('sqlite_data_export.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print("✅ Dados exportados para sqlite_data_export.json")
        return data

def import_to_supabase(data):
    """Importa dados para o Supabase"""
    # Mudar para configuração Supabase
    os.environ['DATABASE_URL'] = os.environ.get('SUPABASE_DATABASE_URL')
    
    app = create_app()
    with app.app_context():
        print("📥 Importando dados para o Supabase...")
        
        # Criar tabelas
        db.create_all()
        print("  ✓ Tabelas criadas no Supabase")
        
        # Importar dados na ordem correta (respeitando foreign keys)
        import_order = [
            'user',
            'subscription_plan',
            'company_profile',
            'customer_profile',
            'company_subscription',
            'customer_subscription',
            'points_transaction',
            'auction',
            'bid',
            'frozen_points',
            'point_token',
            'prize_redemption',
            'notification',
            'subscription_payment',
            'customer_subscription_payment',
            'auction_request',
            'bonus_transaction'
        ]
        
        for table_name in import_order:
            if table_name in data and data[table_name]:
                print(f"  📝 Importando {table_name}...")
                
                # Encontrar o modelo correspondente
                model_map = {
                    'user': User,
                    'company_profile': CompanyProfile,
                    'customer_profile': CustomerProfile,
                    'points_transaction': PointsTransaction,
                    'auction': Auction,
                    'bid': Bid,
                    'prize_redemption': PrizeRedemption,
                    'frozen_points': FrozenPoints,
                    'point_token': PointToken,
                    'notification': Notification,
                    'subscription_plan': SubscriptionPlan,
                    'company_subscription': CompanySubscription,
                    'subscription_payment': SubscriptionPayment,
                    'auction_request': AuctionRequest,
                    'customer_subscription': CustomerSubscription,
                    'customer_subscription_payment': CustomerSubscriptionPayment,
                    'bonus_transaction': BonusTransaction
                }
                
                model = model_map.get(table_name)
                if model:
                    for record_data in data[table_name]:
                        # Criar instância do modelo
                        record = model(**record_data)
                        db.session.add(record)
                    
                    db.session.commit()
                    print(f"    ✓ {len(data[table_name])} registros importados")
        
        print("✅ Dados importados com sucesso para o Supabase!")

def main():
    """Função principal de migração"""
    print("🚀 Iniciando migração de SQLite para Supabase...")
    
    # Verificar se Supabase está configurado
    if not SupabaseConfig.is_supabase_configured():
        print("❌ Supabase não está configurado!")
        print("Configure as variáveis de ambiente:")
        print("  - DATABASE_URL (postgresql://...)")
        print("  - SUPABASE_URL")
        print("  - SUPABASE_KEY")
        return
    
    try:
        # Exportar dados do SQLite
        data = export_sqlite_data()
        
        # Importar para o Supabase
        import_to_supabase(data)
        
        print("🎉 Migração concluída com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro durante a migração: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()