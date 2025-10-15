#!/usr/bin/env python3
"""
Script para adicionar pontos de teste ao cliente
"""
import os
import sys
from dotenv import load_dotenv
import psycopg2

def adicionar_pontos_teste():
    """Adiciona pontos de teste ao cliente"""
    load_dotenv()
    
    try:
        # Conectar ao Supabase
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Buscar cliente pelo email
        cursor.execute('''
            SELECT 
                cp.id as customer_id,
                cp.user_id,
                cp.points_balance,
                u.email,
                u.name
            FROM customer_profile cp
            JOIN "user" u ON cp.user_id = u.id
            WHERE u.email = %s
        ''', ('josias@email.com',))
        
        result = cursor.fetchone()
        if not result:
            print('❌ Cliente não encontrado!')
            return False
            
        customer_id, user_id, points_balance, email, name = result
        print(f'✅ Cliente encontrado: {name} ({email})')
        print(f'   Saldo atual: {points_balance} pontos')
        
        # Verificar bônus existentes
        cursor.execute('''
            SELECT COALESCE(SUM(points), 0) as total_bonus
            FROM bonus_transaction
            WHERE customer_id = %s
        ''', (customer_id,))
        
        total_bonus = cursor.fetchone()[0]
        print(f'   Bônus atual: {total_bonus} pontos')
        
        # Adicionar pontos de teste se não tiver
        if points_balance == 0:
            print('\n🔄 Adicionando pontos de teste...')
            
            # Adicionar transação de pontos (compra simulada)
            cursor.execute('''
                INSERT INTO points_transaction (
                    customer_id, company_id, points, price_per_point, 
                    total_value, type, created_at
                ) VALUES (
                    %s, 1, %s, 0.10, %s, 'purchase', NOW()
                )
            ''', (customer_id, 50, 5.0))
            
            # Atualizar saldo do cliente
            cursor.execute('''
                UPDATE customer_profile 
                SET points_balance = points_balance + %s 
                WHERE id = %s
            ''', (50, customer_id))
            
            print('✅ 50 pontos de compra adicionados!')
        
        # Adicionar bônus se não tiver
        if total_bonus == 0:
            print('\n🔄 Adicionando bônus de teste...')
            
            # Bônus mensal
            cursor.execute('''
                INSERT INTO bonus_transaction (
                    customer_id, points, bonus_type, description, created_at
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (customer_id, 100, 'monthly', 'Bônus mensal de teste'))
            
            # Bônus de fidelidade
            cursor.execute('''
                INSERT INTO bonus_transaction (
                    customer_id, points, bonus_type, description, created_at
                ) VALUES (%s, %s, %s, %s, NOW())
            ''', (customer_id, 25, 'loyalty', 'Bônus de fidelidade de teste'))
            
            # Atualizar saldo com os bônus
            cursor.execute('''
                UPDATE customer_profile 
                SET points_balance = points_balance + %s 
                WHERE id = %s
            ''', (125, customer_id))
            
            print('✅ 125 pontos de bônus adicionados!')
            print('   - 100 pontos (bônus mensal)')
            print('   - 25 pontos (bônus de fidelidade)')
        
        # Commit das mudanças
        conn.commit()
        
        # Verificar resultado final
        cursor.execute('''
            SELECT 
                cp.points_balance,
                COALESCE(SUM(bt.points), 0) as total_bonus
            FROM customer_profile cp
            LEFT JOIN bonus_transaction bt ON cp.id = bt.customer_id
            WHERE cp.id = %s
            GROUP BY cp.points_balance
        ''', (customer_id,))
        
        final_balance, final_bonus = cursor.fetchone()
        print(f'\n📊 Resultado final:')
        print(f'   Saldo: {final_balance} pontos')
        print(f'   Bônus: {final_bonus} pontos')
        print(f'   Total: {final_balance + final_bonus} pontos')
        
        conn.close()
        return True
        
    except Exception as e:
        print(f'❌ Erro: {e}')
        return False

if __name__ == "__main__":
    print("🚀 Adicionando pontos de teste ao cliente...\n")
    
    if adicionar_pontos_teste():
        print("\n✅ Pontos adicionados com sucesso!")
        print("🔄 Atualize a página do dashboard para ver as mudanças.")
    else:
        print("\n❌ Falha ao adicionar pontos.")
        sys.exit(1)