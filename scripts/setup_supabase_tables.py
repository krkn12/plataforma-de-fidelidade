#!/usr/bin/env python3
"""
Script para criar as tabelas no Supabase usando SQL nativo
"""
import os
import sys
from pathlib import Path

# Adicionar diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()  # Carregar variáveis de ambiente

from config.supabase_config import SupabaseConfig
import psycopg2
from psycopg2.extras import RealDictCursor

def get_supabase_connection():
    """Cria conexão com o Supabase"""
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL não configurado")
    
    return psycopg2.connect(db_url)

def create_tables():
    """Cria todas as tabelas no Supabase"""
    
    # SQL para criar as tabelas
    sql_statements = [
        # Tabela user
        """
        CREATE TABLE IF NOT EXISTS "user" (
            id SERIAL PRIMARY KEY,
            email VARCHAR(120) UNIQUE NOT NULL,
            password_hash VARCHAR(256) NOT NULL,
            role VARCHAR(20) DEFAULT 'customer',
            name VARCHAR(120)
        );
        """,
        
        # Tabela subscription_plan
        """
        CREATE TABLE IF NOT EXISTS subscription_plan (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            description TEXT,
            price_monthly FLOAT NOT NULL,
            max_auctions INTEGER DEFAULT 0,
            max_customers INTEGER DEFAULT 0,
            max_bids INTEGER DEFAULT 0,
            discounts FLOAT DEFAULT 0.0,
            monthly_bonus_points INTEGER DEFAULT 0,
            bonus_percentage FLOAT DEFAULT 0.0,
            loyalty_bonus_points INTEGER DEFAULT 0,
            bonus_active BOOLEAN DEFAULT TRUE,
            analytics_access BOOLEAN DEFAULT FALSE,
            priority_support BOOLEAN DEFAULT FALSE,
            mp_preference_id VARCHAR(255),
            active BOOLEAN DEFAULT TRUE,
            for_customers BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        
        # Tabela company_profile
        """
        CREATE TABLE IF NOT EXISTS company_profile (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES "user"(id),
            points_balance INTEGER DEFAULT 0,
            cnpj VARCHAR(20) UNIQUE,
            approved BOOLEAN DEFAULT FALSE
        );
        """,
        
        # Tabela customer_profile
        """
        CREATE TABLE IF NOT EXISTS customer_profile (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES "user"(id),
            points_balance INTEGER DEFAULT 0,
            unique_id VARCHAR(64) UNIQUE NOT NULL,
            cpf VARCHAR(20) UNIQUE,
            phone VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        
        # Tabela company_subscription
        """
        CREATE TABLE IF NOT EXISTS company_subscription (
            id SERIAL PRIMARY KEY,
            company_id INTEGER NOT NULL REFERENCES company_profile(id),
            plan_id INTEGER NOT NULL REFERENCES subscription_plan(id),
            mp_subscription_id VARCHAR(255),
            mp_customer_id VARCHAR(255),
            status VARCHAR(20) DEFAULT 'active',
            current_period_start TIMESTAMP,
            current_period_end TIMESTAMP,
            cancel_at_period_end BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            canceled_at TIMESTAMP
        );
        """,
        
        # Tabela customer_subscription
        """
        CREATE TABLE IF NOT EXISTS customer_subscription (
            id SERIAL PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customer_profile(id),
            plan_id INTEGER NOT NULL REFERENCES subscription_plan(id),
            mp_subscription_id VARCHAR(255),
            mp_customer_id VARCHAR(255),
            status VARCHAR(20) DEFAULT 'active',
            current_period_start TIMESTAMP,
            current_period_end TIMESTAMP,
            cancel_at_period_end BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            canceled_at TIMESTAMP
        );
        """,
        
        # Tabela points_transaction
        """
        CREATE TABLE IF NOT EXISTS points_transaction (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            type VARCHAR(50) NOT NULL,
            points INTEGER NOT NULL,
            price_per_point FLOAT DEFAULT 0.0,
            total_value FLOAT DEFAULT 0.0,
            company_id INTEGER REFERENCES company_profile(id),
            customer_id INTEGER REFERENCES customer_profile(id),
            auction_id INTEGER
        );
        """,
        
        # Tabela auction
        """
        CREATE TABLE IF NOT EXISTS auction (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT,
            start_price_points INTEGER DEFAULT 0,
            points_required INTEGER DEFAULT 0,
            ends_at TIMESTAMP NOT NULL,
            active BOOLEAN DEFAULT TRUE,
            image_path VARCHAR(255),
            winner_customer_id INTEGER REFERENCES customer_profile(id),
            finalized BOOLEAN DEFAULT FALSE,
            finalized_at TIMESTAMP,
            prize_type VARCHAR(20) DEFAULT 'physical',
            company_id INTEGER REFERENCES company_profile(id)
        );
        """,
        
        # Tabela bid
        """
        CREATE TABLE IF NOT EXISTS bid (
            id SERIAL PRIMARY KEY,
            auction_id INTEGER NOT NULL REFERENCES auction(id),
            customer_id INTEGER NOT NULL REFERENCES customer_profile(id),
            points INTEGER NOT NULL,
            amount FLOAT NOT NULL,
            is_winning BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        
        # Tabela frozen_points
        """
        CREATE TABLE IF NOT EXISTS frozen_points (
            id SERIAL PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customer_profile(id),
            auction_id INTEGER NOT NULL REFERENCES auction(id),
            points INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            released_at TIMESTAMP
        );
        """,
        
        # Tabela point_token
        """
        CREATE TABLE IF NOT EXISTS point_token (
            id SERIAL PRIMARY KEY,
            token VARCHAR(12) UNIQUE NOT NULL,
            points INTEGER NOT NULL,
            company_id INTEGER NOT NULL REFERENCES company_profile(id),
            customer_id INTEGER REFERENCES customer_profile(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            redeemed_at TIMESTAMP,
            expires_at TIMESTAMP,
            status VARCHAR(20) DEFAULT 'active'
        );
        """,
        
        # Tabela prize_redemption
        """
        CREATE TABLE IF NOT EXISTS prize_redemption (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            auction_id INTEGER NOT NULL REFERENCES auction(id),
            customer_id INTEGER NOT NULL REFERENCES customer_profile(id),
            email VARCHAR(120) NOT NULL,
            full_name VARCHAR(120) NOT NULL,
            address TEXT,
            city VARCHAR(100),
            state VARCHAR(50),
            zip_code VARCHAR(20),
            phone VARCHAR(20),
            status VARCHAR(20) DEFAULT 'pending',
            notified_company_at TIMESTAMP
        );
        """,
        
        # Tabela notification
        """
        CREATE TABLE IF NOT EXISTS notification (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES "user"(id),
            type VARCHAR(20) NOT NULL,
            title VARCHAR(200) NOT NULL,
            message TEXT NOT NULL,
            read BOOLEAN DEFAULT FALSE,
            action_url VARCHAR(500),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        );
        """,
        
        # Tabela bonus_transaction
        """
        CREATE TABLE IF NOT EXISTS bonus_transaction (
            id SERIAL PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customer_profile(id),
            subscription_id INTEGER NOT NULL REFERENCES customer_subscription(id),
            points INTEGER NOT NULL,
            bonus_type VARCHAR(20) NOT NULL,
            description VARCHAR(200),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    ]
    
    conn = get_supabase_connection()
    try:
        with conn.cursor() as cursor:
            for i, sql in enumerate(sql_statements):
                print(f"📝 Criando tabela {i+1}/{len(sql_statements)}...")
                cursor.execute(sql)
            
            conn.commit()
            print("✅ Todas as tabelas criadas com sucesso!")
            
    except Exception as e:
        conn.rollback()
        print(f"❌ Erro ao criar tabelas: {e}")
        raise
    finally:
        conn.close()

def main():
    """Função principal"""
    print("🚀 Configurando tabelas no Supabase...")
    
    try:
        create_tables()
        print("🎉 Setup do Supabase concluído!")
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()