# Dashboard de Inteligência de Negócios - Comercial Insight Ltda.

## Visão Geral

Dashboard interativo desenvolvido em Python com Dash/Plotly para análise de vendas da Comercial Insight Ltda. referente ao ano de 2024. O dashboard apresenta análises descritivas e analíticas baseadas no Relatório Final de Inteligência de Negócios.

## Tecnologias Utilizadas

| Tecnologia | Versão | Finalidade |
|---|---|---|
| Python | 3.11 | Linguagem principal |
| Dash | 4.1 | Framework de dashboard |
| Plotly | 6.7 | Visualizações interativas |
| Dash Bootstrap Components | 2.0 | Layout responsivo |
| Pandas | - | Manipulação de dados |
| SciPy | - | Análises estatísticas |
| NumPy | - | Computação numérica |

## Paleta de Cores

A cor principal da paleta é **#1D2362** (azul escuro profissional), complementada por:

- **#4ECDC4** - Verde-água (destaques positivos)
- **#FF6B6B** - Vermelho coral (alertas)
- **#FFE66D** - Amarelo (avisos)
- **#2ECC71** - Verde (sucesso)
- **#4A5BC7** - Azul médio (elementos secundários)

## Estrutura do Dashboard

O dashboard é organizado em 5 abas principais:

### 1. Visão Geral
Apresenta os KPIs principais (Receita, Lucro, Margem, Taxa de Atraso, Ticket Médio, Meta Atingida), evolução mensal da receita, distribuição por região, receita e lucro por produto, análise por canal de venda, tipo de cliente e painel de insights principais.

### 2. Análise Regional
Detalha a performance por região com taxa de atraso, sazonalidade trimestral, dependência de marcas, receita por canal e região, matriz de decisão regional (margem vs atraso), distribuição da margem (boxplot) e tabela resumo.

### 3. Análise de Produtos
Avalia o portfólio com receita e lucro por produto, correlação entre desconto e margem por produto, taxa de atraso logístico, radar de performance comparativa e tabela analítica.

### 4. Análise Analítica
Aprofunda o impacto do desconto na margem de lucro com scatter plot por região, correlação de Pearson, regressão linear regional, resultados estatísticos (ANOVA), simulação de cenário (Centro-Oeste) e taxa de prejuízo por faixa de desconto.

### 5. Vendedores & Canais
Apresenta ranking dos top vendedores por lucro, distribuição por canal, receita por canal e região, percentual de meta atingida e análise por segmento e faixa de renda.

## Como Executar

```bash
# Instalar dependências
pip install dash dash-bootstrap-components plotly pandas numpy scipy statsmodels

# Executar o dashboard
cd dashboard
python app.py
```

O dashboard estará disponível em `http://localhost:8050`.

## Requisitos

```
dash>=4.0
dash-bootstrap-components>=2.0
plotly>=6.0
pandas>=2.0
numpy>=1.24
scipy>=1.10
statsmodels>=0.14
```

## Fonte dos Dados

Base de Dados Consolidada: `analise_vendas_gold.csv` (999 registros de vendas do ano 2024).
