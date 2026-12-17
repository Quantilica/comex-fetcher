---
dataset:
  id: validacao
  fonte: comex
  titulo: "Totais para validação dos arquivos anuais"
  resumo: "Totais anuais de linhas, valor e peso de cada nome_arquivo de exportação e importação, para conferir o que foi baixado."
  orgao: "Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX)"
  pagina_oficial: "https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta"
  licenca: "Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas"
  periodicidade: "republicada junto com a base (sufixo 20261006 no bruto)"
  cobertura: {inicio: 1997-01, fim: em-curso}
  unidade: "um nome_arquivo anual de dados (nome em `nome_arquivo`) com seus totais"
  granularidade: {espacial: "não se aplica", temporal: "ano"}
  formato_bruto: "CSV `EXP_TOTAIS_CONFERENCIA.csv`, `IMP_TOTAIS_CONFERENCIA.csv`, `EXP_TOTAIS_CONFERENCIA_MUN.csv` e `IMP_TOTAIS_CONFERENCIA_MUN.csv`, separador ponto e vírgula, campos de texto entre aspas"
  lake: {estado: convertido, particoes: [], chave: [nome_arquivo], colunas: 8}
  unidades_de_medida: null
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 2.5.2
---

# Totais para validação dos arquivos anuais

## Resumo

Quatro pequenas tabelas (exportação e importação, por NCM e por município) com uma linha por nome_arquivo anual: número de linhas e soma das medidas. Servem para conferir se o nome_arquivo baixado e convertido está completo. A fonte as chama de "Totais para validação".

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `comex/validacao` |
| Órgão | Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX) |
| Página oficial | https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta |
| Licença | Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas |
| Periodicidade | republicada junto com a base (sufixo 20261006 no bruto) |
| Cobertura | 1997-01 a em-curso |
| Unidade (uma linha) | um nome_arquivo anual de dados (nome em `nome_arquivo`) com seus totais |
| Granularidade | espacial: não se aplica; temporal: ano |
| Formato bruto | CSV `EXP_TOTAIS_CONFERENCIA.csv`, `IMP_TOTAIS_CONFERENCIA.csv`, `EXP_TOTAIS_CONFERENCIA_MUN.csv` e `IMP_TOTAIS_CONFERENCIA_MUN.csv`, separador ponto e vírgula, campos de texto entre aspas |
| Estado no lake | convertido |
| Partições | — |
| Chave | `nome_arquivo` |
| Colunas | 8 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 2.5.2 |

## Origem e coleta

- O fetcher baixa os quatro CSV de `https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/ncm/` e `.../mun/`. No bruto: `exp-validacao@AAAAMMDD.csv`, `imp-validacao`, `exp-mun-validacao` e `imp-mun-validacao`, todos com o sufixo 20261006 (conferido em 2026-11-09).

## Conteúdo

- 30 linhas por nome_arquivo (anos 1997 a 2026, conferido em 2026-11-10). A coluna `nome_arquivo` traz o nome do CSV de dados (`EXP_1997.csv`, `IMP_1997_MUN.csv`).
- O layout varia por tabela: a de exportação por NCM tem `soma_quantidade_estatistica`; a de importação por NCM, também `soma_valor_frete_usd` e `soma_valor_seguro_usd`; as municipais só `soma_peso_liquido_kg` e `soma_valor_fob_usd`.
- **Conferência feita:** para os anos convertidos (exportação e importação por NCM: 1997, 2005, 2015, 2025, 2026; por município: 1997, 2010, 2026), `quantidade_linhas` e as somas de `soma_valor_fob_usd`, `soma_peso_liquido_kg`, `soma_quantidade_estatistica`, `soma_valor_frete_usd` e `soma_valor_seguro_usd` são iguais às do lake. Os totais de `soma_valor_fob_usd` e `soma_peso_liquido_kg` de `exp` e `exp-mun` (e de `imp` e `imp-mun`) são iguais nos anos 1997, 2005, 2010, 2015, 2020, 2024 e 2025.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `nome_arquivo` | `ARQUIVO` | texto | Nome do arquivo anual de dados a que a linha se refere (por exemplo `EXP_1997.csv`, `IMP_2026_MUN.csv`). | — | — |
| `ano` | `CO_ANO` | inteiro | Ano do arquivo de dados. | — | — |
| `soma_quantidade_estatistica` | `QT_ESTAT` | inteiro | Soma de `quantidade_estatistica` do arquivo; só nas tabelas por NCM. Soma de quantidades em unidades diferentes, sem significado físico. | unidade estatística (mista) | — |
| `soma_peso_liquido_kg` | `KG_LIQUIDO` | inteiro | Soma de `peso_liquido_kg` do arquivo. | kg | — |
| `soma_valor_fob_usd` | `VL_FOB` | inteiro | Soma de `valor_fob_usd` do arquivo. | US$ | — |
| `soma_valor_frete_usd` | `VL_FRETE` | inteiro | Soma de `valor_frete_usd` do arquivo; só na importação por NCM. | US$ (não confirmado pela fonte) | — |
| `soma_valor_seguro_usd` | `VL_SEGURO` | inteiro | Soma de `valor_seguro_usd` do arquivo; só na importação por NCM. | US$ (não confirmado pela fonte) | — |
| `quantidade_linhas` | `NUMERO_LINHAS` | inteiro | Número de linhas de dados do arquivo, sem o cabeçalho. | linhas | — |

## No lake

- Dataset `comex/validacao`, sem partição; um Parquet por CSV (`exp-validacao.parquet`, `imp-validacao.parquet`, `exp-mun-validacao.parquet`, `imp-mun-validacao.parquet`).
- O contrato de colunas (`contratos/validacao.columns.toml`) dá o nome e o tipo de cada coluna: `ano` é `int32` e os totais e a contagem de linhas são `int64`. A conversão lê o CSV com o DuckDB em latin-1. As colunas ausentes em uma tabela simplesmente não existem naquele nome_arquivo.
- Os totais são `int64` (o maior chega a 10^12 e cabe), então comparam direto com a soma das colunas dos dados.

## Cuidados de uso

- **O nome_arquivo de origem só aparece em `nome_arquivo`.** Não há coluna que diga qual das quatro tabelas é; use o nome em `nome_arquivo` (`EXP_`, `IMP_`, `_MUN`).
- **Compare só o que foi baixado.** Os totais descrevem os arquivos publicados na data do sufixo; um ano baixado antes de uma nova versão (por exemplo o ano corrente) não bate.
- **`soma_quantidade_estatistica` somado não tem significado.** A soma mistura unidades; serve apenas para conferir integridade.
- **Somas inteiras.** Os totais são inteiros, como as colunas que somam.

## Exemplos

Conferir o número de linhas de um ano do lake com o total publicado:

```sql
SELECT v.quantidade_linhas AS publicado, COUNT(*) AS no_lake
FROM read_parquet('lake/comex/validacao/exp-validacao.parquet') v,
     read_parquet('lake/comex/exp/ano=2025/*.parquet') e
WHERE v.ano = 2025
GROUP BY v.quantidade_linhas;
```

## Referências

- Estatísticas de Comércio Exterior em Dados Abertos (MDIC): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Aviso sobre o nome_arquivo único (Informativo SECEX 029/2025): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/informativos/informativo-2025-029
- Comex Stat: https://comexstat.mdic.gov.br/
