"""
============================================================
MODELO ESTRELA (STAR SCHEMA) — COMERCIAL INSIGHT LTDA.
============================================================
Implementação em Python do modelo dimensional proposto no
Relatório Final de Inteligência de Negócios.

Autor: Equipe de BI
Data: 2024
Fonte: analise_vendas_gold.csv (Camada Gold do Data Lake)

Arquitetura:
    ┌─────────────┐
    │  dim_tempo  │──┐
    └─────────────┘  │
    ┌─────────────┐  │
    │ dim_cliente │──┤
    └─────────────┘  │
    ┌─────────────┐  │    ┌──────────────┐
    │ dim_produto │──┼───▶│ fato_vendas  │
    └─────────────┘  │    └──────────────┘
    ┌─────────────┐  │
    │  dim_regiao │──┤
    └─────────────┘  │
    ┌─────────────┐  │
    │dim_vendedor │──┤
    └─────────────┘  │
    ┌─────────────┐  │
    │  dim_canal  │──┘
    └─────────────┘
============================================================
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Dict, List


# ============================================================
# 1. DEFINIÇÃO DAS CLASSES DO MODELO DIMENSIONAL
# ============================================================

@dataclass
class DimensionTable:
    """Classe base para tabelas dimensionais."""
    name: str
    primary_key: str
    description: str
    dataframe: pd.DataFrame = None

    @property
    def record_count(self) -> int:
        return len(self.dataframe) if self.dataframe is not None else 0

    @property
    def columns(self) -> List[str]:
        return list(self.dataframe.columns) if self.dataframe is not None else []

    def __repr__(self):
        return f"Dimension({self.name}) | PK: {self.primary_key} | Registros: {self.record_count}"


@dataclass
class FactTable:
    """Classe para a tabela fato."""
    name: str
    primary_key: str
    foreign_keys: List[str]
    measures: List[str]
    description: str
    dataframe: pd.DataFrame = None

    @property
    def record_count(self) -> int:
        return len(self.dataframe) if self.dataframe is not None else 0

    def __repr__(self):
        return (f"Fact({self.name}) | PK: {self.primary_key} | "
                f"FKs: {len(self.foreign_keys)} | "
                f"Medidas: {len(self.measures)} | "
                f"Registros: {self.record_count}")


class StarSchema:
    """
    Implementação do Modelo Estrela para o Data Warehouse
    da Comercial Insight Ltda.
    """

    def __init__(self, source_path: str):
        self.source_path = source_path
        self.dimensions: Dict[str, DimensionTable] = {}
        self.fact: FactTable = None
        self._raw_data: pd.DataFrame = None

        # Carregar e construir o modelo
        self._load_source()
        self._build_dimensions()
        self._build_fact_table()

    # --------------------------------------------------------
    # 1.1 CARREGAMENTO DA FONTE (CAMADA GOLD)
    # --------------------------------------------------------

    def _load_source(self):
        """Carrega a base Gold e corrige colunas com nomes corrompidos."""
        self._raw_data = pd.read_csv(self.source_path)

        # Correção de colunas com headers corrompidos
        cols = self._raw_data.columns.tolist()
        cols[11] = 'categoria'
        cols[15] = 'preco_unitario'
        self._raw_data.columns = cols

        # Converter campo de data
        self._raw_data['data'] = pd.to_datetime(self._raw_data['data'])

        print(f"[OK] Fonte carregada: {len(self._raw_data)} registros")

    # --------------------------------------------------------
    # 1.2 CONSTRUÇÃO DAS DIMENSÕES
    # --------------------------------------------------------

    def _build_dimensions(self):
        """Constrói todas as tabelas dimensionais a partir da fonte Gold."""

        # --- DIM_TEMPO ---
        dim_tempo_df = self._raw_data[['data', 'ano', 'mes', 'trimestre']].drop_duplicates().reset_index(drop=True)
        dim_tempo_df['id_tempo'] = dim_tempo_df.index + 1
        dim_tempo_df['mes_nome'] = dim_tempo_df['mes'].map({
            1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
            7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
        })
        # Reordenar colunas (PK primeiro)
        dim_tempo_df = dim_tempo_df[['id_tempo', 'data', 'ano', 'mes', 'trimestre', 'mes_nome']]

        self.dimensions['dim_tempo'] = DimensionTable(
            name='dim_tempo',
            primary_key='id_tempo',
            description='Dimensão temporal com granularidade diária. '
                        'Contém atributos de mês, trimestre e ano para análise de sazonalidade.',
            dataframe=dim_tempo_df
        )

        # --- DIM_CLIENTE ---
        # SCD Tipo 1: mantém o registro mais recente de cada cliente
        dim_cliente_df = self._raw_data.sort_values('data').groupby('cliente').agg(
            tipo_cliente=('tipo_cliente', 'last'),
            tempo_relacionamento_meses=('tempo_relacionamento_meses', 'last'),
            faixa_renda=('faixa_renda', 'last'),
            segmento=('segmento', 'last')
        ).reset_index()
        dim_cliente_df['id_cliente'] = dim_cliente_df.index + 1
        dim_cliente_df = dim_cliente_df[['id_cliente', 'cliente', 'tipo_cliente',
                                          'tempo_relacionamento_meses', 'faixa_renda', 'segmento']]

        self.dimensions['dim_cliente'] = DimensionTable(
            name='dim_cliente',
            primary_key='id_cliente',
            description='Dimensão de clientes com perfil demográfico e comportamental. '
                        'Implementa SCD Tipo 1 (mantém estado mais recente).',
            dataframe=dim_cliente_df
        )

        # --- DIM_PRODUTO ---
        dim_produto_df = self._raw_data.groupby(['produto', 'marca']).agg(
            categoria=('categoria', 'first'),
            linha_produto=('linha_produto', 'first'),
            preco_unitario=('preco_unitario', 'mean')
        ).reset_index()
        dim_produto_df['id_produto'] = dim_produto_df.index + 1
        dim_produto_df = dim_produto_df[['id_produto', 'produto', 'categoria',
                                          'marca', 'linha_produto', 'preco_unitario']]

        self.dimensions['dim_produto'] = DimensionTable(
            name='dim_produto',
            primary_key='id_produto',
            description='Dimensão de produtos com hierarquia: '
                        'Produto → Categoria → Marca → Linha de Produto.',
            dataframe=dim_produto_df
        )

        # --- DIM_REGIAO ---
        dim_regiao_df = self._raw_data[['regiao', 'cidade']].drop_duplicates().reset_index(drop=True)
        dim_regiao_df['id_regiao'] = dim_regiao_df.index + 1
        dim_regiao_df = dim_regiao_df[['id_regiao', 'regiao', 'cidade']]

        self.dimensions['dim_regiao'] = DimensionTable(
            name='dim_regiao',
            primary_key='id_regiao',
            description='Dimensão geográfica com hierarquia: Região → Cidade.',
            dataframe=dim_regiao_df
        )

        # --- DIM_VENDEDOR ---
        dim_vendedor_df = self._raw_data[['vendedor']].drop_duplicates().reset_index(drop=True)
        dim_vendedor_df['id_vendedor'] = dim_vendedor_df.index + 1
        dim_vendedor_df = dim_vendedor_df[['id_vendedor', 'vendedor']]

        self.dimensions['dim_vendedor'] = DimensionTable(
            name='dim_vendedor',
            primary_key='id_vendedor',
            description='Dimensão de vendedores da equipe comercial.',
            dataframe=dim_vendedor_df
        )

        # --- DIM_CANAL ---
        dim_canal_df = self._raw_data[['canal_venda']].drop_duplicates().reset_index(drop=True)
        dim_canal_df['id_canal'] = dim_canal_df.index + 1
        dim_canal_df = dim_canal_df[['id_canal', 'canal_venda']]

        self.dimensions['dim_canal'] = DimensionTable(
            name='dim_canal',
            primary_key='id_canal',
            description='Dimensão de canais de venda (Online / Loja Física).',
            dataframe=dim_canal_df
        )

        print(f"[OK] {len(self.dimensions)} dimensões construídas")

    # --------------------------------------------------------
    # 1.3 CONSTRUÇÃO DA TABELA FATO
    # --------------------------------------------------------

    def _build_fact_table(self):
        """Constrói a tabela fato com chaves estrangeiras e métricas."""

        fact_df = self._raw_data.copy()

        # Associar chaves surrogate das dimensões
        fact_df = fact_df.merge(
            self.dimensions['dim_tempo'].dataframe[['data', 'id_tempo']].drop_duplicates(subset=['data']),
            on='data', how='left'
        )
        fact_df = fact_df.merge(
            self.dimensions['dim_cliente'].dataframe[['cliente', 'id_cliente']],
            on='cliente', how='left'
        )
        # Para dim_produto: associar via produto + marca
        fact_df = fact_df.merge(
            self.dimensions['dim_produto'].dataframe[['produto', 'marca', 'id_produto']],
            on=['produto', 'marca'], how='left'
        )
        fact_df = fact_df.merge(
            self.dimensions['dim_regiao'].dataframe[['regiao', 'cidade', 'id_regiao']],
            on=['regiao', 'cidade'], how='left'
        )
        fact_df = fact_df.merge(
            self.dimensions['dim_vendedor'].dataframe[['vendedor', 'id_vendedor']],
            on='vendedor', how='left'
        )
        fact_df = fact_df.merge(
            self.dimensions['dim_canal'].dataframe[['canal_venda', 'id_canal']],
            on='canal_venda', how='left'
        )

        # Validação de integridade
        assert len(fact_df) == len(self._raw_data), \
            f"Erro de integridade: merge gerou {len(fact_df)} registros (esperado: {len(self._raw_data)})"

        # Selecionar colunas da tabela fato
        foreign_keys = ['id_tempo', 'id_cliente', 'id_produto', 'id_regiao', 'id_vendedor', 'id_canal']
        measures = ['quantidade', 'receita_bruta', 'receita', 'valor_desconto', 'desconto',
                    'custo_unitario', 'custo_total', 'lucro', 'margem_lucro',
                    'meta_venda', 'atingiu_meta', 'percentual_atingimento_meta',
                    'prazo_entrega_dias', 'status_entrega']

        fact_columns = ['id_venda'] + foreign_keys + measures
        fact_df = fact_df[fact_columns]

        self.fact = FactTable(
            name='fato_vendas',
            primary_key='id_venda',
            foreign_keys=foreign_keys,
            measures=measures,
            description='Tabela fato de vendas com granularidade de transação individual. '
                        'Cada registro representa uma venda realizada em 2024.',
            dataframe=fact_df
        )

        print(f"[OK] Tabela fato construída: {self.fact.record_count} registros")

    # --------------------------------------------------------
    # 2. MÉTODOS DE CONSULTA (SIMULAÇÃO DE QUERIES OLAP)
    # --------------------------------------------------------

    def query(self, dimensions: List[str], measures: List[str], 
              agg_func: str = 'sum', filters: Dict = None) -> pd.DataFrame:
        """
        Simula uma consulta OLAP sobre o modelo estrela.
        
        Parâmetros:
            dimensions: Lista de colunas dimensionais para GROUP BY
            measures: Lista de métricas para agregar
            agg_func: Função de agregação ('sum', 'mean', 'count')
            filters: Dicionário de filtros {coluna: valor}
        
        Retorna:
            DataFrame com o resultado da consulta
        """
        # Reconstruir visão desnormalizada (JOIN)
        result = self.fact.dataframe.copy()

        for dim_name, dim in self.dimensions.items():
            pk = dim.primary_key
            if pk in result.columns:
                result = result.merge(dim.dataframe, on=pk, how='left')

        # Aplicar filtros
        if filters:
            for col, val in filters.items():
                if isinstance(val, list):
                    result = result[result[col].isin(val)]
                else:
                    result = result[result[col] == val]

        # Agregar
        if agg_func == 'sum':
            return result.groupby(dimensions)[measures].sum().reset_index()
        elif agg_func == 'mean':
            return result.groupby(dimensions)[measures].mean().reset_index()
        elif agg_func == 'count':
            return result.groupby(dimensions)[measures].count().reset_index()
        else:
            raise ValueError(f"Função de agregação não suportada: {agg_func}")

    def get_denormalized_view(self) -> pd.DataFrame:
        """
        Retorna a visão desnormalizada completa (equivalente a um SELECT * 
        com todos os JOINs entre fato e dimensões).
        """
        result = self.fact.dataframe.copy()
        for dim_name, dim in self.dimensions.items():
            pk = dim.primary_key
            if pk in result.columns:
                result = result.merge(dim.dataframe, on=pk, how='left')
        return result

    # --------------------------------------------------------
    # 3. RELATÓRIO DO MODELO
    # --------------------------------------------------------

    def print_schema(self):
        """Imprime o schema completo do modelo estrela."""
        print("\n" + "=" * 70)
        print("  MODELO ESTRELA (STAR SCHEMA)")
        print("  Comercial Insight Ltda. — Data Warehouse de Vendas 2024")
        print("=" * 70)

        print(f"\n{'─' * 70}")
        print(f"  TABELA FATO: {self.fact.name}")
        print(f"{'─' * 70}")
        print(f"  Descrição: {self.fact.description}")
        print(f"  Registros: {self.fact.record_count:,}")
        print(f"  Chave Primária: {self.fact.primary_key}")
        print(f"  Chaves Estrangeiras: {', '.join(self.fact.foreign_keys)}")
        print(f"  Métricas: {', '.join(self.fact.measures)}")

        print(f"\n{'─' * 70}")
        print(f"  TABELAS DIMENSIONAIS ({len(self.dimensions)} dimensões)")
        print(f"{'─' * 70}")

        for name, dim in self.dimensions.items():
            print(f"\n  ▸ {dim.name.upper()}")
            print(f"    Chave: {dim.primary_key}")
            print(f"    Registros: {dim.record_count:,}")
            print(f"    Colunas: {', '.join(dim.columns)}")
            print(f"    Descrição: {dim.description}")

        print(f"\n{'─' * 70}")
        print(f"  RELACIONAMENTOS")
        print(f"{'─' * 70}")
        for fk in self.fact.foreign_keys:
            dim_name = fk.replace('id_', 'dim_')
            if dim_name in self.dimensions:
                dim = self.dimensions[dim_name]
                print(f"  fato_vendas.{fk} ──── N:1 ────▸ {dim.name}.{dim.primary_key}")

        print("\n" + "=" * 70)

    def print_sample_queries(self):
        """Demonstra consultas OLAP sobre o modelo."""
        print("\n" + "=" * 70)
        print("  EXEMPLOS DE CONSULTAS OLAP")
        print("=" * 70)

        # Query 1: Receita por Região
        print("\n  [Query 1] Receita e Lucro por Região:")
        print("  " + "-" * 50)
        q1 = self.query(
            dimensions=['regiao'],
            measures=['receita', 'lucro']
        ).sort_values('receita', ascending=False)
        print(q1.to_string(index=False))

        # Query 2: Margem média por Produto
        print("\n\n  [Query 2] Margem Média por Produto:")
        print("  " + "-" * 50)
        q2 = self.query(
            dimensions=['produto'],
            measures=['margem_lucro'],
            agg_func='mean'
        ).sort_values('margem_lucro', ascending=False)
        print(q2.to_string(index=False))

        # Query 3: Vendas por Canal e Trimestre
        print("\n\n  [Query 3] Receita por Canal e Trimestre:")
        print("  " + "-" * 50)
        q3 = self.query(
            dimensions=['canal_venda', 'trimestre'],
            measures=['receita']
        ).sort_values(['canal_venda', 'trimestre'])
        print(q3.to_string(index=False))

        # Query 4: Filtro - apenas Centro-Oeste
        print("\n\n  [Query 4] Lucro por Produto (Filtro: Centro-Oeste):")
        print("  " + "-" * 50)
        q4 = self.query(
            dimensions=['produto'],
            measures=['lucro', 'receita'],
            filters={'regiao': 'CENTRO-OESTE'}
        ).sort_values('lucro', ascending=False)
        print(q4.to_string(index=False))

        print("\n" + "=" * 70)


# ============================================================
# 4. EXECUÇÃO PRINCIPAL
# ============================================================

if __name__ == '__main__':
    # Caminho para a base Gold
    SOURCE_PATH = 'data.csv'

    # Instanciar o modelo estrela
    star = StarSchema(source_path=SOURCE_PATH)

    # Exibir schema completo
    star.print_schema()

    # Demonstrar consultas
    star.print_sample_queries()

    # Exportar dimensões e fato como CSVs (opcional)
    print("\n[INFO] Exportando tabelas para CSV...")
    star.fact.dataframe.to_csv('fato_vendas.csv', index=False)
    for name, dim in star.dimensions.items():
        dim.dataframe.to_csv(f'{name}.csv', index=False)
    print("[OK] Arquivos exportados: fato_vendas.csv, dim_*.csv")
