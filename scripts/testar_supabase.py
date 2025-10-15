#!/usr/bin/env python3
"""
Script para testar conexão com o Supabase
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

def test_supabase_connection():
    """Testa conexão com o Supabase"""
    print("🔍 Testando conexão com o Supabase...")
    
    # Verificar variáveis de ambiente
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("❌ DATABASE_URL não configurado!")
        print("Configure o arquivo .env com suas credenciais do Supabase")
        return False
    
    if not db_url.startswith("postgresql://"):
        print("❌ DATABASE_URL não parece ser uma URL PostgreSQL!")
        print("Verifique se configurou corretamente: postgresql://...")
        return False
    
    print(f"📡 URL do Banco: {db_url.split('@')[1]}")  # Mostra apenas host/porta
    
    try:
        # Testar conexão
        conn = psycopg2.connect(db_url)
        
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            # Testar query simples
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            print(f"✅ Conexão bem-sucedida!")
            print(f"📊 Versão PostgreSQL: {version['version']}")
            
            # Testar criação de tabela simples
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS test_connection (
                    id SERIAL PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # Testar inserção
            cursor.execute("INSERT INTO test_connection DEFAULT VALUES;")
            
            # Testar leitura
            cursor.execute("SELECT COUNT(*) as count FROM test_connection;")
            count = cursor.fetchone()
            print(f"📈 Teste de escrita/leitura: {count['count']} registros")
            
            # Limpar tabela de teste
            cursor.execute("DROP TABLE IF EXISTS test_connection;")
            
        conn.commit()
        conn.close()
        
        print("✅ Todos os testes passaram! Supabase está funcionando corretamente.")
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ Erro de conexão: {e}")
        print("\n🔧 Soluções possíveis:")
        print("1. Verifique se o DATABASE_URL está correto")
        print("2. Confirme se o projeto Supabase está ativo")
        print("3. Verifique a senha do banco de dados")
        print("4. Confirme se o IP está permitido no Supabase")
        return False
        
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False

def check_environment():
    """Verifica configurações do ambiente"""
    print("\n🔧 Verificando configurações do ambiente...")
    
    # Verificar variáveis essenciais
    required_vars = [
        "DATABASE_URL",
        "SECRET_KEY",
        "ENCRYPTION_SECRET",
        "ENCRYPTION_SALT"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.environ.get(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Variáveis faltando: {', '.join(missing_vars)}")
        return False
    
    print("✅ Variáveis essenciais configuradas")
    
    # Verificar se é Supabase
    if SupabaseConfig.is_supabase_configured():
        print("✅ Configuração Supabase detectada")
        return True
    else:
        print("⚠️ Configuração SQLite detectada (não é Supabase)")
        return False

def main():
    """Função principal"""
    print("🚀 Teste de Conexão Supabase - Plataforma de Fidelidade")
    print("=" * 60)
    
    # Verificar ambiente
    if not check_environment():
        print("\n❌ Configure o arquivo .env antes de continuar")
        print("Use o guia CONFIGURAR_SUPABASE.md")
        return
    
    # Testar conexão
    if test_supabase_connection():
        print("\n🎉 Supabase está pronto para uso!")
        print("\n📝 Próximos passos:")
        print("1. python scripts/setup_supabase_tables.py")
        print("2. python run.py")
    else:
        print("\n❌ Corrija os erros antes de continuar")

if __name__ == "__main__":
    main()