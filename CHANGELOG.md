# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [3.0.2] - 2027-01-02

### Corrigido

- **Tabela `ncm` com linhas falsas.** Um nome com quebra de linha dentro das aspas virava duas ou três linhas no lake, com pedaços de texto na coluna do código (7 linhas a mais em `ncm@20261204.csv`: 13.755 em vez de 13.748). O conserto de aspas agora une a continuação ao registro quando, com ela, as aspas fecham e o número de campos é o do cabeçalho; uma aspa que nunca fecha continua sem engolir as linhas seguintes.

### Alterado

- `auxiliary-tables` passa a declarar revisão do conversor (1): a próxima conversão refaz essas tabelas, sem `--force`. Os outros datasets não são reconvertidos.

## [3.0.1] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; o `ConvertResult` local dá lugar ao de `quantilica.analytics.lake`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos. Os pisos sobem para `quantilica-core>=0.45.0` e `quantilica-analytics>=0.25.0`.

## [3.0.0] - 2026-12-23

### Adicionado

- **Contrato de colunas por dataset** (`src/comex_fetcher/contratos/<dataset_id>.columns.toml`, empacotado com o fetcher e lido por `comex_fetcher.lake.contrato()`): nomes descritivos em português, nome na fonte, tipo, formato, sentinelas, descrição e unidade de cada coluna dos 10 datasets. A tabela Variáveis e os esquemas de referência das páginas em `docs/datasets/` passam a derivar dele.
- Teste da saída do `convert` sem o extra `analysis` e do catálogo (`GROUPS` e `list_datasets`, sem rede).

### Alterado

- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado e os nomes das colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2). Prefixos crípticos viram nomes por extenso: `co_ncm` → `codigo_ncm`, `co_pais` → `codigo_pais`, `co_unid` → `codigo_unidade_estatistica`, `co_via` → `codigo_via`, `co_urf` → `codigo_urf`, `sg_uf_ncm`, `sg_uf_mun` e `sg_uf` → `sigla_uf`, `sh4` → `codigo_sh4`, `co_nbm` → `codigo_nbm`, `co_mun` → `codigo_municipio_ibge`, `co_mes` → `mes`, `qt_estat` → `quantidade_estatistica`, `kg_liquido` → `peso_liquido_kg`, `vl_fob` → `valor_fob_usd`, `vl_frete` → `valor_frete_usd`, `vl_seguro` → `valor_seguro_usd`. Em `validacao`, `arquivo` → `nome_arquivo`, `numero_linhas` → `quantidade_linhas` e as somas ganham o prefixo `soma_`. Em `auxiliary-tables`, `co_*` → `codigo_*`, `no_*` → `nome_*` (`_ing` → `_ingles`, `_esp` → `_espanhol`, `_por` sai) e `sg_*` → `sigla_*`. Em `ncm-vigente`, `codigo` → `codigo_formatado`, `descricao` → `descricao_ncm`, `data_inicio` e `data_fim` → `data_inicio_vigencia` e `data_fim_vigencia`, `vigente_em` → `descricao_vigencia`, `ato` → `descricao_ato`, `nivel_digitos` → `quantidade_digitos`.
- Os tipos deixam de ser todos texto: `mes` é `int32`; `peso_liquido_kg`, `valor_fob_usd`, `quantidade_estatistica`, `valor_frete_usd`, `valor_seguro_usd` e os totais de `validacao` são `int64` (a fonte só publica inteiros); em `repetro`, as medidas são `float64` e `ano` e `mes` são `int32` (antes `int64` e, nas medidas, `int64` ou `double` por arquivo); códigos continuam texto. A coluna `co_ano` dos dados de comércio, igual à partição `ano`, deixa de ser gravada. O mapa completo de nomes, antigo para novo, está em `docs/datasets/<dataset>.md` (tabela Variáveis, colunas *Coluna no lake* e *Na fonte*). **Para quem atualiza:** um lake gerado por versões anteriores precisa ser reconstruído (`convert --force` não basta: misturaria colunas antigas e novas); apague os Parquet do dataset no lake e rode `quantilica comex convert -i <diretório do bruto> --lake <diretório do lake>`. Consultas, visões e tabelas derivadas sobre as colunas e os tipos antigos precisam ser migradas.
- `auxiliary-tables` e `ncm-vigente` (`descricao_ncm`): as colunas de texto passam a ser aparadas (`limpeza = "aparar"` no contrato; o motor tira os espaços das duas pontas, e texto só de espaços vira nulo). Os espaços de largura fixa da fonte (`KGL  ` em `sigla_unidade_estatistica`) e os espaços sobrando nas pontas de nomes e códigos deixam de ir para o lake. `contract_version` desses dois contratos sobe para 3, o que reconverte as tabelas sem `--force`.
- Uma coluna do arquivo da fonte que o contrato não declara faz a conversão do arquivo falhar, com o nome da coluna na mensagem; antes ela era gravada como texto. O cabeçalho `SG_UF_NBM` das séries NBM é aceito como sinônimo de `SG_UF`.
- `auxiliary-tables` tem um contrato só para as 20 tabelas e as abas do XLSX: cada Parquet grava só as colunas da própria tabela; as outras do contrato ficam em `quantilica.missing_columns` no rodapé, sem coluna nula (o `quantilica-analytics` 0.24.0 deixou de gravar a coluna ausente do arquivo de origem como nula). O mesmo vale para `validacao`: os totais de frete e seguro, que só a importação por NCM traz, não são gravados nas outras tabelas.
- XLSX e JSON são lidos como texto e os tipos vêm do contrato: saem `_retype_sheet` e a lista `CODE_COLUMNS` (que convertia por aba o que cabia em inteiro ou decimal).
- A mensagem de erro de conversão de um arquivo passa a ter o texto completo do erro do motor, em uma linha, para que a coluna que falhou apareça.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`); os pisos são `quantilica-analytics>=0.24.0` e `quantilica-core>=0.38.0`.

## [2.8.2] - 2026-12-04

### Corrigido

- `lake`: `canonical_raw_rel` normaliza também as tabelas auxiliares com o nome do servidor. Na pasta `auxiliary-tables` (ou num alias dela), `NCM.csv`, `NCM_SH.csv`, `NCM_CUCI.csv`, `PAIS_BLOCO.csv` e os demais nomes de `AUX_TABLES` (sem diferenciar maiúsculas) viram a chave do fetcher (`ncm`, `sh`, `cuci`, `pais_bloco`), a mesma de `ncm@AAAAMMDD.csv`: `select_current` escolhe a versão carimbada e o arquivo sem carimbo só é convertido quando está sozinho. Antes, `NCM.csv` e `ncm@AAAAMMDD.csv` do mesmo conteúdo davam dois Parquets (`NCM` e `ncm`). Um arquivo sozinho com o nome do servidor passa a gravar a saída como `<id>.parquet` (`ncm.parquet`, não `NCM.parquet`).
- `lake`: ao converter uma tabela auxiliar, o Parquet que a versão anterior gravou com a chave do nome do servidor (`PAIS.parquet`) é removido quando a saída `<id>.parquet` está em dia, para a pasta não ficar com `PAIS.parquet` e `pais.parquet`. Só sai o Parquet de outra chave, do mesmo source e dataset, cujo `quantilica.origin_file` é o nome do servidor da mesma tabela (sem diferenciar maiúsculas); qualquer outro fica. A remoção roda sob o `dataset_lock` e cada arquivo apagado entra em `ConvertResult.warnings` (campo novo). `aux_table_id` passa a olhar a pasta imediata e, se ela não é de nenhum dataset, a de cima, como `resolve_dataset`.

## [2.8.1] - 2026-12-01

### Alterado

- **Conversão para o lake mais rápida.** O build abre uma única conexão DuckDB por dataset (`LakeWriter.session()` do `quantilica-analytics` 0.16.0), em vez de uma por arquivo, aba ou membro de ZIP. Os arquivos são processados dataset a dataset (dentro de cada um, na ordem de antes) e a conexão fecha quando o dataset muda. O resultado no lake é o mesmo; a economia é de 10 a 35 ms por gravação. O piso de `quantilica-analytics` sobe para 0.16.0.

## [2.8.0] - 2026-11-28

### Corrigido

- `catalog`: o ano do comércio (NCM, `EXP_<ano>.csv`/`IMP_<ano>.csv` e as versões municipais) deixa de ser fixado na importação do módulo: é calculado a cada `list_datasets` (parâmetro `today`, só para testes). `GROUPS` guarda só o nome de cada grupo; as entradas saem de `list_datasets`.
- `catalog`: em janeiro o arquivo do ano novo ainda não existe (404, ou o "soft-206" do servidor), e o `sync` saía 3 todo dia até o MDIC publicar o primeiro mês. As entradas do ano corrente (NCM e municipal; as tabelas e a série NBM, fechadas, nunca) levam `pending_publication` por 60 dias desde 1º de janeiro (`PENDING_GRACE_DAYS`, estimativa: a divulgação de janeiro sai no começo de fevereiro). Nesse período, o `sync` do host conta o arquivo ausente como "ainda não publicado" (pulado, sem erro; no `check`, motivo `pending-publication`). Passada a folga, o arquivo ausente volta a ser erro.
- `sync`: o soft-206 (206 com código PHP no lugar de um arquivo inexistente) é o 404 do servidor. Passa a levantar `ServerFileMissingError` (subclasse de `CorruptPayloadError`, mesma família do erro de hoje, com a mensagem acrescida de "soft-206"), e só para entrada marcada com `pending_publication` o `ComexFetcherApp.download_entry` o converte em 404. Para as demais entradas, nada muda: segue erro do arquivo. Só a abertura `<?php` (sem diferenciar maiúsculas) conta como "arquivo inexistente": HTML, `<?xml` de uma página XHTML de manutenção ou WAF nunca são convertidos e seguem erro.

### Alterado

- Requer `quantilica-cli>=0.30.0` como host (reconhece `pending_publication`).

## [2.7.2] - 2026-11-27

### Corrigido

- `lake`: brutos salvos com o nome do servidor (`EXP_1997.csv`, `IMP_2024_MUN.csv`, `EXP_1989_NBM.csv`, sem carimbo `@AAAAMMDD`) contam como a versão mais antiga da chave do fetcher (`exp_1997`, `imp-mun_2024`, `exp-nbm_1989`). Antes, `select_current` os tratava como outro arquivo: ao lado da versão carimbada, a partição recebia dois Parquets com as mesmas linhas (`exp/ano=1997/EXP_1997.parquet` e `exp_1997.parquet`). Agora só a versão carimbada é convertida, e o nome do servidor só entra quando está sozinho.
- `lake`: o ano é lido também de `EXP_2024_MUN.csv` e `IMP_1989_NBM.csv`. O `\b` do padrão não separa dígito de `_`, e esses nomes davam "não foi possível inferir ano da partição".
- `lake`: bruto com nome do servidor que não combina com a pasta (`exp-mun/EXP_1989_NBM.csv`) é ignorado com aviso, em vez de gravar linhas NBM no dataset municipal.

## [2.7.1] - 2026-11-19

### Adicionado

- Testes: identidade do registro conferida.

### Alterado

- Piso de `quantilica-analytics` do extra `analysis` sobe para 0.15.0 (`origin_outputs`, `LakeWriter.origin_complete`).
- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

### Corrigido

- `lake`: o build sem mudança não lê mais o bruto. CSV e JSON (`ncm-vigente`) conferem `is_current` (sha256 do sidecar e rodapé do Parquet) antes de `check_file`. XLSX e ZIP declaram, em cada Parquet, a lista de todas as saídas do arquivo (`origin_outputs`: uma por aba, por CSV e por aba de XLSX de membro, listadas antes da primeira gravação) e só são pulados, sem abrir a planilha nem o ZIP, quando todas existem com o sha256 atual (`origin_complete`); antes, todo membro era extraído para um temporário antes de decidir. Uma conversão interrompida, um membro ou aba que falha e o erro "membros não tabulares ignorados" (declarado com ids `!erro/<membro>`, que nunca coincidem com a chave de uma saída real, mesmo com `a.csv` e `a.txt` no mesmo ZIP) deixam a declaração incompleta de propósito, e o arquivo é reaberto e o erro contado a cada build, como antes. Lake gravado sem a declaração reconverte uma vez e depois pula. As contagens de `converted`/`skipped`, `force` e o bruto novo ou alterado seguem como antes.
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.

## [2.7.0] - 2026-11-14

### Adicionado
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.

### Alterado
- Requer `quantilica-core>=0.19.0` (e `quantilica-cli>=0.17.0` como host).

## [2.6.0] - 2026-11-10

### Corrigido
- Tabelas auxiliares (`auxiliary-tables`): os CSV passam a ser lidos com o dialeto fixo da fonte (campos entre aspas duplas, aspa no texto escrita `""`). Antes o DuckDB deduzia o dialeto e errava: na tabela `sh` as aspas ficavam literais e os textos com `;` (por exemplo `Lives animals; Animal products`) eram divididos, de modo que 4.918 das 6.620 linhas ganhavam valores nas colunas espúrias `column16` a `column36`; agora `sh` sai com as 16 colunas do cabeçalho e 6.620 linhas. Também deixam de sair com `""` literal os textos de `cgce`, `ppe` e `ppi`, e os nomes de `uf_mun` voltam a ter o apóstrofo (`LAGOA D'ANTA`, antes `LAGOA DANTA`). O dialeto vale para todos os CSV do Comex; em amostras de `exp`, `imp`, `exp-mun`, `exp-nbm` e `validacao` o resultado é idêntico.
- Tabelas auxiliares: os códigos das abas da planilha (`co_cgce_n1` a `n3`, `co_cuci_sub`, `co_cuci_divisao`, `co_cuci_sec`, `co_cuci_grupo`, `co_isic_grupo`, `co_isic_divisao`, `co_isic_secao`, `co_siit`, `co_pais_ison3`, `co_pais_isoa3`, `co_bloco`, `co_mun_geo`, `co_ncm_secrom`, `co_exp_set`, `co_exp_subset`) passam a ser texto, como nos CSV; antes viravam inteiro nas abas e a mesma coluna tinha dois tipos no dataset.

**Como reconverter `auxiliary-tables`.** O nome dos Parquets e as partições não mudam (o dataset não tem partição), mas o conteúdo mudou e o bruto continua o mesmo, então uma conversão comum pularia os arquivos como já convertidos. Apague antes a pasta `comex/auxiliary-tables/` do lake e converta de novo o dataset `auxiliary-tables`. Os outros datasets não precisam ser refeitos.

### Adicionado
- Documentação dos dados em `docs/`, conforme a norma de documentação dos dados: página da fonte, página de cada um dos dez datasets com dicionário de todas as variáveis e esquema de referência do lake. Um teste a verifica.

## [2.5.2] - 2026-11-05

### Corrigido
- `convert` sem o extra `analysis` falha com a instrução de instalação (`quantilica install comex --extra analysis`) em vez de um erro de import genérico, e o `sync` passa a ter diretório de saída padrão fixo.
- O extra `analysis` passa a instalar o `fastexcel`, de que o Polars precisa para ler as planilhas `.xlsx` (Repetro e tabelas auxiliares); sem ele a conversão desses arquivos falhava com `required package 'fastexcel' not found`.

## [2.5.1] - 2026-11-04

### Corrigido
- A conversão de CSV com aspas irregulares (campo que abre `"` e não fecha, ou aspa no meio do texto, como em `ncm@20261006.csv`) não falha mais: o arquivo é reescrito com as aspas reparadas, uma linha continua sendo um registro e nenhuma é perdida.

## [2.5.0] - 2026-11-04

### Adicionado
- Dataset `ncm-vigente` (tabela NCM do Siscomex, 15.157 linhas) no Lake.
- A conversão lê arquivos `.zip` e todas as abas de planilhas XLSX (antes só a primeira).

### Corrigido
- O `sync` descarta a resposta `206` com código PHP que o servidor devolve para arquivo inexistente, em vez de gravá-la como dado.

## [2.4.0] - 2026-11-04

### Corrigido
- Política de frescor volta a F1 (`HEAD_OR_MANIFEST`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.

### Alterado
- Exige `quantilica-core>=0.16.0`.

## [2.3.3] - 2026-10-29

### Corrigido

- Os downloads passam a usar `https://balanca.mdic.gov.br/balanca/bd/`, o novo
  endereço do Comex Stat. O anterior (`balanca.economia.gov.br`) deixou de
  responder e todo `sync` falhava. Os caminhos dos arquivos não mudaram.
- Atenção: o servidor novo responde `206` com código PHP, e não `404`, quando o
  arquivo pedido não existe (ano fora da faixa ou ainda não publicado). Valide
  o conteúdo do arquivo, não só o status.

## [2.3.2] - 2026-10-20

### Alterado

- `cli.py` protege o import do plugin; sem o host a CLI standalone sai com
  código 1 e orienta `quantilica install <fonte>`.
- `pyproject.toml`: removidos os `per-file-ignores` de B008 para `cli.py`/
  `plugin.py` (obsoletos; `ruff check` continua limpo).

## [2.3.1] - 2026-08-31
### Corrigido
- Quitação de dívida de lint (E501) em docstrings; nenhum comportamento alterado.

## [2.3.0] - 2026-08-07
### Alterado
- Refatoração arquitetural: Remoção de dependências (`quantilica-cli` e `quantilica-catalog`) e limpeza de imports. Os fetchers agora são pacotes de extração puros, dependendo estritamente do `quantilica-core`.

## [2.1.0] - 2026-07-30

### Adicionado

- Novas opções no comando `sync` do CLI e plugin Typer: `--repetro`, `--validation` e `--other-tables` para permitir baixar dados do REPETRO, totais para validação e tabelas auxiliares em Excel.

### Alterado

- Atualizado `pyproject.toml` para o padrão PEP 639 de licenças, utilizando `license = "MIT"` e especificando a dependência do `hatchling>=1.27`.

## [2.0.0] - 2026-05-19

Primeira entrada em formato Keep a Changelog. O pacote foi renomeado de
`comexdown` para `comex-fetcher` e integrado ao ecossistema Quantilica.

### Alterado

- Renomeado de `comexdown` para `comex-fetcher` (ver guia de migração no README).

### Adicionado

- CLI standalone (`comex-fetcher`, argparse) e plugin Typer para o `quantilica-cli`
  (`quantilica comex`), com o comando `sync`.
- Manifestos de proveniência (`DownloadManifest`) via `quantilica-core`.
- Download de exportações, importações, dados municipais, série histórica NBM e
  tabelas auxiliares de códigos (NCM, países, UF, via).

**Histórico anterior.**

Versões até a 2.0.0 antecedem a adoção deste changelog e estão registradas nas
tags do repositório: 1.5.2 (2025-12-24), 1.4.1 (2024-03-08), 1.4.0 (2022-07-07),
1.3.3 (2021-04-23), 1.0 (2020-05-25), 0.9 (2020-04-30) — as anteriores à 2.0.0
ainda sob o nome `comexdown`.
