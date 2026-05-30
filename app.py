import dash
from dash import dcc, html, callback, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from scipy import stats

# ============================================================
# MODELO ESTRELA (STAR SCHEMA)
# ============================================================
# Implementação do modelo dimensional proposto no relatório.
# A base Gold (analise_vendas_gold.csv) é decomposta em:
#   - Tabela Fato: fato_vendas (métricas transacionais)
#   - Dimensões: dim_tempo, dim_cliente, dim_produto,
#                dim_regiao, dim_vendedor, dim_canal
# ============================================================

# --- Carregamento da base Gold ---
df_raw = pd.read_csv('data.csv')

# Correção de colunas com nomes corrompidos
cols = df_raw.columns.tolist()
cols[11] = 'categoria'
cols[15] = 'preco_unitario'
df_raw.columns = cols

# Converter data
df_raw['data'] = pd.to_datetime(df_raw['data'])

# ============================================================
# CONSTRUÇÃO DAS TABELAS DIMENSIONAIS
# ============================================================

# --- dim_tempo ---
# Granularidade: data (dia), com atributos de mês, trimestre e ano
dim_tempo = df_raw[['data', 'ano', 'mes', 'trimestre']].drop_duplicates().reset_index(drop=True)
dim_tempo['id_tempo'] = dim_tempo.index + 1
dim_tempo['mes_nome'] = dim_tempo['mes'].map({
    1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
    7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
})

# --- dim_cliente ---
# Granularidade: cliente (identificador único)
# Como um cliente pode ter atributos variáveis entre transações (SCD Tipo 1),
# usamos o registro mais recente de cada cliente.
dim_cliente = df_raw.sort_values('data').groupby('cliente').agg(
    tipo_cliente=('tipo_cliente', 'last'),
    tempo_relacionamento_meses=('tempo_relacionamento_meses', 'last'),
    faixa_renda=('faixa_renda', 'last'),
    segmento=('segmento', 'last')
).reset_index()
dim_cliente['id_cliente'] = dim_cliente.index + 1

# --- dim_produto ---
# Granularidade: produto + marca (combinação única)
dim_produto = df_raw.groupby(['produto', 'marca']).agg(
    categoria=('categoria', 'first'),
    linha_produto=('linha_produto', 'first'),
    preco_unitario=('preco_unitario', 'mean')
).reset_index()
dim_produto['id_produto'] = dim_produto.index + 1

# --- dim_regiao ---
# Granularidade: cidade + região
dim_regiao = df_raw[['regiao', 'cidade']].drop_duplicates().reset_index(drop=True)
dim_regiao['id_regiao'] = dim_regiao.index + 1

# --- dim_vendedor ---
# Granularidade: vendedor (identificador)
dim_vendedor = df_raw[['vendedor']].drop_duplicates().reset_index(drop=True)
dim_vendedor['id_vendedor'] = dim_vendedor.index + 1

# --- dim_canal ---
# Granularidade: canal de venda
dim_canal = df_raw[['canal_venda']].drop_duplicates().reset_index(drop=True)
dim_canal['id_canal'] = dim_canal.index + 1

# ============================================================
# CONSTRUÇÃO DA TABELA FATO
# ============================================================

# A tabela fato contém as chaves estrangeiras para cada dimensão
# e as métricas (medidas) de cada transação de venda.

fato_vendas = df_raw.copy()

# Associar chaves das dimensões (merge seguro sem duplicatas)
fato_vendas = fato_vendas.merge(
    dim_tempo[['data', 'id_tempo']].drop_duplicates(subset=['data']), on='data', how='left'
)
fato_vendas = fato_vendas.merge(
    dim_cliente[['cliente', 'id_cliente']], on='cliente', how='left'
)
fato_vendas = fato_vendas.merge(
    dim_regiao[['regiao', 'cidade', 'id_regiao']], on=['regiao', 'cidade'], how='left'
)
fato_vendas = fato_vendas.merge(
    dim_vendedor[['vendedor', 'id_vendedor']], on='vendedor', how='left'
)
fato_vendas = fato_vendas.merge(
    dim_canal[['canal_venda', 'id_canal']], on='canal_venda', how='left'
)

# Validação: garantir que o merge não gerou duplicatas
assert len(fato_vendas) == len(df_raw), f"Erro no merge: {len(fato_vendas)} != {len(df_raw)}"

# Selecionar apenas colunas da tabela fato (chaves + métricas)
fato_vendas_cols = [
    'id_venda', 'id_tempo', 'id_cliente', 'id_regiao', 'id_vendedor', 'id_canal',
    'produto', 'quantidade', 'preco_unitario', 'desconto',
    'receita_bruta', 'receita', 'valor_desconto',
    'custo_unitario', 'custo_total', 'lucro', 'margem_lucro',
    'meta_venda', 'atingiu_meta', 'percentual_atingimento_meta',
    'prazo_entrega_dias', 'status_entrega'
]
fato_vendas_final = fato_vendas[fato_vendas_cols].copy()

# ============================================================
# VISÃO DESNORMALIZADA PARA ANÁLISES
# ============================================================
# Para as visualizações, reconstruímos a visão completa
# a partir das junções entre fato e dimensões (como em um DW real)

df = fato_vendas.copy()
df['mes_nome'] = df['data'].dt.month.map({
    1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
    7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
})

# ============================================================
# RESUMO DO MODELO ESTRELA
# ============================================================
print("\n" + "="*60)
print("  MODELO ESTRELA - COMERCIAL INSIGHT LTDA.")
print("="*60)
print(f"\n  TABELA FATO:")
print(f"    fato_vendas: {len(fato_vendas_final)} registros | {len(fato_vendas_cols)} colunas")
print(f"\n  TABELAS DIMENSIONAIS:")
print(f"    dim_tempo:    {len(dim_tempo):>4} registros | Chave: id_tempo")
print(f"    dim_cliente:  {len(dim_cliente):>4} registros | Chave: id_cliente")
print(f"    dim_produto:  {len(dim_produto):>4} registros | Chave: id_produto")
print(f"    dim_regiao:   {len(dim_regiao):>4} registros | Chave: id_regiao")
print(f"    dim_vendedor: {len(dim_vendedor):>4} registros | Chave: id_vendedor")
print(f"    dim_canal:    {len(dim_canal):>4} registros | Chave: id_canal")
print(f"\n  MÉTRICAS NA FATO:")
print(f"    receita_bruta, receita, valor_desconto, custo_total,")
print(f"    lucro, margem_lucro, meta_venda, percentual_atingimento_meta")
print("="*60 + "\n")

# ============================================================
# PALETA DE CORES
# ============================================================

PRIMARY = '#1D2362'
PRIMARY_LIGHT = '#2E3A8C'
PRIMARY_LIGHTER = '#4A5BC7'
SECONDARY = '#4ECDC4'
ACCENT = '#FF6B6B'
WARNING = '#FFE66D'
SUCCESS = '#2ECC71'
DANGER = '#E74C3C'
BG_DARK = '#0F1535'
BG_CARD = '#1A1F4E'
BG_CARD_LIGHT = '#252B6A'
TEXT_PRIMARY = '#FFFFFF'
TEXT_SECONDARY = '#A0AEC0'
TEXT_MUTED = '#718096'

COLOR_PALETTE = [PRIMARY_LIGHTER, SECONDARY, ACCENT, WARNING, SUCCESS, '#9B59B6', '#3498DB', '#E67E22']
REGION_COLORS = {
    'CENTRO-OESTE': '#4ECDC4',
    'NORDESTE': '#FF6B6B',
    'NORTE': '#FFE66D',
    'SUDESTE': '#9B59B6',
    'SUL': '#3498DB'
}

# ============================================================
# CÁLCULOS DE KPIs (a partir da tabela fato + dimensões)
# ============================================================

receita_total = df['receita'].sum()
lucro_total = df['lucro'].sum()
margem_media = (df['lucro'].sum() / df['receita'].sum()) * 100
taxa_atraso = (df['status_entrega'] == 'ATRASADO').mean() * 100
ticket_medio = df['receita'].mean()
total_vendas = len(df)
desconto_medio = df['desconto'].mean() * 100
meta_atingida_pct = (df['atingiu_meta'] == 'SIM').mean() * 100

# ============================================================
# LAYOUT CSS
# ============================================================

CARD_STYLE = {
    'backgroundColor': BG_CARD,
    'borderRadius': '12px',
    'padding': '20px',
    'marginBottom': '20px',
    'border': f'1px solid {BG_CARD_LIGHT}',
    'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.3)'
}

KPI_CARD_STYLE = {
    'backgroundColor': BG_CARD,
    'borderRadius': '12px',
    'padding': '20px',
    'textAlign': 'center',
    'border': f'1px solid {BG_CARD_LIGHT}',
    'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.3)',
    'height': '140px',
    'display': 'flex',
    'flexDirection': 'column',
    'justifyContent': 'center'
}

# ============================================================
# FUNÇÕES AUXILIARES PARA GRÁFICOS
# ============================================================

def create_chart_layout(title='', height=400):
    return dict(
        title=dict(text=title, font=dict(color=TEXT_PRIMARY, size=14), x=0.5),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color=TEXT_SECONDARY, size=11),
        height=height,
        margin=dict(l=50, r=30, t=50, b=50),
        legend=dict(
            font=dict(color=TEXT_SECONDARY, size=10),
            bgcolor='rgba(0,0,0,0)',
            bordercolor='rgba(255,255,255,0.1)'
        ),
        xaxis=dict(gridcolor='rgba(255,255,255,0.05)', zerolinecolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.05)', zerolinecolor='rgba(255,255,255,0.1)')
    )

# ============================================================
# CRIAÇÃO DOS GRÁFICOS
# ============================================================

# --- Receita Mensal (fato_vendas JOIN dim_tempo) ---
def create_receita_mensal():
    monthly = df.groupby('mes')['receita'].sum().reset_index()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=monthly['mes'], y=monthly['receita'],
        mode='lines+markers',
        line=dict(color=SECONDARY, width=3),
        marker=dict(size=8, color=SECONDARY),
        fill='tozeroy',
        fillcolor='rgba(78, 205, 196, 0.1)',
        name='Receita'
    ))
    fig.update_layout(**create_chart_layout('Evolução da Receita Mensal (2024)'))
    fig.update_xaxes(title_text='Mês', tickvals=list(range(1,13)),
                     ticktext=['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'])
    fig.update_yaxes(title_text='Receita (R$)')
    return fig

# --- Receita por Região (fato_vendas JOIN dim_regiao) ---
def create_receita_regiao():
    region_data = df.groupby('regiao')['receita'].sum().sort_values(ascending=True).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=region_data['regiao'],
        x=region_data['receita'],
        orientation='h',
        marker=dict(color=[REGION_COLORS.get(r, PRIMARY_LIGHTER) for r in region_data['regiao']]),
        text=[f'R$ {v/1e6:.2f}M' for v in region_data['receita']],
        textposition='auto',
        textfont=dict(color='white', size=11)
    ))
    fig.update_layout(**create_chart_layout('Receita Total por Região'))
    fig.update_xaxes(title_text='Receita (R$)')
    fig.update_yaxes(title_text='')
    return fig

# --- Receita e Lucro por Produto (fato_vendas JOIN dim_produto) ---
def create_receita_lucro_produto():
    prod_data = df.groupby('produto').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum')
    ).sort_values('receita', ascending=False).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=prod_data['produto'], y=prod_data['receita'],
        name='Receita', marker_color=PRIMARY_LIGHTER,
        text=[f'R$ {v/1e6:.1f}M' for v in prod_data['receita']],
        textposition='auto', textfont=dict(size=9, color='white')
    ))
    fig.add_trace(go.Bar(
        x=prod_data['produto'], y=prod_data['lucro'],
        name='Lucro', marker_color=SECONDARY,
        text=[f'R$ {v/1e3:.0f}K' for v in prod_data['lucro']],
        textposition='auto', textfont=dict(size=9, color='white')
    ))
    fig.update_layout(**create_chart_layout('Receita e Lucro por Produto'))
    fig.update_layout(barmode='group')
    fig.update_xaxes(title_text='')
    fig.update_yaxes(title_text='Valor (R$)')
    return fig

# --- Taxa de Atraso por Região (fato_vendas JOIN dim_regiao) ---
def create_atraso_regiao():
    atraso_data = df.groupby('regiao')['status_entrega'].apply(
        lambda x: (x == 'ATRASADO').mean() * 100
    ).sort_values(ascending=True).reset_index()
    atraso_data.columns = ['regiao', 'taxa_atraso']
    
    colors = [DANGER if v > 52 else ACCENT if v > 50 else SUCCESS for v in atraso_data['taxa_atraso']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=atraso_data['regiao'],
        x=atraso_data['taxa_atraso'],
        orientation='h',
        marker=dict(color=colors),
        text=[f'{v:.1f}%' for v in atraso_data['taxa_atraso']],
        textposition='auto',
        textfont=dict(color='white', size=12)
    ))
    fig.add_vline(x=taxa_atraso, line_dash="dash", line_color=TEXT_MUTED,
                  annotation_text=f"Média: {taxa_atraso:.1f}%", annotation_font_color=TEXT_SECONDARY)
    fig.update_layout(**create_chart_layout('Taxa de Atraso por Região (%)'))
    fig.update_xaxes(title_text='% Entregas Atrasadas', range=[0, 60])
    fig.update_yaxes(title_text='')
    return fig

# --- Sazonalidade por Região (fato_vendas JOIN dim_tempo JOIN dim_regiao) ---
def create_sazonalidade():
    saz_data = df.groupby(['trimestre', 'regiao'])['receita'].sum().reset_index()
    fig = go.Figure()
    for regiao in df['regiao'].unique():
        reg_data = saz_data[saz_data['regiao'] == regiao]
        fig.add_trace(go.Scatter(
            x=reg_data['trimestre'], y=reg_data['receita'],
            mode='lines+markers',
            name=regiao,
            line=dict(color=REGION_COLORS.get(regiao, PRIMARY_LIGHTER), width=2.5),
            marker=dict(size=8)
        ))
    fig.update_layout(**create_chart_layout('Evolução da Receita por Trimestre e Região'))
    fig.update_xaxes(title_text='Trimestre', tickvals=[1,2,3,4], ticktext=['T1','T2','T3','T4'])
    fig.update_yaxes(title_text='Receita (R$)')
    return fig

# --- Desconto vs Margem (fato_vendas JOIN dim_regiao) ---
def create_desconto_margem():
    fig = go.Figure()
    for regiao in df['regiao'].unique():
        reg_df = df[df['regiao'] == regiao]
        fig.add_trace(go.Scatter(
            x=reg_df['desconto'] * 100,
            y=reg_df['margem_lucro'],
            mode='markers',
            name=regiao,
            marker=dict(
                color=REGION_COLORS.get(regiao, PRIMARY_LIGHTER),
                size=6,
                opacity=0.6
            )
        ))
    # Linha de tendência geral
    slope, intercept, r, p, se = stats.linregress(df['desconto'] * 100, df['margem_lucro'])
    x_line = np.linspace(0, 25, 100)
    y_line = slope * x_line + intercept
    fig.add_trace(go.Scatter(
        x=x_line, y=y_line, mode='lines',
        name=f'Tendência (r={r:.3f})',
        line=dict(color=TEXT_MUTED, width=2, dash='dash')
    ))
    fig.update_layout(**create_chart_layout('Impacto do Desconto na Margem de Lucro'))
    fig.update_xaxes(title_text='Desconto (%)')
    fig.update_yaxes(title_text='Margem de Lucro (%)')
    return fig

# --- Lucro por Marca e Região (fato_vendas JOIN dim_produto JOIN dim_regiao) ---
def create_lucro_marca_regiao():
    marca_reg = df.groupby(['regiao', 'marca'])['lucro'].sum().reset_index()
    fig = px.bar(
        marca_reg, x='regiao', y='lucro', color='marca',
        color_discrete_map={'ALPHA': ACCENT, 'BETA': PRIMARY_LIGHTER, 'DELTA': WARNING, 'GAMMA': SECONDARY},
        barmode='stack'
    )
    fig.update_layout(**create_chart_layout('Lucro Total por Marca e Região'))
    fig.update_xaxes(title_text='')
    fig.update_yaxes(title_text='Lucro (R$)')
    return fig

# --- Matriz de Decisão Regional (fato_vendas JOIN dim_regiao) ---
def create_matriz_decisao():
    matrix_data = df.groupby('regiao').agg(
        margem=('lucro', lambda x: x.sum() / df.loc[x.index, 'receita'].sum() * 100),
        atraso=('status_entrega', lambda x: (x == 'ATRASADO').mean() * 100)
    ).reset_index()
    
    fig = go.Figure()
    for _, row in matrix_data.iterrows():
        fig.add_trace(go.Scatter(
            x=[row['atraso']], y=[row['margem']],
            mode='markers+text',
            name=row['regiao'],
            marker=dict(
                color=REGION_COLORS.get(row['regiao'], PRIMARY_LIGHTER),
                size=20,
                line=dict(width=2, color='white')
            ),
            text=[row['regiao']],
            textposition='top center',
            textfont=dict(color=TEXT_PRIMARY, size=10)
        ))
    
    fig.add_hline(y=margem_media, line_dash="dash", line_color=TEXT_MUTED, opacity=0.5,
                  annotation_text=f"Margem Média: {margem_media:.1f}%", annotation_font_color=TEXT_SECONDARY)
    fig.add_vline(x=taxa_atraso, line_dash="dash", line_color=TEXT_MUTED, opacity=0.5,
                  annotation_text=f"Atraso Médio: {taxa_atraso:.1f}%", annotation_font_color=TEXT_SECONDARY)
    
    fig.update_layout(**create_chart_layout('Matriz Regional de Decisão (Margem vs Atraso)', height=420))
    fig.update_xaxes(title_text='Taxa de Atraso (%)')
    fig.update_yaxes(title_text='Margem de Lucro (%)')
    fig.update_layout(showlegend=False)
    return fig

# --- Desconto vs Margem por Produto (fato_vendas JOIN dim_produto) ---
def create_desconto_margem_produto():
    prod_stats = df.groupby('produto').agg(
        desconto_medio=('desconto', 'mean'),
        margem_media=('lucro', lambda x: x.sum() / df.loc[x.index, 'receita'].sum() * 100)
    ).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=prod_stats['desconto_medio'] * 100,
        y=prod_stats['margem_media'],
        mode='markers+text',
        marker=dict(size=15, color=COLOR_PALETTE[:len(prod_stats)], line=dict(width=2, color='white')),
        text=prod_stats['produto'],
        textposition='top center',
        textfont=dict(color=TEXT_PRIMARY, size=9)
    ))
    fig.update_layout(**create_chart_layout('Correlação entre Desconto Médio e Margem por Produto'))
    fig.update_xaxes(title_text='Desconto Médio (%)')
    fig.update_yaxes(title_text='Margem de Lucro (%)')
    return fig

# --- Taxa de Atraso por Produto ---
def create_atraso_produto():
    atraso_prod = df.groupby('produto')['status_entrega'].apply(
        lambda x: (x == 'ATRASADO').mean() * 100
    ).sort_values(ascending=True).reset_index()
    atraso_prod.columns = ['produto', 'taxa_atraso']
    
    colors = [DANGER if v > 53 else ACCENT if v > 50 else SUCCESS for v in atraso_prod['taxa_atraso']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=atraso_prod['produto'],
        x=atraso_prod['taxa_atraso'],
        orientation='h',
        marker=dict(color=colors),
        text=[f'{v:.1f}%' for v in atraso_prod['taxa_atraso']],
        textposition='auto',
        textfont=dict(color='white', size=11)
    ))
    fig.update_layout(**create_chart_layout('Taxa de Atraso por Produto (%)'))
    fig.update_xaxes(title_text='% Entregas Atrasadas', range=[0, 65])
    fig.update_yaxes(title_text='')
    return fig

# --- Vendas por Canal (fato_vendas JOIN dim_canal) ---
def create_vendas_canal():
    canal_data = df.groupby('canal_venda').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        vendas=('id_venda', 'count')
    ).reset_index()
    
    fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "pie"}]],
                        subplot_titles=('Receita por Canal', 'Vendas por Canal'))
    
    fig.add_trace(go.Pie(
        labels=canal_data['canal_venda'], values=canal_data['receita'],
        marker=dict(colors=[PRIMARY_LIGHTER, SECONDARY]),
        textinfo='label+percent', textfont=dict(color='white'),
        hole=0.4
    ), row=1, col=1)
    
    fig.add_trace(go.Pie(
        labels=canal_data['canal_venda'], values=canal_data['vendas'],
        marker=dict(colors=[PRIMARY_LIGHTER, SECONDARY]),
        textinfo='label+percent', textfont=dict(color='white'),
        hole=0.4
    ), row=1, col=2)
    
    fig.update_layout(**create_chart_layout(''))
    fig.update_layout(height=350)
    return fig

# --- Tipo de Cliente (fato_vendas JOIN dim_cliente) ---
def create_tipo_cliente():
    cliente_data = df.groupby('tipo_cliente').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        vendas=('id_venda', 'count')
    ).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=cliente_data['tipo_cliente'], y=cliente_data['receita'],
        name='Receita', marker_color=PRIMARY_LIGHTER,
        text=[f'R$ {v/1e6:.2f}M' for v in cliente_data['receita']],
        textposition='auto', textfont=dict(color='white')
    ))
    fig.add_trace(go.Bar(
        x=cliente_data['tipo_cliente'], y=cliente_data['lucro'],
        name='Lucro', marker_color=SECONDARY,
        text=[f'R$ {v/1e6:.2f}M' for v in cliente_data['lucro']],
        textposition='auto', textfont=dict(color='white')
    ))
    fig.update_layout(**create_chart_layout('Receita e Lucro por Tipo de Cliente'))
    fig.update_layout(barmode='group')
    fig.update_xaxes(title_text='')
    fig.update_yaxes(title_text='Valor (R$)')
    return fig

# --- Top Vendedores (fato_vendas JOIN dim_vendedor) ---
def create_top_vendedores():
    vend_data = df.groupby('vendedor').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        vendas=('id_venda', 'count')
    ).sort_values('lucro', ascending=False).head(10).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=vend_data['vendedor'], y=vend_data['lucro'],
        marker=dict(color=vend_data['lucro'], colorscale=[[0, PRIMARY_LIGHTER], [1, SECONDARY]]),
        text=[f'R$ {v/1e3:.0f}K' for v in vend_data['lucro']],
        textposition='auto', textfont=dict(color='white', size=10)
    ))
    fig.update_layout(**create_chart_layout('Top 10 Vendedores por Lucro'))
    fig.update_xaxes(title_text='', tickangle=45)
    fig.update_yaxes(title_text='Lucro (R$)')
    return fig

# --- Receita por Canal e Região (fato_vendas JOIN dim_canal JOIN dim_regiao) ---
def create_canal_regiao():
    canal_reg = df.groupby(['regiao', 'canal_venda'])['receita'].sum().reset_index()
    fig = px.bar(
        canal_reg, x='regiao', y='receita', color='canal_venda',
        color_discrete_map={'ONLINE': PRIMARY_LIGHTER, 'LOJA': SECONDARY},
        barmode='group'
    )
    fig.update_layout(**create_chart_layout('Receita por Canal de Venda e Região'))
    fig.update_xaxes(title_text='')
    fig.update_yaxes(title_text='Receita (R$)')
    return fig

# --- Distribuição Margem por Região (Boxplot) ---
def create_margem_boxplot():
    fig = go.Figure()
    for regiao in sorted(df['regiao'].unique()):
        reg_df = df[df['regiao'] == regiao]
        fig.add_trace(go.Box(
            y=reg_df['margem_lucro'],
            name=regiao,
            marker_color=REGION_COLORS.get(regiao, PRIMARY_LIGHTER),
            boxmean=True
        ))
    fig.update_layout(**create_chart_layout('Distribuição da Margem de Lucro por Região'))
    fig.update_yaxes(title_text='Margem de Lucro (%)')
    return fig

# --- Correlação por Região ---
def create_correlacao_barras():
    correlacoes = {}
    for regiao in df['regiao'].unique():
        reg_df = df[df['regiao'] == regiao]
        r, p = stats.pearsonr(reg_df['desconto'], reg_df['margem_lucro'])
        correlacoes[regiao] = r
    
    corr_df = pd.DataFrame(list(correlacoes.items()), columns=['regiao', 'correlacao'])
    corr_df = corr_df.sort_values('correlacao')
    
    colors = [DANGER if v < -0.4 else ACCENT if v < -0.2 else WARNING for v in corr_df['correlacao']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=corr_df['regiao'],
        x=corr_df['correlacao'],
        orientation='h',
        marker=dict(color=colors),
        text=[f'r = {v:.3f}' for v in corr_df['correlacao']],
        textposition='auto',
        textfont=dict(color='white', size=11)
    ))
    fig.update_layout(**create_chart_layout('Correlação Pearson: Desconto vs Margem'))
    fig.update_xaxes(title_text='Coeficiente de Correlação (r)')
    fig.update_yaxes(title_text='')
    return fig

# --- Regressão Linear por Região ---
def create_regressao_regional():
    fig = go.Figure()
    for regiao in df['regiao'].unique():
        reg_df = df[df['regiao'] == regiao]
        slope, intercept, r, p, se = stats.linregress(reg_df['desconto'] * 100, reg_df['margem_lucro'])
        x_line = np.linspace(0, 25, 50)
        y_line = slope * x_line + intercept
        fig.add_trace(go.Scatter(
            x=x_line, y=y_line, mode='lines',
            name=f'{regiao} (β={slope:.2f})',
            line=dict(color=REGION_COLORS.get(regiao, PRIMARY_LIGHTER), width=2.5)
        ))
    fig.update_layout(**create_chart_layout('Regressão Linear: Desconto vs Margem por Região'))
    fig.update_xaxes(title_text='Desconto (%)')
    fig.update_yaxes(title_text='Margem de Lucro (%)')
    return fig

# --- Resultados Estatísticos ---
def create_stats_results():
    results = []
    for regiao in sorted(df['regiao'].unique()):
        reg_df = df[df['regiao'] == regiao]
        r, p = stats.pearsonr(reg_df['desconto'], reg_df['margem_lucro'])
        slope, intercept, _, _, _ = stats.linregress(reg_df['desconto'] * 100, reg_df['margem_lucro'])
        results.append({'regiao': regiao, 'r': r, 'p': p, 'slope': slope})
    
    items = []
    for res in results:
        sig = "***" if res['p'] < 0.001 else "**" if res['p'] < 0.01 else "*" if res['p'] < 0.05 else "ns"
        items.append(html.Div([
            html.Div([
                html.Span(res['regiao'], style={'color': TEXT_PRIMARY, 'fontWeight': '600', 'fontSize': '12px'}),
                html.Span(f" {sig}", style={'color': DANGER if sig == '***' else WARNING, 'fontSize': '11px'}),
            ]),
            html.Div([
                html.Span(f"r = {res['r']:.3f}", style={'color': TEXT_SECONDARY, 'fontSize': '11px'}),
                html.Span(" | ", style={'color': TEXT_MUTED, 'fontSize': '11px'}),
                html.Span(f"β = {res['slope']:.3f}", style={'color': TEXT_SECONDARY, 'fontSize': '11px'}),
                html.Span(" | ", style={'color': TEXT_MUTED, 'fontSize': '11px'}),
                html.Span(f"p = {res['p']:.4f}", style={'color': TEXT_SECONDARY, 'fontSize': '11px'}),
            ]),
            html.Hr(style={'borderColor': BG_CARD_LIGHT, 'margin': '8px 0'})
        ]))
    
    # ANOVA
    groups = [df[df['regiao'] == r]['margem_lucro'].values for r in df['regiao'].unique()]
    f_stat, p_anova = stats.f_oneway(*groups)
    
    items.append(html.Div([
        html.Div([
            html.Span("ANOVA (Regiões)", style={'color': TEXT_PRIMARY, 'fontWeight': '600', 'fontSize': '12px'}),
        ]),
        html.Div([
            html.Span(f"F = {f_stat:.3f}", style={'color': TEXT_SECONDARY, 'fontSize': '11px'}),
            html.Span(" | ", style={'color': TEXT_MUTED, 'fontSize': '11px'}),
            html.Span(f"p = {p_anova:.4f}", style={'color': TEXT_SECONDARY, 'fontSize': '11px'}),
        ]),
    ], style={'marginTop': '10px'}))
    
    items.append(html.Div([
        html.Hr(style={'borderColor': BG_CARD_LIGHT}),
        html.P("*** p<0.001  ** p<0.01  * p<0.05", style={'color': TEXT_MUTED, 'fontSize': '10px'}),
        html.P("β = variação na margem para cada 1% de desconto adicional", style={'color': TEXT_MUTED, 'fontSize': '10px'}),
    ]))
    
    return html.Div(items)

# --- Simulação Centro-Oeste ---
def create_simulacao_cenario():
    co_df = df[df['regiao'] == 'CENTRO-OESTE'].copy()
    lucro_atual = co_df['lucro'].sum()
    
    co_sim = co_df.copy()
    mask = co_sim['desconto'] > 0.10
    co_sim.loc[mask, 'desconto'] = 0.10
    co_sim['receita_sim'] = co_sim['receita_bruta'] * (1 - co_sim['desconto'])
    co_sim['lucro_sim'] = co_sim['receita_sim'] - co_sim['custo_total']
    lucro_simulado = co_sim['lucro_sim'].sum()
    
    ganho = lucro_simulado - lucro_atual
    ganho_pct = (ganho / lucro_atual) * 100 if lucro_atual > 0 else 0
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=['Cenário Atual', 'Cenário Proposto'],
        y=[lucro_atual, lucro_simulado],
        marker=dict(color=[ACCENT, SUCCESS]),
        text=[f'R$ {lucro_atual/1e3:.0f}K', f'R$ {lucro_simulado/1e3:.0f}K'],
        textposition='auto',
        textfont=dict(color='white', size=13)
    ))
    fig.update_layout(**create_chart_layout(f'Simulação Centro-Oeste: Trava Desconto 10% (Ganho: +{ganho_pct:.0f}%)'))
    fig.update_xaxes(title_text='')
    fig.update_yaxes(title_text='Lucro (R$)')
    return fig

# --- Faixa de Desconto vs Prejuízo ---
def create_faixa_desconto_prejuizo():
    df['faixa_desconto'] = pd.cut(df['desconto'] * 100, bins=[0, 5, 10, 15, 20, 25], 
                                   labels=['0-5%', '5-10%', '10-15%', '15-20%', '20-25%'])
    df['prejuizo'] = df['lucro'] < 0
    
    faixa_data = df.groupby('faixa_desconto', observed=True)['prejuizo'].mean().reset_index()
    faixa_data['prejuizo'] = faixa_data['prejuizo'] * 100
    
    colors = [SUCCESS if v < 20 else WARNING if v < 30 else DANGER for v in faixa_data['prejuizo']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=faixa_data['faixa_desconto'].astype(str),
        y=faixa_data['prejuizo'],
        marker=dict(color=colors),
        text=[f'{v:.1f}%' for v in faixa_data['prejuizo']],
        textposition='auto',
        textfont=dict(color='white', size=12)
    ))
    fig.update_layout(**create_chart_layout('Taxa de Vendas com Prejuízo por Faixa de Desconto'))
    fig.update_xaxes(title_text='Faixa de Desconto')
    fig.update_yaxes(title_text='% Vendas com Prejuízo')
    return fig

# --- Radar de Performance dos Produtos ---
def create_produto_performance_radar():
    prod_metrics = df.groupby('produto').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        volume=('id_venda', 'count'),
        pontualidade=('status_entrega', lambda x: (x == 'NO PRAZO').mean() * 100)
    ).reset_index()
    prod_metrics['margem'] = prod_metrics['lucro'] / prod_metrics['receita'] * 100
    
    for col in ['receita', 'lucro', 'volume', 'pontualidade', 'margem']:
        prod_metrics[f'{col}_norm'] = (prod_metrics[col] - prod_metrics[col].min()) / (prod_metrics[col].max() - prod_metrics[col].min()) * 100
    
    categories = ['Receita', 'Lucro', 'Volume', 'Pontualidade', 'Margem']
    
    fig = go.Figure()
    top_products = prod_metrics.nlargest(4, 'receita')
    colors_radar = [PRIMARY_LIGHTER, SECONDARY, ACCENT, WARNING]
    
    for i, (_, row) in enumerate(top_products.iterrows()):
        values = [row['receita_norm'], row['lucro_norm'], row['volume_norm'], 
                  row['pontualidade_norm'], row['margem_norm']]
        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            name=row['produto'],
            line=dict(color=colors_radar[i], width=2),
            fill='toself',
            fillcolor=f'rgba({int(colors_radar[i][1:3],16)},{int(colors_radar[i][3:5],16)},{int(colors_radar[i][5:7],16)},0.1)'
        ))
    
    fig.update_layout(**create_chart_layout('Performance Comparativa dos Top 4 Produtos', height=400))
    fig.update_layout(
        polar=dict(
            bgcolor='rgba(0,0,0,0)',
            radialaxis=dict(visible=True, range=[0, 100], gridcolor='rgba(255,255,255,0.1)', 
                          tickfont=dict(color=TEXT_MUTED, size=9)),
            angularaxis=dict(gridcolor='rgba(255,255,255,0.1)', tickfont=dict(color=TEXT_SECONDARY, size=10))
        )
    )
    return fig

# --- Meta por Vendedor (fato_vendas JOIN dim_vendedor) ---
def create_meta_vendedor():
    vend_meta = df.groupby('vendedor').agg(
        meta_pct=('atingiu_meta', lambda x: (x == 'SIM').mean() * 100),
        vendas=('id_venda', 'count')
    ).sort_values('meta_pct', ascending=False).head(10).reset_index()
    
    colors = [SUCCESS if v > 50 else WARNING if v > 30 else DANGER for v in vend_meta['meta_pct']]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=vend_meta['vendedor'],
        y=vend_meta['meta_pct'],
        marker=dict(color=colors),
        text=[f'{v:.0f}%' for v in vend_meta['meta_pct']],
        textposition='auto',
        textfont=dict(color='white', size=10)
    ))
    fig.update_layout(**create_chart_layout('Top 10 Vendedores: % Meta Atingida'))
    fig.update_xaxes(title_text='', tickangle=45)
    fig.update_yaxes(title_text='% Metas Atingidas')
    return fig

# --- Segmento e Faixa de Renda (fato_vendas JOIN dim_cliente) ---
def create_segmento_faixa():
    seg_data = df.groupby(['segmento', 'faixa_renda']).agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum')
    ).reset_index()
    
    fig = make_subplots(rows=1, cols=2, subplot_titles=('Receita por Segmento e Faixa de Renda', 
                                                         'Lucro por Segmento e Faixa de Renda'))
    
    color_map = {'ALTA': SECONDARY, 'MÉDIA': PRIMARY_LIGHTER, 'BAIXA': ACCENT}
    
    for faixa in ['ALTA', 'MÉDIA', 'BAIXA']:
        faixa_df = seg_data[seg_data['faixa_renda'] == faixa]
        fig.add_trace(go.Bar(
            x=faixa_df['segmento'], y=faixa_df['receita'],
            name=faixa, marker_color=color_map[faixa],
            legendgroup=faixa, showlegend=True
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=faixa_df['segmento'], y=faixa_df['lucro'],
            name=faixa, marker_color=color_map[faixa],
            legendgroup=faixa, showlegend=False
        ), row=1, col=2)
    
    fig.update_layout(**create_chart_layout(''))
    fig.update_layout(barmode='group', height=380)
    return fig

# ============================================================
# TABELAS HTML
# ============================================================

def create_region_table():
    region_stats = df.groupby('regiao').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        vendas=('id_venda', 'count'),
        atraso=('status_entrega', lambda x: (x == 'ATRASADO').mean() * 100),
        desconto=('desconto', 'mean')
    ).reset_index()
    region_stats['margem'] = region_stats['lucro'] / region_stats['receita'] * 100
    
    table_header = [html.Thead(html.Tr([
        html.Th("Região", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Receita", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Lucro", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Margem", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Vendas", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Atraso", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Desc. Médio", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
    ]))]
    
    rows = []
    for _, row in region_stats.iterrows():
        atraso_color = DANGER if row['atraso'] > 52 else WARNING if row['atraso'] > 50 else SUCCESS
        rows.append(html.Tr([
            html.Td(row['regiao'], style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"R$ {row['receita']/1e6:.2f}M", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"R$ {row['lucro']/1e3:.0f}K", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['margem']:.1f}%", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['vendas']}", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['atraso']:.1f}%", style={'color': atraso_color, 'fontWeight': '600', 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['desconto']*100:.1f}%", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
        ]))
    
    table_body = [html.Tbody(rows)]
    return dbc.Table(table_header + table_body, bordered=False, hover=True, responsive=True,
                     style={'backgroundColor': 'transparent'})

def create_product_table():
    prod_stats = df.groupby('produto').agg(
        receita=('receita', 'sum'),
        lucro=('lucro', 'sum'),
        vendas=('id_venda', 'count'),
        atraso=('status_entrega', lambda x: (x == 'ATRASADO').mean() * 100),
        desconto=('desconto', 'mean')
    ).reset_index()
    prod_stats['margem'] = prod_stats['lucro'] / prod_stats['receita'] * 100
    prod_stats = prod_stats.sort_values('receita', ascending=False)
    
    table_header = [html.Thead(html.Tr([
        html.Th("Produto", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Receita", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Lucro", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Margem", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Vendas", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Atraso", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
        html.Th("Desc. Médio", style={'color': TEXT_PRIMARY, 'borderColor': BG_CARD_LIGHT}),
    ]))]
    
    rows = []
    for _, row in prod_stats.iterrows():
        rows.append(html.Tr([
            html.Td(row['produto'], style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"R$ {row['receita']/1e6:.2f}M", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"R$ {row['lucro']/1e3:.0f}K", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['margem']:.1f}%", style={'color': SUCCESS if row['margem'] > 20 else DANGER, 'fontWeight': '600', 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['vendas']}", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['atraso']:.1f}%", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
            html.Td(f"{row['desconto']*100:.1f}%", style={'color': TEXT_SECONDARY, 'borderColor': BG_CARD_LIGHT}),
        ]))
    
    table_body = [html.Tbody(rows)]
    return dbc.Table(table_header + table_body, bordered=False, hover=True, responsive=True,
                     style={'backgroundColor': 'transparent'})

# ============================================================
# LAYOUT DO DASHBOARD
# ============================================================

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}]
)

app.title = "Dashboard de Inteligência de Negócios - Comercial Insight Ltda."

# Header
header = html.Div([
    dbc.Row([
        dbc.Col([
            html.H1("Inteligência de Negócios", 
                    style={'color': TEXT_PRIMARY, 'fontWeight': '700', 'marginBottom': '5px', 'fontSize': '28px'}),
            html.P("Comercial Insight Ltda. | Análise de Vendas 2024 | Modelo Estrela (Star Schema)",
                   style={'color': TEXT_SECONDARY, 'fontSize': '14px', 'marginBottom': '0'})
        ], width=8),
        dbc.Col([
            html.Div([
                html.Span("Base: ", style={'color': TEXT_MUTED, 'fontSize': '12px'}),
                html.Span(f"{total_vendas} vendas", style={'color': SECONDARY, 'fontSize': '12px', 'fontWeight': '600'}),
                html.Br(),
                html.Span("Período: ", style={'color': TEXT_MUTED, 'fontSize': '12px'}),
                html.Span("Jan - Dez 2024", style={'color': SECONDARY, 'fontSize': '12px', 'fontWeight': '600'}),
            ], style={'textAlign': 'right', 'paddingTop': '10px'})
        ], width=4)
    ])
], style={'padding': '20px 30px', 'backgroundColor': PRIMARY, 'borderBottom': f'3px solid {SECONDARY}'})

# KPI Cards
def kpi_card(title, value, subtitle='', color=SECONDARY):
    return html.Div([
        html.P(title, style={'color': TEXT_MUTED, 'fontSize': '11px', 'marginBottom': '5px', 'textTransform': 'uppercase', 'letterSpacing': '1px'}),
        html.H3(value, style={'color': color, 'fontWeight': '700', 'marginBottom': '3px', 'fontSize': '22px'}),
        html.P(subtitle, style={'color': TEXT_SECONDARY, 'fontSize': '11px', 'marginBottom': '0'})
    ], style=KPI_CARD_STYLE)

kpi_row = dbc.Row([
    dbc.Col(kpi_card("Receita Total", f"R$ {receita_total/1e6:.2f}M", "Faturamento bruto líquido"), md=2),
    dbc.Col(kpi_card("Lucro Total", f"R$ {lucro_total/1e6:.2f}M", "Resultado operacional", SUCCESS), md=2),
    dbc.Col(kpi_card("Margem Média", f"{margem_media:.1f}%", "Lucro / Receita", PRIMARY_LIGHTER), md=2),
    dbc.Col(kpi_card("Taxa de Atraso", f"{taxa_atraso:.1f}%", "Entregas fora do prazo", DANGER), md=2),
    dbc.Col(kpi_card("Ticket Médio", f"R$ {ticket_medio:,.0f}", "Valor médio por venda", WARNING), md=2),
    dbc.Col(kpi_card("Meta Atingida", f"{meta_atingida_pct:.1f}%", "Vendas que bateram meta", SUCCESS if meta_atingida_pct > 50 else DANGER), md=2),
], className='g-3', style={'padding': '20px 30px'})

# Tabs
tabs = dbc.Tabs([
    dbc.Tab(label="Visão Geral", tab_id="tab-overview", 
            label_style={'color': TEXT_SECONDARY}, active_label_style={'color': SECONDARY}),
    dbc.Tab(label="Análise Regional", tab_id="tab-regional",
            label_style={'color': TEXT_SECONDARY}, active_label_style={'color': SECONDARY}),
    dbc.Tab(label="Análise de Produtos", tab_id="tab-products",
            label_style={'color': TEXT_SECONDARY}, active_label_style={'color': SECONDARY}),
    dbc.Tab(label="Análise Analítica", tab_id="tab-analytics",
            label_style={'color': TEXT_SECONDARY}, active_label_style={'color': SECONDARY}),
    dbc.Tab(label="Vendedores & Canais", tab_id="tab-sales",
            label_style={'color': TEXT_SECONDARY}, active_label_style={'color': SECONDARY}),
], id="tabs", active_tab="tab-overview",
   style={'padding': '0 30px'})

# Content area
content = html.Div(id="tab-content", style={'padding': '20px 30px'})

# Footer
footer = html.Div([
    html.Hr(style={'borderColor': BG_CARD_LIGHT}),
    html.P([
        "Dashboard de Inteligência de Negócios | Comercial Insight Ltda. | ",
        html.Span("Modelo Estrela (Star Schema) | ", style={'fontStyle': 'italic'}),
        html.Span("Fonte: Base de Dados Consolidada (analise_vendas_gold.csv)", style={'fontStyle': 'italic'})
    ], style={'color': TEXT_MUTED, 'fontSize': '11px', 'textAlign': 'center', 'padding': '10px'})
], style={'padding': '0 30px'})

# App Layout
app.layout = html.Div([
    header,
    kpi_row,
    tabs,
    content,
    footer
], style={'backgroundColor': BG_DARK, 'minHeight': '100vh', 'fontFamily': "'Inter', 'Segoe UI', sans-serif"})

# ============================================================
# CALLBACKS
# ============================================================

@callback(
    Output("tab-content", "children"),
    Input("tabs", "active_tab")
)
def render_tab(active_tab):
    if active_tab == "tab-overview":
        return html.Div([
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_receita_mensal(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([dcc.Graph(figure=create_receita_regiao(), config={'displayModeBar': False})], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_receita_lucro_produto(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([dcc.Graph(figure=create_vendas_canal(), config={'displayModeBar': False})], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_tipo_cliente(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([
                    html.H5("Insights Principais", style={'color': TEXT_PRIMARY, 'marginBottom': '15px'}),
                    html.Div([
                        html.Div([
                            html.Span("●", style={'color': DANGER, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span(f"Taxa de atraso crítica: {taxa_atraso:.1f}% das entregas fora do prazo", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                        html.Div([
                            html.Span("●", style={'color': WARNING, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span(f"Desconto médio de {desconto_medio:.1f}% impacta negativamente a margem", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                        html.Div([
                            html.Span("●", style={'color': SUCCESS, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span("Notebook: menor receita mas maior margem (23.5%)", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                        html.Div([
                            html.Span("●", style={'color': PRIMARY_LIGHTER, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span("Monitor: líder em receita (R$ 2.46M) com margem de 18.2%", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                        html.Div([
                            html.Span("●", style={'color': SECONDARY, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span("Apenas 7% das vendas atingiram a meta — metas irreais", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                        html.Div([
                            html.Span("●", style={'color': ACCENT, 'marginRight': '10px', 'fontSize': '16px'}),
                            html.Span("Centro-Oeste: maior volume de descontos e menor margem operacional", 
                                     style={'color': TEXT_SECONDARY, 'fontSize': '13px'})
                        ], style={'marginBottom': '12px'}),
                    ])
                ], style={**CARD_STYLE, 'height': '100%'}), md=6),
            ], className='g-3'),
        ])
    
    elif active_tab == "tab-regional":
        return html.Div([
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_atraso_regiao(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_sazonalidade(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_lucro_marca_regiao(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_canal_regiao(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_matriz_decisao(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_margem_boxplot(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([
                    html.H5("Resumo Regional", style={'color': TEXT_PRIMARY, 'marginBottom': '15px'}),
                    create_region_table()
                ], style=CARD_STYLE), md=12),
            ], className='g-3'),
        ])
    
    elif active_tab == "tab-products":
        return html.Div([
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_receita_lucro_produto(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([dcc.Graph(figure=create_desconto_margem_produto(), config={'displayModeBar': False})], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_atraso_produto(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_produto_performance_radar(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([
                    html.H5("Análise de Portfólio", style={'color': TEXT_PRIMARY, 'marginBottom': '15px'}),
                    create_product_table()
                ], style=CARD_STYLE), md=12),
            ], className='g-3'),
        ])
    
    elif active_tab == "tab-analytics":
        return html.Div([
            dbc.Row([
                dbc.Col(html.Div([
                    html.H5("Análise Analítica: Impacto do Desconto na Margem de Lucro", 
                            style={'color': TEXT_PRIMARY, 'marginBottom': '5px'}),
                    html.P("Correlação negativa significativa (p<0.001) entre desconto e margem em todas as regiões.",
                           style={'color': TEXT_SECONDARY, 'fontSize': '12px'})
                ], style={'padding': '10px 0'}), md=12),
            ]),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_desconto_margem(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([dcc.Graph(figure=create_correlacao_barras(), config={'displayModeBar': False})], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_regressao_regional(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([
                    html.H5("Resultados Estatísticos", style={'color': TEXT_PRIMARY, 'marginBottom': '15px'}),
                    create_stats_results()
                ], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_simulacao_cenario(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_faixa_desconto_prejuizo(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
        ])
    
    elif active_tab == "tab-sales":
        return html.Div([
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_top_vendedores(), config={'displayModeBar': False})], style=CARD_STYLE), md=7),
                dbc.Col(html.Div([dcc.Graph(figure=create_vendas_canal(), config={'displayModeBar': False})], style=CARD_STYLE), md=5),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_canal_regiao(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
                dbc.Col(html.Div([dcc.Graph(figure=create_meta_vendedor(), config={'displayModeBar': False})], style=CARD_STYLE), md=6),
            ], className='g-3'),
            dbc.Row([
                dbc.Col(html.Div([dcc.Graph(figure=create_segmento_faixa(), config={'displayModeBar': False})], style=CARD_STYLE), md=12),
            ], className='g-3'),
        ])

# ============================================================
# EXECUÇÃO
# ============================================================

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=8050)
