---
dataset:
  id: auxiliary-tables
  fonte: comex
  titulo: "Tabelas auxiliares de códigos e classificações"
  resumo: "Tabelas de correlação de códigos (NCM, SH, CUCI, ISIC, CGCE, países, UF, municípios, via, URF e outras) que descrevem os códigos dos dados de comércio exterior."
  orgao: "Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX)"
  pagina_oficial: "https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta"
  licenca: "Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas"
  periodicidade: "sem periodicidade declarada; as tabelas são republicadas junto com a base (sufixos de 20260806 a 20261006 no bruto)"
  cobertura: {inicio: 1989-01, fim: em-curso}
  unidade: "um código de uma classificação (ou a correlação de uma NCM com as classificações), conforme a tabela"
  granularidade: {espacial: "não se aplica (as tabelas `uf`, `uf_mun`, `pais` descrevem códigos)", temporal: "não se aplica"}
  formato_bruto: "CSV (um por tabela) separado por ponto e vírgula, com campos entre aspas, em latin-1, mais uma planilha `TABELAS_AUXILIARES.xlsx` que reúne as tabelas em abas"
  lake: {estado: convertido, particoes: [], chave: [], colunas: 110}
  unidades_de_medida:
    numero_aba: "ordinal da aba"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 2.5.2
---

# Tabelas auxiliares de códigos e classificações

## Resumo

Um conjunto de tabelas de referência que o MDIC publica ao lado dos dados de comércio exterior para traduzir os códigos: produto (NCM, SH, CUCI, ISIC, CGCE, SIIT, fator agregado, PPE, PPI, grupo), país e bloco, UF e município, via de transporte, URF e unidade estatística, além da NBM e da conversão NBM para NCM. Todas as tabelas estão também reunidas em uma planilha, `TABELAS_AUXILIARES.xlsx`. O dataset do lake guarda cada tabela como um arquivo Parquet, sem partição.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `comex/auxiliary-tables` |
| Órgão | Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), Secretaria de Comércio Exterior (SECEX) |
| Página oficial | https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta |
| Licença | Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0), declarada no rodapé do site do MDIC para todo o conteúdo do site: https://creativecommons.org/licenses/by-nd/3.0/deed.pt_BR . A página dos dados não traz licença própria; a licença impede obras derivadas |
| Periodicidade | sem periodicidade declarada; as tabelas são republicadas junto com a base (sufixos de 20260806 a 20261006 no bruto) |
| Cobertura | 1989-01 a em-curso |
| Unidade (uma linha) | um código de uma classificação (ou a correlação de uma NCM com as classificações), conforme a tabela |
| Granularidade | espacial: não se aplica (as tabelas `uf`, `uf_mun`, `pais` descrevem códigos); temporal: não se aplica |
| Formato bruto | CSV (um por tabela) separado por ponto e vírgula, com campos entre aspas, em latin-1, mais uma planilha `TABELAS_AUXILIARES.xlsx` que reúne as tabelas em abas |
| Estado no lake | convertido |
| Partições | — |
| Chave | — |
| Colunas | 110 |
| Unidades de medida | `codigo_cuci_sub`: código (texto); `codigo_cgce_n3`: código (texto); `codigo_cgce_n2`: código (texto); `codigo_cgce_n1`: código (texto); `codigo_cuci_divisao`: código (texto); `codigo_cuci_secao`: código (texto); `codigo_isic_grupo`: código (texto); `codigo_isic_divisao`: código (texto); `codigo_siit`: código (texto); `codigo_pais_iso_numerico`: código ISO numérico (texto); `codigo_bloco_economico`: código (texto); `codigo_municipio_ibge`: código de município (texto); `numero_da_aba`: ordinal da aba |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 2.5.2 |

## Origem e coleta

- O fetcher baixa cada tabela em CSV de `https://balanca.mdic.gov.br/balanca/bd/tabelas/` e a planilha `TABELAS_AUXILIARES.xlsx`. No bruto, o nome_tabela recebe o sufixo de data de última modificação: `pais@20261006.csv`, `urf@20260806.csv`, `nbm@20190903.csv`, `tabelas-auxiliares@20261006.xlsx`.
- Versões no bruto conferidas em 2026-11-09: 20 CSV mais a planilha. As tabelas `nbm` e `nbm_ncm` têm sufixo 20190903; `urf` e `via`, 20260806; as demais, 20261006.
- O fetcher confere a primeira linha útil dos CSV (descarta o `206` com código PHP que a fonte devolve para arquivo inexistente). Não baixa o calendário nem as correlações das classificações antigas.

## Conteúdo

- Cada arquivo é uma tabela independente. No lake o dataset junta **37 arquivos**: os 20 CSV e as 17 abas da planilha (16 abas de dados e a aba `indice`, que descreve as demais). Contagens de linhas (amostra completa do bruto de 2026-11-09):

| Tabela | O que é | Linhas |
|---|---|---|
| `sh` | Sistema Harmonizado (seções. capítulos SH2. posições SH4 e subposições SH6) | 6.620 |
| `cuci` | CUCI. revisão 4 (item. subgrupo. grupo. divisão. seção) | 2.971 |
| `cgce` | CGCE. grandes categorias econômicas (3 níveis) | 19 |
| `isic` | ISIC. revisão 4 (classe. grupo. divisão. seção) | 420 |
| `siit` | Setores industriais por intensidade tecnológica | 5 |
| `unidade` | Unidades estatísticas da NCM | 15 |
| `fat_agreg` | Fator agregado da NCM. classificação própria da SECEX | 6 |
| `ppi` | Pauta de Produtos Importados. classificação própria da SECEX; a fonte avisa: usar apenas para importação | 475 |
| `ppe` | Pauta de Produtos Exportados. classificação própria da SECEX; a fonte avisa: usar apenas para exportação | 415 |
| `pais` | Países | 281 |
| `pais_bloco` | Blocos de países (usar em conjunto com `pais`) | 324 |
| `uf` | Unidades da federação | 34 |
| `uf_mun` | Municípios (fundamental para os arquivos por município da empresa) | 5.570 |
| `via` | Via (modal) de transporte | 17 |
| `urf` | Unidade da Receita Federal (embarque/despacho) | 281 |
| `isic_cuci` | ISIC seção × CUCI grupo. usada na apresentação coletiva da balança | 13.746 |
| `ncm` | NCM e a correlação com as demais classificações | 13.748 |
| `grupo` | Grupo de produtos. classificação própria da SECEX | 169 |
| `nbm` | NBM. 1989 a 1996 | 13.628 |
| `nbm_ncm` | Conversão NBM para NCM | 13.628 |

- Na planilha, as abas 1 a 9 e 16 são **correlações por NCM**: cada linha é uma NCM com as colunas da classificação (por exemplo `codigo_ncm`, `nome_ncm`, `codigo_cuci_item`, ...), e não a lista da classificação. A aba `indice` lista as 16 abas, o CSV de origem (`arquivo_referencia`) e a chave_cruzamento_tabela.
- Descrições oficiais (aba `indice`): a PPI "deve ser utilizada apenas para importação" e a PPE "apenas para exportação"; a tabela de municípios é indicada como fundamental para uso junto com os arquivos por município da empresa; o CUCI é a revisão 4; a ISIC, a revisão 4.
- As tabelas não têm período próprio. O conteúdo é o da data do sufixo do arquivo.
- Códigos especiais de UF (tabela `uf`, conferido): `EX` Exterior, `CB` Consumo de Bordo, `MN` Mercadoria Nacionalizada, `RE` Reexportação, `ED` Estados Diversos - Café, `ND` Não Declarada, `ZN` Zona Não Declarada.
- Vias de transporte (tabela `via`, conferido): 17 códigos, de `00` (via não declarada) a `15`, mais `99` (via desconhecida).
- Unidades estatísticas (tabela `unidade`, conferido): 15 códigos, `10` quilograma líquido, `11` número (unidade), `12` milheiro, `13` pares, `14` metro, `15` metro quadrado, `16` metro cúbico, `17` litro, `18` mil quilowatt-hora, `19` quilate, `20` dúzia, `21` tonelada métrica líquida, `22` grama líquido, `23` bilhões de unidades internacionais, `24` quilograma bruto.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_cgce_n3` | `CO_CGCE_N3` | texto | Código de CGCE, nível 3. | — | — |
| `nome_cgce_n3` | `NO_CGCE_N3` | texto | Nome de CGCE, nível 3. | — | — |
| `nome_cgce_n3_ingles` | `NO_CGCE_N3_ING` | texto | Nome de CGCE, nível 3 em inglês. | — | — |
| `nome_cgce_n3_espanhol` | `NO_CGCE_N3_ESP` | texto | Nome de CGCE, nível 3 em espanhol. | — | — |
| `codigo_cgce_n2` | `CO_CGCE_N2` | texto | Código de CGCE, nível 2. | — | — |
| `nome_cgce_n2` | `NO_CGCE_N2` | texto | Nome de CGCE, nível 2. | — | — |
| `nome_cgce_n2_ingles` | `NO_CGCE_N2_ING` | texto | Nome de CGCE, nível 2 em inglês. | — | — |
| `nome_cgce_n2_espanhol` | `NO_CGCE_N2_ESP` | texto | Nome de CGCE, nível 2 em espanhol. | — | — |
| `codigo_cgce_n1` | `CO_CGCE_N1` | texto | Código de CGCE, nível 1. | — | — |
| `nome_cgce_n1` | `NO_CGCE_N1` | texto | Nome de CGCE, nível 1. | — | — |
| `nome_cgce_n1_ingles` | `NO_CGCE_N1_ING` | texto | Nome de CGCE, nível 1 em inglês. | — | — |
| `nome_cgce_n1_espanhol` | `NO_CGCE_N1_ESP` | texto | Nome de CGCE, nível 1 em espanhol. | — | — |
| `codigo_cuci_item` | `CO_CUCI_ITEM` | texto | Código de CUCI, item. | — | — |
| `nome_cuci_item` | `NO_CUCI_ITEM` | texto | Nome de CUCI, item. | — | — |
| `codigo_cuci_sub` | `CO_CUCI_SUB` | texto | Código de CUCI, subgrupo (`sub`). | — | — |
| `nome_cuci_sub` | `NO_CUCI_SUB` | texto | Nome de CUCI, subgrupo (`sub`). | — | — |
| `codigo_cuci_grupo` | `CO_CUCI_GRUPO` | texto | Código de CUCI, grupo. | — | — |
| `nome_cuci_grupo` | `NO_CUCI_GRUPO` | texto | Nome de CUCI, grupo. | — | — |
| `codigo_cuci_divisao` | `CO_CUCI_DIVISAO` | texto | Código de CUCI, divisão. | — | — |
| `nome_cuci_divisao` | `NO_CUCI_DIVISAO` | texto | Nome de CUCI, divisão. | — | — |
| `codigo_cuci_secao` | `CO_CUCI_SEC` | texto | Código de CUCI, seção. | — | — |
| `nome_cuci_secao` | `NO_CUCI_SEC` | texto | Nome de CUCI, seção. | — | — |
| `codigo_fator_agregado` | `CO_FAT_AGREG` | texto | Código de fator agregado. | — | — |
| `nome_fator_agregado` | `NO_FAT_AGREG` | texto | Nome de fator agregado. | — | — |
| `nome_grupo_fator_agregado` | `NO_FAT_AGREG_GP` | texto | Nome do grupo do fator agregado (por exemplo `PRODUTOS INDUSTRIALIZADOS` reúne `02` e `03`). | — | — |
| `codigo_subsetor_exportacao` | `CO_EXP_SUBSET` | texto | Código de grupo de produtos SECEX, subconjunto (`subset`). | — | — |
| `nome_subsetor_exportacao` | `NO_EXP_SUBSET_POR` | texto | Nome de grupo de produtos SECEX, subconjunto (`subset`) em português. | — | — |
| `nome_subsetor_exportacao_espanhol` | `NO_EXP_SUBSET_ESP` | texto | Nome de grupo de produtos SECEX, subconjunto (`subset`) em espanhol. | — | — |
| `nome_subsetor_exportacao_ingles` | `NO_EXP_SUBSET_ING` | texto | Nome de grupo de produtos SECEX, subconjunto (`subset`) em inglês. | — | — |
| `codigo_setor_exportacao` | `CO_EXP_SET` | texto | Código de grupo de produtos SECEX, conjunto (`set`). | — | — |
| `nome_setor_exportacao` | `NO_EXP_SET` | texto | Nome de grupo de produtos SECEX, conjunto (`set`). | — | — |
| `nome_setor_exportacao_espanhol` | `NO_EXP_SET_ESP` | texto | Nome de grupo de produtos SECEX, conjunto (`set`) em espanhol. | — | — |
| `nome_setor_exportacao_ingles` | `NO_EXP_SET_ING` | texto | Nome de grupo de produtos SECEX, conjunto (`set`) em inglês. | — | — |
| `codigo_isic_classe` | `CO_ISIC_CLASSE` | texto | Código de ISIC, classe. | — | — |
| `nome_isic_classe` | `NO_ISIC_CLASSE` | texto | Nome de ISIC, classe. | — | — |
| `nome_isic_classe_ingles` | `NO_ISIC_CLASSE_ING` | texto | Nome de ISIC, classe em inglês. | — | — |
| `nome_isic_classe_espanhol` | `NO_ISIC_CLASSE_ESP` | texto | Nome de ISIC, classe em espanhol. | — | — |
| `codigo_isic_grupo` | `CO_ISIC_GRUPO` | texto | Código de ISIC, grupo. | — | — |
| `nome_isic_grupo` | `NO_ISIC_GRUPO` | texto | Nome de ISIC, grupo. | — | — |
| `nome_isic_grupo_ingles` | `NO_ISIC_GRUPO_ING` | texto | Nome de ISIC, grupo em inglês. | — | — |
| `nome_isic_grupo_espanhol` | `NO_ISIC_GRUPO_ESP` | texto | Nome de ISIC, grupo em espanhol. | — | — |
| `codigo_isic_divisao` | `CO_ISIC_DIVISAO` | texto | Código de ISIC, divisão. | — | — |
| `nome_isic_divisao` | `NO_ISIC_DIVISAO` | texto | Nome de ISIC, divisão. | — | — |
| `nome_isic_divisao_ingles` | `NO_ISIC_DIVISAO_ING` | texto | Nome de ISIC, divisão em inglês. | — | — |
| `nome_isic_divisao_espanhol` | `NO_ISIC_DIVISAO_ESP` | texto | Nome de ISIC, divisão em espanhol. | — | — |
| `codigo_isic_secao` | `CO_ISIC_SECAO` | texto | Código de ISIC, seção. | — | — |
| `nome_isic_secao` | `NO_ISIC_SECAO` | texto | Nome de ISIC, seção. | — | — |
| `nome_isic_secao_ingles` | `NO_ISIC_SECAO_ING` | texto | Nome de ISIC, seção em inglês. | — | — |
| `nome_isic_secao_espanhol` | `NO_ISIC_SECAO_ESP` | texto | Nome de ISIC, seção em espanhol. | — | — |
| `codigo_nbm` | `CO_NBM` | texto | Código de NBM. | — | — |
| `nome_nbm` | `NO_NBM` | texto | Nome de NBM. | — | — |
| `codigo_ncm` | `CO_NCM` | texto | Código de NCM. | — | — |
| `codigo_unidade_estatistica` | `CO_UNID` | texto | Código de unidade estatística da NCM. | — | — |
| `codigo_sh6` | `CO_SH6` | texto | Código de Sistema Harmonizado, subposição (SH6). | — | — |
| `codigo_ppe` | `CO_PPE` | texto | Código de Pauta de Produtos Exportados (PPE). | — | — |
| `codigo_ppi` | `CO_PPI` | texto | Código de Pauta de Produtos Importados (PPI). | — | — |
| `codigo_siit` | `CO_SIIT` | texto | Código de SIIT (setores industriais por intensidade tecnológica). | — | — |
| `nome_ncm` | `NO_NCM_POR` | texto | Nome de NCM em português. | — | — |
| `nome_ncm_espanhol` | `NO_NCM_ESP` | texto | Nome de NCM em espanhol. | — | — |
| `nome_ncm_ingles` | `NO_NCM_ING` | texto | Nome de NCM em inglês. | — | — |
| `codigo_pais` | `CO_PAIS` | texto | Código de país. | — | — |
| `codigo_pais_iso_numerico` | `CO_PAIS_ISON3` | texto | Código numérico de país (ISO 3166-1 numérico, pelos valores: `004` Afeganistão). | — | — |
| `codigo_pais_iso_alfa3` | `CO_PAIS_ISOA3` | texto | Código alfabético de 3 letras do país (ISO 3166-1 alfa-3, pelos valores: `AFG` Afeganistão). | — | — |
| `nome_pais` | `NO_PAIS` | texto | Nome de país. | — | — |
| `nome_pais_ingles` | `NO_PAIS_ING` | texto | Nome de país em inglês. | — | — |
| `nome_pais_espanhol` | `NO_PAIS_ESP` | texto | Nome de país em espanhol. | — | — |
| `codigo_bloco_economico` | `CO_BLOCO` | texto | Código de bloco de países. | — | — |
| `nome_bloco_economico` | `NO_BLOCO` | texto | Nome de bloco de países. | — | — |
| `nome_bloco_economico_ingles` | `NO_BLOCO_ING` | texto | Nome de bloco de países em inglês. | — | — |
| `nome_bloco_economico_espanhol` | `NO_BLOCO_ESP` | texto | Nome de bloco de países em espanhol. | — | — |
| `nome_ppe` | `NO_PPE` | texto | Nome de Pauta de Produtos Exportados (PPE). | — | — |
| `nome_ppe_capitalizado` | `NO_PPE_MIN` | texto | Nome em minúsculas e com acentos (`min`) de Pauta de Produtos Exportados (PPE). | — | — |
| `nome_ppe_ingles` | `NO_PPE_ING` | texto | Nome de Pauta de Produtos Exportados (PPE) em inglês. | — | — |
| `nome_ppi` | `NO_PPI` | texto | Nome de Pauta de Produtos Importados (PPI). | — | — |
| `nome_ppi_capitalizado` | `NO_PPI_MIN` | texto | Nome em minúsculas e com acentos (`min`) de Pauta de Produtos Importados (PPI). | — | — |
| `nome_ppi_ingles` | `NO_PPI_ING` | texto | Nome de Pauta de Produtos Importados (PPI) em inglês. | — | — |
| `nome_sh6` | `NO_SH6_POR` | texto | Nome de Sistema Harmonizado, subposição (SH6) em português. | — | — |
| `nome_sh6_espanhol` | `NO_SH6_ESP` | texto | Nome de Sistema Harmonizado, subposição (SH6) em espanhol. | — | — |
| `nome_sh6_ingles` | `NO_SH6_ING` | texto | Nome de Sistema Harmonizado, subposição (SH6) em inglês. | — | — |
| `codigo_sh4` | `CO_SH4` | texto | Código de Sistema Harmonizado, posição (SH4). | — | — |
| `nome_sh4` | `NO_SH4_POR` | texto | Nome de Sistema Harmonizado, posição (SH4) em português. | — | — |
| `nome_sh4_espanhol` | `NO_SH4_ESP` | texto | Nome de Sistema Harmonizado, posição (SH4) em espanhol. | — | — |
| `nome_sh4_ingles` | `NO_SH4_ING` | texto | Nome de Sistema Harmonizado, posição (SH4) em inglês. | — | — |
| `codigo_sh2` | `CO_SH2` | texto | Código de Sistema Harmonizado, capítulo (SH2). | — | — |
| `nome_sh2` | `NO_SH2_POR` | texto | Nome de Sistema Harmonizado, capítulo (SH2) em português. | — | — |
| `nome_sh2_espanhol` | `NO_SH2_ESP` | texto | Nome de Sistema Harmonizado, capítulo (SH2) em espanhol. | — | — |
| `nome_sh2_ingles` | `NO_SH2_ING` | texto | Nome de Sistema Harmonizado, capítulo (SH2) em inglês. | — | — |
| `codigo_secao_sh` | `CO_NCM_SECROM` | texto | Código da seção do Sistema Harmonizado, em numeração romana (`I`, `II`...). | — | — |
| `nome_secao_sh` | `NO_SEC_POR` | texto | Nome de Sistema Harmonizado, seção em português. | — | — |
| `nome_secao_sh_espanhol` | `NO_SEC_ESP` | texto | Nome de Sistema Harmonizado, seção em espanhol. | — | — |
| `nome_secao_sh_ingles` | `NO_SEC_ING` | texto | Nome de Sistema Harmonizado, seção em inglês. | — | — |
| `nome_siit` | `NO_SIIT` | texto | Nome de SIIT (setores industriais por intensidade tecnológica). | — | — |
| `codigo_uf` | `CO_UF` | texto | Código de unidade da federação. | — | — |
| `sigla_uf` | `SG_UF` | texto | Sigla da unidade da federação ou código especial (`EX`, `CB`, `MN`, `RE`, `ED`, `ND`, `ZN`). | — | — |
| `nome_uf` | `NO_UF` | texto | Nome de unidade da federação. | — | — |
| `nome_regiao` | `NO_REGIAO` | texto | Nome da região do Brasil. | — | — |
| `codigo_municipio_ibge` | `CO_MUN_GEO` | texto | Código do município (7 dígitos, o mesmo de `co_mun` dos datasets `*-mun`). | — | — |
| `nome_municipio` | `NO_MUN` | texto | Nome de município. | — | — |
| `nome_municipio_capitalizado` | `NO_MUN_MIN` | texto | Nome em minúsculas e com acentos (`min`) de município. | — | — |
| `codigo_via` | `CO_VIA` | texto | Código de via de transporte. | — | — |
| `nome_via` | `NO_VIA` | texto | Nome de via de transporte. | — | — |
| `codigo_urf` | `CO_URF` | texto | Código de URF (Unidade da Receita Federal). | — | — |
| `nome_urf` | `NO_URF` | texto | Nome de URF (Unidade da Receita Federal). | — | — |
| `nome_unidade_estatistica` | `NO_UNID` | texto | Nome de unidade estatística da NCM. | — | — |
| `sigla_unidade_estatistica` | `SG_UNID` | texto | Sigla da unidade estatística (por exemplo KGL); a fonte a publica preenchida com espaços à direita, que o conversor remove. | — | — |
| `numero_aba` | `Número da aba` / `numero_da_aba` | inteiro | Número da aba do XLSX descrita nesta linha. | posição da aba | — |
| `nome_tabela` | `Nome` | texto | Nome da tabela auxiliar descrita na linha do índice do XLSX. | — | — |
| `descricao_tabela` | `Descrição` / `descricao` | texto | Descrição da tabela dada pela fonte. | — | — |
| `nome_arquivo_referencia` | `Arquivo Referência` / `arquivo_referencia` | texto | Nome do CSV correspondente na fonte. | — | — |
| `chave_cruzamento_tabela` | `Chave de cruzamento` / `chave_de_cruzamento` | texto | Coluna(s) que ligam a tabela aos dados. | — | — |

## No lake

- Dataset `comex/auxiliary-tables`, **sem partição**. Cada tabela vira um Parquet: `<tabela>.parquet` para os CSV e `tabelas-auxiliares__<n>.parquet` para as abas do XLSX (`__1` a `__16` e `__indice`). Não há coluna que diga de qual tabela a linha veio: só o nome_tabela do arquivo.
- Os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/auxiliary-tables.columns.toml`): **um contrato só para as 20 tabelas e as abas do XLSX**, com 110 colunas. Cada Parquet grava só as colunas da sua tabela, na ordem do contrato (por exemplo, `pais.parquet` traz `codigo_pais`, `nome_pais` e quatro outras); as demais do contrato não são gravadas e ficam listadas em `quantilica.missing_columns` no rodapé do arquivo. Todas são texto, menos `numero_aba` (`int32`, só na aba `indice`). Os CSV são lidos pelo DuckDB em latin-1, separador `;`, com o dialeto fixo (campos entre aspas duplas, aspa dentro do texto escrita `""`). Se o DuckDB recusa o arquivo por causa de aspas fora do padrão (erro de leitura ou de detecção do dialeto), o arquivo é copiado com as aspas reparadas linha a linha e lido de novo, sem perder nenhuma linha. As abas do XLSX são lidas pelo Polars como texto e seguem o mesmo contrato, então um código tem o mesmo tipo (texto) nos dois caminhos.
- Os espaços das pontas dos textos são removidos (`limpeza = "aparar"` em todas as colunas de texto do contrato): a fonte preenche `sigla_unidade_estatistica` até a largura da coluna (`KGL  `), e nomes e códigos de algumas tabelas trazem espaço à direita ou à esquerda. Um texto só de espaços vira nulo.
- Até a versão 2.5.2 o dialeto do CSV era deduzido pelo DuckDB, o que corrompia a tabela `sh` e alterava aspas e apóstrofos de outras tabelas (veja Cuidados de uso).

## Cuidados de uso

- **Lake gerado até a versão 2.5.2.** O DuckDB deduzia o dialeto dos CSV e errava em `sh` (aspas literais em 105.906 células e textos com `;`, como `Lives animals; Animal products`, divididos: 4.918 das 6.620 linhas ganhavam valores em colunas espúrias `column16` a `column36`). Também deixava `""` literal nas tabelas `cgce`, `ppe` e `ppi` e apagava o apóstrofo dos nomes em `uf_mun` (`LAGOA D'ANTA` virava `LAGOA DANTA`). O conversor atual fixa o dialeto: `sh` tem as 16 colunas do cabeçalho e 6.620 linhas, sem aspas literais. Se o lake foi gerado antes, reconverta (veja o `CHANGELOG.md`). Linhas da fonte com aspa solta no meio do texto (três em `sh`, por exemplo `oriented strand board" (OSB)`) são reparadas: o texto é preservado, mas a aspa solta pode sair mantida ou descartada. As aspas que restam em `nbm`, `ncm`, `cuci` e outras fazem parte do texto da fonte.
- **Códigos são texto nos CSV e nas abas.** `codigo_pais_iso_numerico` (`004`), `codigo_cgce_n1` a `codigo_cgce_n3`, `codigo_cuci_sub`, `codigo_siit`, `codigo_bloco_economico` e `codigo_municipio_ibge` têm o mesmo tipo (texto) nos dois caminhos. Até a versão 2.5.2 as abas do XLSX os tinham como inteiro (`4`), sem os zeros à esquerda. A coluna `numero_aba` da aba `indice` é a única inteira.
- **Códigos de comércio são texto.** `codigo_ncm` (8 dígitos), `codigo_pais` (3), `codigo_urf` (7), `codigo_via` (2) e `codigo_sh4` (4) mantêm os zeros à esquerda nos CSV e no dataset `ncm-vigente`.
- **Texto com quebra de linha.** Em `ncm`, alguns nomes têm quebra de linha dentro das aspas (NCM `15132911`, `54033110` e `27075010`, por exemplo). O registro é uma linha só no lake, com a quebra dentro do texto. Até a versão 3.0.1 cada continuação virava uma linha falsa, com o texto no lugar do código (7 linhas a mais na tabela de 2026-12-04).
- **Duas tabelas de NCM.** `ncm` (CSV, 13.748 NCM com as classificações) e a aba `tabelas-auxiliares__1` (13.741 linhas) diferem, e `ncm-vigente` (outro dataset) tem 10.516 NCM de 8 dígitos vigentes em 2026-11-05. NCM antigas dos dados de 1997 em diante existem em `ncm` (todas as NCM das amostras de exportação e importação foram encontradas), mas não necessariamente em `ncm-vigente`.
- **PPI só para importação e PPE só para exportação**, segundo a fonte.
- **CUCI com item `I`.** A primeira linha de `cuci` tem `codigo_cuci_item` `I` ("Ouro, monetário"), um código que não é numérico; cuidado ao converter para inteiro.
- **Nomes de URF.** `nome_urf` repete o código (`0510353 - IRF ILHEUS`).
- **Sem versão.** Cada arquivo guarda só a versão mais recente; o lake não registra quando um código passou a existir.

## Exemplos

Nome e região das UF mais exportadoras, juntando o dataset `exp` com a tabela `uf`:

```sql
SELECT u.nome_regiao, u.nome_uf, SUM(e.valor_fob_usd) / 1e9 AS bi_usd
FROM read_parquet('lake/comex/exp/*/*.parquet', hive_partitioning = true) e
JOIN read_parquet('lake/comex/auxiliary-tables/uf.parquet') u ON u.sigla_uf = e.sigla_uf
WHERE e.ano = 2025
GROUP BY ALL ORDER BY bi_usd DESC LIMIT 5;
```

Descrição dos países de destino:

```python
import polars as pl

pais = pl.read_parquet("lake/comex/auxiliary-tables/pais.parquet")
exp = pl.scan_parquet("lake/comex/exp/**/*.parquet", hive_partitioning=True)
top = (
    exp.filter(pl.col("ano") == 2025)
    .group_by("codigo_pais")
    .agg(pl.col("valor_fob_usd").sum().alias("usd"))
    .collect()
    .join(pais.select("codigo_pais", "nome_pais"), on="codigo_pais", how="left")
    .sort("usd", descending=True)
    .head(5)
)
```

## Referências

- Estatísticas de Comércio Exterior em Dados Abertos (MDIC): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Aviso sobre o arquivo único (Informativo SECEX 029/2025): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/informativos/informativo-2025-029
- Comex Stat: https://comexstat.mdic.gov.br/
- Tabelas de Correlações de Códigos e Classificações (seção 5 da página dos dados): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
