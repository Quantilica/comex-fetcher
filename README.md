# comex-fetcher

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square) ![Python](https://img.shields.io/badge/python-3.12+-blue.svg?style=flat-square)

Coletor de dados de comércio exterior brasileiro publicados pelo [Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC)][1] e pelo Portal Único Siscomex. Suporta exportações, importações, dados municipais, série histórica NBM, tabelas auxiliares de códigos, tabelas REPETRO, totais para validação e NCM vigente, além de conversão para Hive Parquet lake.

> **Documentação Completa:** Consulte [https://docs.quantilica.com](https://docs.quantilica.com) para obter a documentação completa, guias de uso e referência da API.

> Este pacote foi anteriormente distribuído como `comexdown`. Veja o [guia de migração](#migração-de-comexdown) abaixo.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install comex

# Com suporte à conversão para o lake (extra analysis)
quantilica install comex --extra analysis

# Como dependência em um projeto uv
uv add comex-fetcher --index https://index.quantilica.com/simple/
uv add 'comex-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+

## Uso Rápido

```bash
# Listar grupos e datasets disponíveis no catálogo
quantilica comex list

# Baixar exportações, importações e tabelas auxiliares
quantilica comex sync trade-exp trade-imp auxiliary -o ./dados

# Converter arquivos brutos para o lake Hive (requer extra analysis)
quantilica comex convert -i ./dados --lake ./lake
```

## CLI

A CLI é exposta como subcomando `quantilica comex` (e também pelo binário `comex-fetcher`, que requer `quantilica-cli` no ambiente).

```text
quantilica comex <comando> [opções]

Comandos:
  sync [GROUPS...]      Sincroniza os grupos informados (padrão: todos).
  check [GROUPS...]     Verifica disponibilidade e frescor dos datasets sem baixar.
  list                  Lista todos os grupos e datasets do catálogo.
  convert               Converte arquivos brutos para o lake Hive em Parquet (requer extra analysis).
  pipeline [GROUPS...]  Executa sync seguido de convert (requer extra analysis).
```

**Grupos disponíveis:** `trade-exp`, `trade-imp`, `trade-exp-mun`, `trade-imp-mun`, `trade-exp-nbm`, `trade-imp-nbm`, `auxiliary`, `repetro`, `validation`, `other`.
**Aliases:** `trade` (todos os grupos `trade-*`) e `tables` (`auxiliary`, `repetro`, `validation`, `other`).

**Principais opções:**
- `sync`: `-o`/`--output PATH` (padrão `/data/comex`), `--workers INT` (padrão `4`, variável `QUANTILICA_SYNC_WORKERS`), `--dry-run`, `--from-plan PATH`, `--force`, `--verbose`, `--summary-json PATH`.
- `check`: `-o`/`--output PATH` (padrão `/data/comex`), `--workers INT` (padrão `4`), `--json`, `--out PATH`, `--verbose`.
- `convert`: `-i`/`--input PATH` (padrão `/data/comex`), `--lake`/`-o`/`--output PATH` (padrão `QUANTILICA_LAKE_DIR` ou `~/.local/share/quantilica/lake`), `--dataset TEXT`, `--force`, `--verbose`.
- `pipeline`: `-o`/`--output PATH` (padrão `/data/comex`), `--lake`/`--parquet-dir PATH` (padrão `QUANTILICA_LAKE_DIR`), `--workers INT` (padrão `4`), `--dry-run`, `--verbose`, `--summary-json PATH`.

```bash
# Exportações e importações NCM (1997+) e tabelas auxiliares
quantilica comex sync trade-exp trade-imp auxiliary -o ./dados

# Importações no nível municipal
quantilica comex sync trade-imp-mun -o ./dados

# Apenas tabelas (auxiliary, repeto, validation, other)
quantilica comex sync tables -o ./dados

# Verificar atualizações remotas e gerar plano em JSON
quantilica comex check --out plano.json -o ./dados
quantilica comex sync --from-plan plano.json -o ./dados

# Baixar tudo (todos os grupos)
quantilica comex sync -o ./dados

# Converter brutos para o lake Hive
quantilica comex convert -i ./dados --lake ./lake

# Listar grupos e datasets
quantilica comex list
```

## API Python

O pacote expõe módulos públicos para catálogo, URLs, caminhos de armazenamento e conversão para o lake:

```python
import datetime as dt
from pathlib import Path

from comex_fetcher.catalog import GROUP_ALIASES, GROUPS, list_datasets
from comex_fetcher.storage import DataRepository
from comex_fetcher.urls import get_url, table, trade

# Listar entradas do catálogo (todas ou de um grupo/alias específico)
entries = list_datasets("trade-exp")

# Gerar URLs oficiais
url_exp = get_url("exp", year=2023)
url_imp_mun = trade("imp", 2023, mun=True)
url_ncm = table("ncm")

# Resolver caminhos locais no padrão de armazenamento
repo = DataRepository(Path("./dados"))
raw_path = repo.path_for_entry(entries[0], last_modified=dt.date(2024, 3, 15))
```

Para conversão de arquivos brutos ao lake Hive (requer `comex-fetcher[analysis]`):

```python
from pathlib import Path
from comex_fetcher.lake import converter

result = converter.convert(Path("./dados"), Path("./lake"), datasets=["exp"])
print(result.converted, result.skipped, result.errors)
```

## Datasets Disponíveis

| Grupo (CLI) | Descrição | Datasets / Entradas |
| :--- | :--- | :--- |
| `trade-exp`, `trade-imp`, `trade-exp-mun`, `trade-imp-mun` | Transações (NCM, 1997+) | `exp`, `imp`, `exp-mun`, `imp-mun` |
| `trade-exp-nbm`, `trade-imp-nbm` | Histórico (NBM, 1989–1996) | `exp-nbm`, `imp-nbm` |
| `validation` | Validação | `exp-validacao`, `imp-validacao`, `exp-mun-validacao`, `imp-mun-validacao` |
| `repetro` | REPETRO | `exp-repetro`, `imp-repetro` |
| `auxiliary` | Tabelas auxiliares (20 CSVs) | `ncm`, `sh`, `cuci`, `cgce`, `isic`, `siit`, `fat_agreg`, `unidade`, `ppi`, `ppe`, `grupo`, `pais`, `pais_bloco`, `uf`, `uf_mun`, `via`, `urf`, `isic_cuci`, `nbm`, `nbm_ncm` |
| `other` | Outras tabelas | `ncm-vigente`, `tabelas-auxiliares` |

### Parquet tipado e contrato de colunas

O Parquet do lake é **tipado** e tem nomes descritivos em português (`CO_NCM` → `codigo_ncm`, `CO_PAIS` → `codigo_pais`, `SG_UF_NCM` → `sigla_uf`, `KG_LIQUIDO` → `peso_liquido_kg`, `VL_FOB` → `valor_fob_usd`). Códigos (NCM, SH4, país, município, URF, via) ficam como texto, com os zeros à esquerda; `CO_MES` vira `mes` (`int32`); as medidas dos dados de comércio viram `int64` (a fonte só publica inteiros: dólares e quilogramas); `CO_ANO` é a partição `ano` e não é gravada no arquivo. Na REPETRO as medidas são `float64` (a planilha de exportação traz casas decimais).

Cada dataset tem um contrato de colunas, um arquivo `contratos/<dataset_id>.columns.toml` empacotado com o fetcher. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, o nome na fonte, o tipo, o formato da data, as sentinelas que viram nulo e a descrição e a unidade que alimentam a documentação. O conversor o lê por `comex_fetcher.lake.contrato(dataset_id)`; o rodapé do arquivo registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão (`quantilica.cast_nulls`).

- Uma coluna nova no arquivo da fonte **faz a conversão do arquivo falhar**, com o nome da coluna na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- Um valor que não converte para o tipo derruba o arquivo quando passa de 0,1% das linhas; abaixo disso vira nulo e é contado no rodapé.
- `auxiliary-tables` tem um contrato só para as 20 tabelas e as abas do XLSX: cada Parquet grava só as colunas da própria tabela; as outras do contrato ficam em `quantilica.missing_columns` no rodapé, sem coluna nula.
- Nas colunas de texto de `auxiliary-tables` (e na descrição de `ncm-vigente`) o contrato declara `limpeza = "aparar"`: os espaços das pontas, como o preenchimento de largura fixa de `sigla_unidade_estatistica` (`KGL  `), não vão para o lake.
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos, sem `--force`.

## Documentação dos dados

O que cada dataset contém, de onde vem, como chega ao lake e os cuidados de uso: [docs/README.md](docs/README.md).

## Migração de comexdown

Se você usava o pacote `comexdown`, remova-o e instale o `comex-fetcher`:

```bash
pip uninstall comexdown
quantilica install comex
# ou como dependência em um projeto uv:
uv add comex-fetcher --index https://index.quantilica.com/simple/
```

O pacote deixou de expor funções de download direto no módulo raiz (`get_year`, `get_table`, `download_all`) e passou a operar pela CLI `quantilica comex` (ou `comex-fetcher`) e pelos módulos `comex_fetcher.catalog`, `comex_fetcher.urls`, `comex_fetcher.storage` e `comex_fetcher.lake`:

```bash
# Antes (comexdown): comexdown.get_year(data_dir, year=2023)
# Agora (CLI com download idempotente):
quantilica comex sync trade-exp trade-imp -o ./dados
```

## Desenvolvimento

```bash
git clone https://github.com/Quantilica/comex-fetcher.git
cd comex-fetcher
uv sync --dev
uv run pytest
```

## Licença

MIT — veja [LICENSE](LICENSE).

[1]: https://www.gov.br/produtividade-e-comercio-exterior/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
