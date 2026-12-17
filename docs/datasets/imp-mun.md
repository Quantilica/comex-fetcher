---
dataset:
  id: imp-mun
  fonte: comex
  titulo: "Importações brasileiras por município da empresa e SH4"
  resumo: "Importações do Brasil por mês, posição SH4, país e município (domicílio fiscal) da empresa importadora."
  orgao: "Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX)"
  pagina_oficial: "https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta"
  licenca: "Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas"
  periodicidade: "mensal; o arquivo do ano corrente cresce a cada mês (a fonte não declara periodicidade formal)"
  cobertura: {inicio: 1997-01, fim: em-curso}
  unidade: "importação de uma posição SH4, num mês, para um país, por município e UF da empresa declarante (linha agregada)"
  granularidade: {espacial: "município e UF do domicílio fiscal da empresa", temporal: "mês"}
  formato_bruto: "CSV `EXP_AAAA_MUN.csv` / `IMP_AAAA_MUN.csv` (um por ano), separador ponto e vírgula, cabeçalho na primeira linha, campos de código entre aspas e medidas sem aspas, terminador CRLF; os arquivos conferidos são ASCII e o fetcher os lê como latin-1"
  lake: {estado: convertido, particoes: [ano], chave: [ano, mes, codigo_sh4, codigo_pais, sigla_uf, codigo_municipio_ibge], colunas: 8}
  unidades_de_medida:
    peso_liquido_kg: "quilograma líquido (kg)"
    valor_fob_usd: "US$ FOB (valor em dólar)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 2.5.2
---

# Importações brasileiras por município da empresa e SH4

## Resumo

As importações brasileiras abertas pelo município do domicílio fiscal da empresa que declarou a operação, com a mercadoria no nível de posição SH4. Responde onde estão as empresas que exportam ou importam, não onde a mercadoria foi produzida ou consumida. O detalhe por NCM, UF do produto, via e URF está em `imp`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `comex/imp-mun` |
| Órgão | Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX) |
| Página oficial | https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta |
| Licença | Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas |
| Periodicidade | mensal; o arquivo do ano corrente cresce a cada mês (a fonte não declara periodicidade formal) |
| Cobertura | 1997-01 a em-curso |
| Unidade (uma linha) | importação de uma posição SH4, num mês, para um país, por município e UF da empresa declarante (linha agregada) |
| Granularidade | espacial: município e UF do domicílio fiscal da empresa; temporal: mês |
| Formato bruto | CSV `EXP_AAAA_MUN.csv` / `IMP_AAAA_MUN.csv` (um por ano), separador ponto e vírgula, cabeçalho na primeira linha, campos de código entre aspas e medidas sem aspas, terminador CRLF; os arquivos conferidos são ASCII e o fetcher os lê como latin-1 |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `mes`, `codigo_sh4`, `codigo_pais`, `sigla_uf`, `codigo_municipio_ibge` |
| Colunas | 8 |
| Unidades de medida | `peso_liquido_kg`: quilograma líquido (kg); `valor_fob_usd`: US$ FOB (valor em dólar) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 2.5.2 |

## Origem e coleta

- O fetcher baixa um CSV por ano e direção da base de dados bruta do MDIC (`https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/mun/EXP_AAAA_MUN.csv`). No bruto, o arquivo recebe um sufixo de data, `imp-mun_AAAA@AAAAMMDD.csv`, e um arquivo `.manifest.json` ao lado. O sufixo registra a data de última modificação informada pelo servidor; quando o servidor publica uma versão nova do mesmo ano, as duas ficam no bruto e o lake converte a mais recente.
- O fetcher confere a primeira linha útil de cada CSV e descarta respostas que não são dados (a fonte devolve `206` com código PHP para arquivo inexistente). Os arquivos únicos (`*_COMPLETA.zip`), que o MDIC deixou de oferecer em 2025, a calendarização (`dados_calendario.xlsx`) e as correlações das classificações antigas não são baixados.
- Versões no bruto conferidas em 2026-11-09: um arquivo por ano, de 1997 a 2026 (conferido pela listagem do bruto).

## Conteúdo

- Uma linha por mês, SH4, país, UF e município da empresa declarante. A chave da fonte é única nas amostras convertidas (zero duplicatas em 1997, 2010 e 2026).
- Cobertura anunciada pela fonte: 1997 a 2026. Cobertura no bruto: 30 arquivos anuais, 1997 a 2026 (conferido em 2026-11-09). O arquivo de 2026 coletado em 2026-10-06 traz os meses 01 a 09.
- Conferência por amostra (1997, 2010 e 2026): o número de linhas e as somas de `valor_fob_usd` e `peso_liquido_kg` são iguais às do arquivo de totais para validação; todos os `codigo_municipio_ibge` das amostras existem em `uf_mun`.
- Os totais anuais de `valor_fob_usd` e `peso_liquido_kg` coincidem com os do dataset `imp` nos anos conferidos (pelos totais de validação de 1997, 2005, 2010, 2015, 2020, 2024 e 2025).
- Há municípios com `sigla_uf` `ND` (não declarada): 12 linhas em 1997, 12 em 2010 e 276 em 2026 (conferido nas amostras).

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `CO_ANO` | inteiro | Ano de referência do registro. É igual ao ano da partição `ano` (que vem do nome do arquivo), por isso a coluna não é gravada no Parquet. | — | — |
| `mes` | `CO_MES` | inteiro | Mês de referência do registro (1 a 12); a fonte publica com dois dígitos (`01`). | — | — |
| `codigo_sh4` | `SH4` | texto | Posição do Sistema Harmonizado (SH4) da mercadoria, com 4 dígitos e zeros à esquerda; liga à tabela auxiliar `sh`. | — | — |
| `codigo_pais` | `CO_PAIS` | texto | Código do país de origem da mercadoria, com 3 dígitos e zeros à esquerda; liga à tabela auxiliar `pais`. | — | — |
| `sigla_uf` | `SG_UF_MUN` | texto | Sigla da UF da empresa declarante (domicílio fiscal); `ND` = não declarada. | — | — |
| `codigo_municipio_ibge` | `CO_MUN` | texto | Código do município da empresa declarante (domicílio fiscal), com 7 dígitos; é o `codigo_municipio_ibge` da tabela auxiliar `uf_mun`. | — | — |
| `peso_liquido_kg` | `KG_LIQUIDO` | inteiro | Peso líquido da mercadoria, em quilogramas inteiros (a fonte publica sem casas decimais). | kg | — |
| `valor_fob_usd` | `VL_FOB` | inteiro | Valor FOB da operação, em dólares dos Estados Unidos inteiros (a fonte publica sem casas decimais). | US$ | — |

## No lake

- Dataset `comex/imp-mun`, particionado por `ano` (inteiro); um Parquet por ano (`imp-mun_AAAA.parquet`).
- Os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/imp-mun.columns.toml`), que guarda o nome de cada coluna no CSV (`nome_na_fonte`). A conversão lê o CSV com o DuckDB em latin-1, separador `;`, e grava o Parquet **tipado**: códigos como texto, com os zeros à esquerda (`codigo_sh4`, `codigo_pais` e `codigo_municipio_ibge`), `mes` como `int32` e as medidas (`peso_liquido_kg`, `valor_fob_usd`) como `int64`, porque a fonte só publica números inteiros (conferido em todos os arquivos, sem nenhum valor fracionário).
- Nenhuma linha é descartada: a contagem do lake é a do bruto menos o cabeçalho, em todas as amostras.

## Cuidados de uso

- **Município da empresa, não da mercadoria.** A fonte descreve `CO_MUN` como município da empresa declarante. O valor de uma exportação feita por uma trading sediada em São Paulo aparece em São Paulo, mesmo que a mercadoria venha de outro estado.
- **Medidas inteiras.** As medidas são `int64` (a fonte publica em US$ e kg inteiros): somam direto, sem `CAST`. A soma de um ano não cabe em `int32`.
- **Não some com `imp`.** O total anual de `imp-mun` é o mesmo de `imp`, só aberto de outra forma.
- **Sem quantidade estatística.** O arquivo municipal não tem `quantidade_estatistica`, NCM nem via; só SH4 e peso líquido.
- **Ano corrente parcial.** O arquivo de 2026 vai até o último mês divulgado (09 na coleta de 2026-10-06).
- **Valor FOB em US$ sem ajuste de inflação.**

## Exemplos

As cinco UFs de domicílio fiscal com maior valor importado em 2025 (US$ bilhões):

```python
import polars as pl

df = pl.scan_parquet("lake/comex/imp-mun/**/*.parquet", hive_partitioning=True)
top = (
    df.filter(pl.col("ano") == 2025)
    .group_by("sigla_uf")
    .agg((pl.col("valor_fob_usd").sum() / 1e9).alias("bi_usd"))
    .sort("bi_usd", descending=True)
    .head(5)
    .collect()
)
```

## Referências

- Estatísticas de Comércio Exterior em Dados Abertos (MDIC): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Aviso sobre o arquivo único (Informativo SECEX 029/2025): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/informativos/informativo-2025-029
- Comex Stat: https://comexstat.mdic.gov.br/
