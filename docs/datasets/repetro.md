---
dataset:
  id: repetro
  fonte: comex
  titulo: "REPETRO contabilizado em separado"
  resumo: "Série de exportações fictas e nacionalizações sob o regime REPETRO, destacadas da metodologia principal da balança comercial."
  orgao: "Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX)"
  pagina_oficial: "https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta"
  licenca: "Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas"
  periodicidade: "sem periodicidade declarada; republicada junto com a base (sufixos 20261006 e 20261008 no bruto)"
  cobertura: {inicio: 2001-01, fim: em-curso}
  unidade: "exportação (ou importação) REPETRO de uma NCM, num mês, para um país (linha agregada)"
  granularidade: {espacial: "país", temporal: "mês"}
  formato_bruto: "planilha XLSX (`exp_repetro.xlsx`, `imp_repetro.xlsx`), uma aba (`Sheet 1`) com cabeçalho na primeira linha"
  lake: {estado: convertido, particoes: [], chave: [ano, mes, codigo_ncm, codigo_pais], colunas: 7}
  unidades_de_medida:
    valor_fob_usd: "US$ FOB (a fonte não detalha; coluna de mesmo nome dos dados principais)"
    peso_liquido_kg: "quilograma líquido (kg)"
    quantidade_estatistica: "quantidade estatística (unidade da NCM)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 2.5.2
---

# REPETRO contabilizado em separado

## Resumo

Segundo o MDIC, é a "série histórica dos dados REPETRO que fizeram parte da compilação estatística e foram destacados da metodologia principal, não compondo mais a balança comercial divulgada pela SECEX". Cobre as exportações fictas e as nacionalizações de origem Brasil sob o regime REPETRO, e "não representa o universo total de operações ao amparo do regime".

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `comex/repetro` |
| Órgão | Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX) |
| Página oficial | https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta |
| Licença | Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas |
| Periodicidade | sem periodicidade declarada; republicada junto com a base (sufixos 20261006 e 20261008 no bruto) |
| Cobertura | 2001-01 a em-curso |
| Unidade (uma linha) | exportação (ou importação) REPETRO de uma NCM, num mês, para um país (linha agregada) |
| Granularidade | espacial: país; temporal: mês |
| Formato bruto | planilha XLSX (`exp_repetro.xlsx`, `imp_repetro.xlsx`), uma aba (`Sheet 1`) com cabeçalho na primeira linha |
| Estado no lake | convertido |
| Partições | — |
| Chave | `ano`, `mes`, `codigo_ncm`, `codigo_pais` |
| Colunas | 7 |
| Unidades de medida | `valor_fob_usd`: US$ FOB (a fonte não detalha; coluna de mesmo nome dos dados principais); `peso_liquido_kg`: quilograma líquido (kg); `quantidade_estatistica`: quantidade estatística (unidade da NCM) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 2.5.2 |

## Origem e coleta

- O fetcher baixa duas planilhas de `https://balanca.mdic.gov.br/balanca/bd/repetro/` (`exp_repetro.xlsx`, `imp_repetro.xlsx`). No bruto: `exp-repetro@AAAAMMDD.xlsx` e `imp-repetro@AAAAMMDD.xlsx`, com a data de última modificação do servidor.
- Versões no bruto conferidas em 2026-11-09: `exp-repetro@20261006`, `imp-repetro@20261006` e `imp-repetro@20261008`. A importação de 8 de outubro substitui a de 6 no lake (o lake converte só a versão mais recente).

## Conteúdo

- Exportação: 2.139 linhas, anos 2001 a 2026, sem linhas em 2025; 2026 vai até o mês 7. Importação (versão 20261008): 465 linhas, anos 2018 a 2026; 2024 vai até o mês 8 e 2026 até o mês 9. As linhas são únicas por ano, mês, NCM e país (conferido em 2026-11-10).
- A fonte não declara a cobertura nem o layout desta série; o que está aqui vem das planilhas.
- Não tem `co_unid`, via, URF nem UF, ao contrário de `exp` e `imp`.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `CO_ANO` | inteiro | Ano de referência. | — | — |
| `mes` | `CO_MES` | inteiro | Mês de referência (1 a 12). | — | — |
| `codigo_ncm` | `CO_NCM` | texto | Código da mercadoria na NCM, com 8 dígitos; liga à tabela auxiliar `ncm`. | — | — |
| `codigo_pais` | `CO_PAIS` | texto | Código do país (destino na exportação, origem na importação, por analogia com os dados principais; a fonte não descreve), com 3 dígitos. | — | — |
| `valor_fob_usd` | `VL_FOB` | número | Valor FOB, em dólares (por analogia com os dados principais; a fonte não informa a moeda). Na exportação a planilha traz ruído de ponto flutuante (`39253297.770000003`), por isso a coluna é `float64`. | US$ (não confirmado pela fonte) | — |
| `peso_liquido_kg` | `KG_LIQUIDO` | número | Peso líquido, em quilogramas; na exportação a planilha traz casas decimais. | kg | — |
| `quantidade_estatistica` | `QT_ESTAT` | número | Quantidade estatística, na unidade estatística da NCM (a planilha não traz o código da unidade); na exportação a planilha traz casas decimais. | unidade estatística da NCM | — |

## No lake

- Dataset `comex/repetro`, sem partição; um Parquet por planilha (`exp-repetro__sheet_1.parquet`, `imp-repetro__sheet_1.parquet`), com a aba normalizada no nome. As duas direções ficam no mesmo dataset, **sem coluna que diga se a linha é exportação ou importação**: só o nome do arquivo.
- As células são lidas como texto e o contrato de colunas (`contratos/repetro.columns.toml`) dá os tipos: `ano` e `mes` são `int32`, `codigo_ncm` e `codigo_pais` são texto e as três medidas são `float64` nos dois arquivos, porque a planilha de exportação traz casas decimais e ruído de ponto flutuante (por exemplo `39253297.770000003`); a de importação só traz inteiros.

## Cuidados de uso

- **Não faz parte de `exp`/`imp`.** A série foi destacada da balança; não some com os datasets principais nem os use para fechar totais.
- **Direção só pelo nome do arquivo.** Ao ler `lake/comex/repetro/*.parquet` junto, as linhas de exportação e importação ficam indistinguíveis; leia cada arquivo e marque a direção.
- **Mesmo tipo nos dois arquivos.** As três medidas são `float64` na exportação e na importação (antes eram `double` e `int64`). Elas não são exatas: o ruído de ponto flutuante da planilha não é removido.
- **Não é o universo do regime.** A própria fonte diz que cobre só as exportações fictas e as nacionalizações de origem Brasil.
- **Lacunas.** A exportação não tem linhas em 2025; a importação tem poucas linhas em 2024-2026 (11, 9 e 3).
- **Moeda e unidade não declaradas.** A fonte não documenta as colunas; moeda e unidade foram deduzidas do nome.

## Exemplos

Valor FOB de exportação REPETRO por ano (US$ milhões):

```python
import polars as pl

exp = pl.read_parquet("lake/comex/repetro/exp-repetro__sheet_1.parquet")
por_ano = (
    exp.group_by("ano")
    .agg((pl.col("valor_fob_usd").sum() / 1e6).alias("milhoes_usd"))
    .sort("ano")
)
```

## Referências

- Estatísticas de Comércio Exterior em Dados Abertos (MDIC): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Aviso sobre o arquivo único (Informativo SECEX 029/2025): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/informativos/informativo-2025-029
- Comex Stat: https://comexstat.mdic.gov.br/
