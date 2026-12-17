---
dataset:
  id: imp
  fonte: comex
  titulo: "Importações brasileiras por NCM"
  resumo: "Importações do Brasil por mês, NCM, país, UF, via e URF, em valor FOB, peso líquido e quantidade estatística."
  orgao: "Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX)"
  pagina_oficial: "https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta"
  licenca: "Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas"
  periodicidade: "mensal; o arquivo do ano corrente cresce a cada mês (a fonte não declara periodicidade formal)"
  cobertura: {inicio: 1997-01, fim: em-curso}
  unidade: "importação de uma NCM, num mês, por unidade estatística, país, UF, via e URF (linha agregada, não uma operação individual)"
  granularidade: {espacial: "UF do produto, país e URF", temporal: "mês"}
  formato_bruto: "CSV `EXP_AAAA.csv` / `IMP_AAAA.csv` (um por ano), separador ponto e vírgula, cabeçalho na primeira linha, campos de código entre aspas e medidas sem aspas, terminador CRLF; os arquivos conferidos são ASCII e o fetcher os lê como latin-1"
  lake: {estado: convertido, particoes: [ano], chave: [ano, mes, codigo_ncm, codigo_unidade_estatistica, codigo_pais, sigla_uf, codigo_via, codigo_urf], colunas: 13}
  unidades_de_medida:
    quantidade_estatistica: "quantidade na unidade estatística indicada em codigo_unidade_estatistica (ver tabela unidade)"
    peso_liquido_kg: "quilograma líquido (kg)"
    valor_fob_usd: "US$ FOB (valor em dólar)"
    valor_frete_usd: "não informado pela fonte"
    valor_seguro_usd: "não informado pela fonte"
  dados_pessoais: nenhum
  eras:
    - {desde: 1997-01, mudanca: "nomenclatura NCM; de 1989 a 1996 a série usa a NBM (dataset imp-nbm)"}
  revisado_em: 2026-11-10
  versao_fetcher: 2.5.2
---

# Importações brasileiras por NCM

## Resumo

As importações brasileiras detalhadas por Nomenclatura Comum do Mercosul (NCM), que alimentam a balança comercial e o Comex Stat. Cada linha soma as operações de um mês com a mesma NCM, unidade estatística, país, UF do produto, via de transporte e URF. A importação traz, além do valor FOB, o frete e o seguro. Os arquivos municipais (`imp-mun`) reabrem o mesmo total por município da empresa e posição SH4.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `comex/imp` |
| Órgão | Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX) |
| Página oficial | https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta |
| Licença | Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas |
| Periodicidade | mensal; o arquivo do ano corrente cresce a cada mês (a fonte não declara periodicidade formal) |
| Cobertura | 1997-01 a em-curso |
| Unidade (uma linha) | importação de uma NCM, num mês, por unidade estatística, país, UF, via e URF (linha agregada, não uma operação individual) |
| Granularidade | espacial: UF do produto, país e URF; temporal: mês |
| Formato bruto | CSV `EXP_AAAA.csv` / `IMP_AAAA.csv` (um por ano), separador ponto e vírgula, cabeçalho na primeira linha, campos de código entre aspas e medidas sem aspas, terminador CRLF; os arquivos conferidos são ASCII e o fetcher os lê como latin-1 |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `mes`, `codigo_ncm`, `codigo_unidade_estatistica`, `codigo_pais`, `sigla_uf`, `codigo_via`, `codigo_urf` |
| Colunas | 13 |
| Unidades de medida | `quantidade_estatistica`: quantidade na unidade estatística indicada em codigo_unidade_estatistica (ver tabela unidade); `peso_liquido_kg`: quilograma líquido (kg); `valor_fob_usd`: US$ FOB (valor em dólar); `valor_frete_usd`: não informado pela fonte; `valor_seguro_usd`: não informado pela fonte |
| Dados pessoais | nenhum |
| Eras | 1997-01: nomenclatura NCM; de 1989 a 1996 a série usa a NBM (dataset imp-nbm) |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 2.5.2 |

## Origem e coleta

- O fetcher baixa um CSV por ano e direção da base de dados bruta do MDIC (`https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/ncm/IMP_AAAA.csv`). No bruto, o arquivo recebe um sufixo de data, `imp_AAAA@AAAAMMDD.csv`, e um arquivo `.manifest.json` ao lado. O sufixo registra a data de última modificação informada pelo servidor; quando o servidor publica uma versão nova do mesmo ano, as duas ficam no bruto e o lake converte a mais recente.
- O fetcher confere a primeira linha útil de cada CSV e descarta respostas que não são dados (a fonte devolve `206` com código PHP para arquivo inexistente). Os arquivos únicos (`*_COMPLETA.zip`), que o MDIC deixou de oferecer em 2025, a calendarização (`dados_calendario.xlsx`) e as correlações das classificações antigas não são baixados.
- Versões no bruto conferidas em 2026-11-09: um arquivo por ano, de 1997 a 2026 (conferido pela listagem do bruto).

## Conteúdo

- Uma linha por combinação de mês, NCM, unidade estatística, país, UF, via e URF. A chave da fonte é única nas amostras convertidas (zero duplicatas em 1997, 2005, 2015, 2025 e 2026).
- Cobertura anunciada pela fonte: 1997 a 2026 ("Últimos dados disponíveis: janeiro - outubro de 2026", página atualizada em 06/11/2026). Cobertura no bruto: 30 arquivos anuais, 1997 a 2026 (conferido em 2026-11-09). O arquivo de 2026 coletado em 2026-10-06 traz os meses 01 a 09.
- Conferência por amostra: convertidos 1997, 2005, 2015, 2025 e 2026 (amostra); o número de linhas, a soma de `valor_fob_usd`, `peso_liquido_kg` e `quantidade_estatistica`, `valor_frete_usd` e `valor_seguro_usd` de cada ano é igual ao do arquivo de totais para validação (dataset `validacao`) publicado pela fonte.
- Todas as linhas amostradas têm NCM com 8 dígitos e, todo código de NCM, país, via, URF e unidade das amostras existe nas tabelas auxiliares do mesmo lote (conferido em 2026-11-10).
- Eras: de 1989 a 1996 a fonte publica a série histórica pela NBM (`imp-nbm`); a partir de 1997, pela NCM, neste dataset. Não há outra quebra de layout nas amostras.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `CO_ANO` | inteiro | Ano de referência do registro. É igual ao ano da partição `ano` (que vem do nome do arquivo), por isso a coluna não é gravada no Parquet. | — | — |
| `mes` | `CO_MES` | inteiro | Mês de referência do registro (1 a 12); a fonte publica com dois dígitos (`01`). | — | — |
| `codigo_ncm` | `CO_NCM` | texto | Código da mercadoria na Nomenclatura Comum do Mercosul (NCM), com 8 dígitos e zeros à esquerda; liga à tabela auxiliar `ncm`. | — | — |
| `codigo_unidade_estatistica` | `CO_UNID` | texto | Código da unidade estatística da NCM, na qual `quantidade_estatistica` é medida (2 dígitos, `10` a `24`); liga à tabela auxiliar `unidade`. | — | — |
| `codigo_pais` | `CO_PAIS` | texto | Código do país de origem da mercadoria, com 3 dígitos e zeros à esquerda; liga à tabela auxiliar `pais`. | — | — |
| `sigla_uf` | `SG_UF_NCM` | texto | Sigla da UF de origem (exportação) ou destino (importação) do produto, segundo a página do Comex Stat; aceita também códigos que não são UF (`ND` = não declarada, `EX`, `CB`...). | — | — |
| `codigo_via` | `CO_VIA` | texto | Código da via de transporte (2 dígitos, `00` a `15` e `99`); liga à tabela auxiliar `via`. | — | — |
| `codigo_urf` | `CO_URF` | texto | Código da Unidade da Receita Federal de embarque (exportação) ou desembarque (importação), com 7 dígitos; liga à tabela auxiliar `urf`. | — | — |
| `quantidade_estatistica` | `QT_ESTAT` | inteiro | Quantidade estatística, na unidade de `codigo_unidade_estatistica`; zero quando a quantidade não se aplica ou não foi informada. | unidade estatística da NCM | — |
| `peso_liquido_kg` | `KG_LIQUIDO` | inteiro | Peso líquido da mercadoria, em quilogramas inteiros (a fonte publica sem casas decimais). | kg | — |
| `valor_fob_usd` | `VL_FOB` | inteiro | Valor FOB da operação, em dólares dos Estados Unidos inteiros (a fonte publica sem casas decimais). | US$ | — |
| `valor_frete_usd` | `VL_FRETE` | inteiro | Valor do frete; a fonte não descreve o campo nem informa a moeda (a mesma dos demais valores, dólares, por analogia), em unidades inteiras. | US$ (não confirmado pela fonte) | — |
| `valor_seguro_usd` | `VL_SEGURO` | inteiro | Valor do seguro; a fonte não descreve o campo nem informa a moeda (a mesma dos demais valores, dólares, por analogia), em unidades inteiras. | US$ (não confirmado pela fonte) | — |

## No lake

- Dataset `comex/imp`, particionado por `ano` (inteiro, extraído do nome do arquivo); um Parquet por ano (`imp_AAAA.parquet`).
- Os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/imp.columns.toml`), que guarda o nome de cada coluna no CSV (`nome_na_fonte`). A conversão lê o CSV com o DuckDB em latin-1, separador `;`, e grava o Parquet **tipado**: códigos como texto, com os zeros à esquerda (`codigo_ncm`, `codigo_urf`, `codigo_via` e `codigo_pais`), `mes` como `int32` e as medidas (`peso_liquido_kg`, `valor_fob_usd`, `quantidade_estatistica`) como `int64`, porque a fonte só publica números inteiros (conferido em todos os arquivos, sem nenhum valor fracionário).
- A coluna `CO_ANO` do CSV é a partição `ano` e não é gravada no Parquet; se algum valor diferisse do ano do arquivo, o motor a guardaria como `ano_dado` em vez de descartá-la.
- Nenhuma linha é descartada: a contagem de linhas do lake é igual à do arquivo bruto menos o cabeçalho, em todas as amostras.
- A chave de arquivo no lake é o nome do arquivo sem a data (`imp_AAAA`); uma versão mais nova do mesmo ano o substitui.

## Cuidados de uso

- **Medidas inteiras.** As medidas são `int64` (a fonte publica em US$ e kg inteiros): somam direto, sem `CAST`. A soma de um ano não cabe em `int32`.
- **Valor FOB em US$, sem ajuste.** A fonte informa dólar FOB; não informa deflator nem câmbio. Séries longas em dólar nominal não descontam inflação.
- **`quantidade_estatistica` não é comparável entre linhas.** A unidade muda com `codigo_unidade_estatistica` (quilograma, número, litro, metro cúbico...). Somar `quantidade_estatistica` entre NCMs distintas não tem sentido. Em exportação de 2026, em 66.826 das 874.235 linhas com `codigo_unidade_estatistica` 10 (quilograma), `quantidade_estatistica` é 0; a quantidade então só está em `peso_liquido_kg` (conferido em 2026-11-10).
- **Linhas com valor zero.** Há linhas com `valor_fob_usd` igual a 0 (por exemplo 1.036 em 1997 e 2.806 em 2026) e muitas com `peso_liquido_kg` 0 (conferido nas amostras): são mercadorias de valor ou peso desprezível, não erros de leitura.
- **Ano corrente parcial.** O arquivo de 2026 vai só até o último mês divulgado (09 na coleta de 2026-10-06). Compare apenas meses completos.
- **Revisões.** A fonte afirma que anos anteriores estão congelados e que basta baixar o ano mais recente (Informativo 029/2025). Os sufixos de data dos arquivos recentes, porém, mostram uma nova versão de cada ano no início do ano seguinte (por exemplo, 2025 em 20260205).
- **Não some com `imp-mun` nem com `repetro`.** Os arquivos municipais repetem o mesmo valor total; os totais de `valor_fob_usd` e `peso_liquido_kg` de imp e imp-mun coincidem em todos os anos conferidos (1997, 2005, 2010, 2015, 2020, 2024 e 2025, pelos totais de validação). A série REPETRO é separada e não compõe a balança divulgada.
- **Códigos que não são lugar.** `sigla_uf` aceita valores como `ND` (não declarada); `codigo_pais` `000` é "Não Definido". Consulte as tabelas auxiliares antes de agrupar por UF ou país.
- **Excel.** A própria fonte avisa que softwares de planilha podem perder linhas: use ferramentas de banco de dados.

## Exemplos

Valor importado (US$ bilhões) por UF do produto em 2025, com as 5 maiores:

```python
import polars as pl

df = pl.scan_parquet("lake/comex/imp/**/*.parquet", hive_partitioning=True)
top = (
    df.filter(pl.col("ano") == 2025)
    .group_by("sigla_uf")
    .agg((pl.col("valor_fob_usd").sum() / 1e9).alias("bi_usd"))
    .sort("bi_usd", descending=True)
    .head(5)
    .collect()
)
```

O mesmo em DuckDB, com os códigos descritos pela tabela `uf`:

```sql
SELECT e.sigla_uf, u.nome_uf, SUM(e.valor_fob_usd) / 1e9 AS bi_usd
FROM read_parquet('lake/comex/imp/*/*.parquet', hive_partitioning = true) e
LEFT JOIN read_parquet('lake/comex/auxiliary-tables/uf.parquet') u ON u.sigla_uf = e.sigla_uf
WHERE e.ano = 2025
GROUP BY ALL ORDER BY bi_usd DESC LIMIT 5;
```

## Referências

- Estatísticas de Comércio Exterior em Dados Abertos (MDIC): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Aviso sobre o arquivo único (Informativo SECEX 029/2025): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/informativos/informativo-2025-029
- Comex Stat: https://comexstat.mdic.gov.br/
