import pandas as pd
import duckdb
from datetime import datetime
import os

print("🚀 Preparando dados para QuickSight...")
print("=" * 60)

# Carregando todos os arquivos
print("📥 Carregando arquivos...")

try:
    # Carrega histórico (CSV)
    print("⏳ Carregando histórico de saldo...")
    df_historico = pd.read_csv('historico_saldo_chunks_20250826_191424.csv')
    print(f"✅ Histórico: {len(df_historico):,} registros")
    
    # Carrega tabelas auxiliares (Parquet)
    print("⏳ Carregando produtos...")
    df_produtos = pd.read_parquet('produtos_20250826_180908.parquet')
    print(f"✅ Produtos: {len(df_produtos):,} registros")
    
    print("⏳ Carregando códigos de produtos...")
    df_codigos = pd.read_parquet('produto_codigo_20250826_180908.parquet')
    print(f"✅ Códigos: {len(df_codigos):,} registros")
    
    print("⏳ Carregando estoques...")
    df_estoques = pd.read_parquet('estoques_20250826_180908.parquet')
    print(f"✅ Estoques: {len(df_estoques):,} registros")
    
except Exception as e:
    print(f"❌ Erro ao carregar arquivos: {e}")
    print("🔍 Verifique se todos os arquivos estão na pasta atual")
    exit()

print("\n" + "-" * 60)
print("🔗 Fazendo JOINs com DuckDB...")

# Conecta no DuckDB (em memória)
conn = duckdb.connect()

try:
    # Registra DataFrames no DuckDB
    conn.register('historico', df_historico)
    conn.register('produtos', df_produtos)
    conn.register('codigos', df_codigos)
    conn.register('estoques', df_estoques)
    
    print("⏳ Executando JOIN completo...")
    
    # Query com JOINs - igual à original, mas no DuckDB (muito mais rápido!)
    query_join = """
    SELECT
        c.codigo AS codigo_produto,
        p.descricao AS descricao_produto,
        e.nome AS nome_estoque,
        h.empresa_id,
        h.produto_id,
        h.saldo_empresa,
        h.saldo_cd,
        h.vencimento,
        h.valor_medio_unitario,
        h.estoque_id,
        h.data,
        -- Cálculos de valores
        h.saldo_empresa * h.valor_medio_unitario AS valor_total_empresa,
        h.saldo_cd * h.valor_medio_unitario AS valor_total_cd,
        (h.saldo_empresa + h.saldo_cd) AS saldo_total,
        (h.saldo_empresa + h.saldo_cd) * h.valor_medio_unitario AS valor_total_geral,
        -- Cálculos de vencimento (padronizando datas inválidas para 1900-01-01)
        CASE 
            WHEN h.vencimento IS NULL 
                OR h.vencimento = '' 
                OR h.vencimento = '0000-00-00'
            THEN '1900-01-01'
            ELSE h.vencimento
        END AS vencimento_padronizado,
        CASE 
            WHEN h.vencimento IS NULL 
                OR h.vencimento = '' 
                OR h.vencimento = '0000-00-00'
            THEN (CAST('1900-01-01' AS DATE) - CURRENT_DATE)
            ELSE (CAST(h.vencimento AS DATE) - CURRENT_DATE)
        END AS dias_para_vencer,
        CASE 
            WHEN h.vencimento IS NULL 
                OR h.vencimento = '' 
                OR h.vencimento = '0000-00-00'
            THEN 'Sem vencimento'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) < -36500
            THEN 'Sem vencimento'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) < 0 
            THEN 'Vencido'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) = 0 
            THEN 'Vence hoje'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) <= 30 
            THEN 'Vence em 30 dias'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) <= 90 
            THEN 'Vence em 90 dias'
            WHEN (CAST(h.vencimento AS DATE) - CURRENT_DATE) <= 180 
            THEN 'Vence em 6 meses'
            ELSE 'Vence em mais de 6 meses'
        END AS categoria_vencimento
    FROM
        historico h
        LEFT JOIN produtos p ON h.produto_id = p.produto_id
        LEFT JOIN codigos c ON h.produto_id = c.produto_id
        LEFT JOIN estoques e ON h.estoque_id = e.estoque_id
    ORDER BY h.data DESC, c.codigo
    """
    
    # Executa JOIN
    df_final = conn.execute(query_join).df()
    
    print(f"✅ JOIN concluído: {len(df_final):,} registros")
    
    # Limpeza adicional para QuickSight
    print("🧹 Fazendo limpeza final dos dados para QuickSight...")
    
    # Substitui valores infinitos por 0
    campos_numericos = ['valor_total_empresa', 'valor_total_cd', 'saldo_total', 'valor_total_geral', 'dias_para_vencer']
    for campo in campos_numericos:
        if campo in df_final.columns:
            df_final[campo] = df_final[campo].replace([float('inf'), float('-inf')], 0)
            df_final[campo] = df_final[campo].fillna(0)
    
    # Padroniza campo vencimento para formato compatível com QuickSight
    df_final['vencimento'] = df_final['vencimento_padronizado']
    df_final = df_final.drop('vencimento_padronizado', axis=1)
    
    print(f"✅ JOIN concluído: {len(df_final):,} registros")
    
    # Estatísticas dos dados
    print("\n" + "-" * 60)
    print("📊 ESTATÍSTICAS DOS DADOS:")
    print(f"📅 Período: {df_final['data'].min()} até {df_final['data'].max()}")
    print(f"🏭 Empresas: {df_final['empresa_id'].nunique()}")
    print(f"📦 Produtos únicos: {df_final['produto_id'].nunique()}")
    print(f"🏪 Estoques únicos: {df_final['estoque_id'].nunique()}")
    print(f"💰 Valor total geral: R$ {df_final['valor_total_geral'].sum():,.2f}")
    
    # Estatísticas de vencimento
    print(f"\n📅 ANÁLISE DE VENCIMENTOS:")
    print(df_final['categoria_vencimento'].value_counts().to_string())
    
    # Produtos vencidos com maior valor
    produtos_vencidos = df_final[df_final['categoria_vencimento'] == 'Vencido']
    if len(produtos_vencidos) > 0:
        valor_vencido = produtos_vencidos['valor_total_geral'].sum()
        print(f"⚠️  Valor total em produtos VENCIDOS: R$ {valor_vencido:,.2f}")
    else:
        print("✅ Nenhum produto vencido encontrado!")
    
    # Salva arquivo final para QuickSight
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    arquivo_quicksight = f"dados_quicksight_{timestamp}.csv"
    
    print(f"\n💾 Salvando arquivo final para QuickSight...")
    df_final.to_csv(arquivo_quicksight, index=False)
    
    # Tamanho do arquivo
    tamanho_mb = os.path.getsize(arquivo_quicksight) / 1024 / 1024
    
    print(f"✅ SUCESSO! Arquivo pronto para QuickSight:")
    print(f"📁 Nome: {arquivo_quicksight}")
    print(f"📏 Tamanho: {tamanho_mb:.2f} MB")
    print(f"📊 Registros: {len(df_final):,}")
    
    # Preview dos dados
    print(f"\n📋 Preview dos primeiros 5 registros:")
    colunas_preview = ['codigo_produto', 'descricao_produto', 'saldo_total', 'dias_para_vencer', 'categoria_vencimento', 'valor_total_geral']
    print(df_final[colunas_preview].head().to_string())
    
    print(f"\n🎉 DADOS PRONTOS PARA O QUICKSIGHT!")
    print(f"📤 Próximo passo: Upload do arquivo {arquivo_quicksight} no QuickSight")
    
except Exception as e:
    print(f"❌ Erro no JOIN: {e}")
    
finally:
    conn.close()