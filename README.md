# Dashboard de Inteligência de Negócios — Comercial Insight Ltda.

## Visão Geral

Projeto completo de Business Intelligence contendo:

1. **Dashboard Interativo** (`app.py`) — Painel analítico com 5 abas e +20 visualizações
2. **Modelo Estrela** (`modelo_estrela.py`) — Implementação do Star Schema em Python (OOP)
3. **Diagrama do Modelo** (`modelo_estrela_diagrama.png`) — Representação visual do DW
4. **Tabelas Dimensionais** (`dim_*.csv`) — Dimensões exportadas em CSV
5. **Tabela Fato** (`fato_vendas.csv`) — Fato de vendas exportada em CSV

---

## Estrutura do Projeto

```
dashboard_bi_final/
├── app.py                          ← Dashboard interativo (Dash/Plotly)
├── modelo_estrela.py               ← Modelo Estrela em Python (OOP)
├── modelo_estrela.d2               ← Código-fonte do diagrama
├── modelo_estrela_diagrama.png     ← Diagrama visual do Star Schema
├── data.csv                        ← Base Gold (fonte de dados)
├── fato_vendas.csv                 ← Tabela Fato exportada
├── dim_tempo.csv                   ← Dimensão Tempo
├── dim_cliente.csv                 ← Dimensão Cliente
├── dim_produto.csv                 ← Dimensão Produto
├── dim_regiao.csv                  ← Dimensão Região
├── dim_vendedor.csv                ← Dimensão Vendedor
├── dim_canal.csv                   ← Dimensão Canal
├── requirements.txt                ← Dependências Python
└── README.md                       ← Este arquivo
```

---

## Como Executar

### Pré-requisitos

- Python 3.10 ou superior
- pip (gerenciador de pacotes)

### Instalação

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

### Rodar o Dashboard

```bash
python app.py
```

Acesse: **http://127.0.0.1:8050**

### Rodar o Modelo Estrela (independente)

```bash
python modelo_estrela.py
```

Exibe o schema completo, exemplos de consultas OLAP e exporta os CSVs.

---

## Modelo Estrela (Star Schema)

```
         dim_tempo (338) ──┐
        dim_cliente (199) ──┤
        dim_produto  (32) ──┼──▶ fato_vendas (1.000 registros)
         dim_regiao  (10) ──┤
       dim_vendedor  (20) ──┤
          dim_canal   (2) ──┘
```

| Tabela | Tipo | Registros | Chave |
|--------|------|-----------|-------|
| fato_vendas | Fato | 1.000 | id_venda |
| dim_tempo | Dimensão | 338 | id_tempo |
| dim_cliente | Dimensão | 199 | id_cliente |
| dim_produto | Dimensão | 32 | id_produto |
| dim_regiao | Dimensão | 10 | id_regiao |
| dim_vendedor | Dimensão | 20 | id_vendedor |
| dim_canal | Dimensão | 2 | id_canal |

---

## Dashboard — Abas

| Aba | Conteúdo |
|-----|----------|
| Visão Geral | KPIs, evolução mensal, receita por região/produto/canal |
| Análise Regional | Taxa de atraso, sazonalidade, matriz de decisão |
| Análise de Produtos | Receita/lucro, correlação desconto-margem, radar |
| Análise Analítica | Pearson, Regressão, ANOVA, simulação Centro-Oeste |
| Vendedores & Canais | Ranking, meta atingida, segmento, faixa de renda |

---

## Tecnologias

- **Python 3.11** — Linguagem principal
- **Dash + Plotly** — Framework de dashboard interativo
- **Pandas + NumPy** — Manipulação e análise de dados
- **SciPy** — Testes estatísticos (Pearson, ANOVA, Regressão)
- **Dash Bootstrap Components** — UI responsiva

---

## Paleta de Cores

| Cor | Hex | Uso |
|-----|-----|-----|
| Primary | #1D2362 | Cor principal, header, fundo |
| Secondary | #4ECDC4 | Destaques positivos |
| Accent | #FF6B6B | Alertas, destaques negativos |
| Warning | #FFE66D | Atenção |
| Success | #2ECC71 | Indicadores positivos |
| Danger | #E74C3C | Indicadores críticos |

---

## Fonte dos Dados

Base de Dados Consolidada: `data.csv` (analise_vendas_gold.csv — 1.000 registros de vendas do ano 2024).
