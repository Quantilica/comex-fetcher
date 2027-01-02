"""Convert raw COMEX Stat trade data and reference tables into the Hive lake.

The Parquet is typed (``quantilica.schema_version`` 2). Each dataset has a column
contract, packaged as ``contratos/<dataset_id>.columns.toml`` and read by
:func:`contrato`: it names the lake columns, matches them to the raw headers
(``nome_na_fonte``; the match ignores case and accents) and says how each one is
parsed. A raw column the contract does not declare is an error, and so is a value that
does not parse, beyond the contract's tolerance. CSV and XLSX are read as text; the
types come from the contract.

Datasets in the Lake:
- ``exp``, ``imp``, ``exp-mun``, ``imp-mun``, ``exp-nbm``, ``imp-nbm``:
  Trade microdata partitioned by ``ano=<ano>`` (integer).
- ``auxiliary-tables``, ``repetro``, ``validacao``, ``ncm-vigente``:
  Unpartitioned reference tables. XLSX files become one Parquet per sheet (composite
  key ``<arquivo>__<aba>``); ZIPs become one Parquet per CSV/XLSX member.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import tempfile
import zipfile
from collections import deque
from collections.abc import Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import TYPE_CHECKING, Any, TextIO

try:
    import duckdb
    import polars as pl
    import pyarrow.parquet as pq
    from pyarrow import ArrowException
    from quantilica.analytics.lake import (
        META_FILE_KEY,
        ConvertResult,
        LakeError,
        LakeWriter,
        footer_from_metadata,
        output_id,
    )
    from quantilica.analytics.lake_comum import load_packaged_contract, one_line
    from quantilica.analytics.schema import DataContract
    from quantilica.core.lake import (
        SCHEMA_VERSION,
        DatasetDescriptor,
        composite_file_key,
        dataset_lock,
        partition_types_for,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "comex_fetcher.lake requer o extra 'analysis': "
        "uv add 'comex-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from comex_fetcher import __version__
from comex_fetcher.constants import AUX_TABLES
from comex_fetcher.payload import SoftErrorPayloadError, check_file

if TYPE_CHECKING:
    from quantilica.core.lake import Planned

logger = logging.getLogger(__name__)

SOURCE_ID = "comex"

CONTRACTS_PACKAGE = "comex_fetcher"

TRADE_DATASETS = frozenset({"exp", "imp", "exp-mun", "imp-mun", "exp-nbm", "imp-nbm"})
STATIC_DATASETS = frozenset({"auxiliary-tables", "repetro", "validacao", "ncm-vigente"})
ALL_DATASETS = sorted(TRADE_DATASETS | STATIC_DATASETS)

DATASET_ALIASES: dict[str, str] = {
    "exp": "trade_exp_ncm",
    "imp": "trade_imp_ncm",
    "exp-nbm": "trade_exp_nbm",
    "imp-nbm": "trade_imp_nbm",
    "exp-mun": "trade_exp_mun",
    "imp-mun": "trade_imp_mun",
    "auxiliary-tables": "tabelas_auxiliares_ncm_sh",
    "repetro": "repetro",
    "validacao": "totais_validacao",
    "ncm-vigente": "ncm_vigente",
}

REVERSE_ALIASES: dict[str, str] = {
    v.replace("_", "-"): k for k, v in DATASET_ALIASES.items()
}
REVERSE_ALIASES.update({v: k for k, v in DATASET_ALIASES.items()})


def contrato(dataset_id: str) -> DataContract:
    """Return the packaged column contract of ``dataset_id`` (cached).

    The contract is ``contratos/<dataset_id>.columns.toml`` inside the package,
    read through :mod:`importlib.resources` so it also works from a wheel.

    Raises:
        FileNotFoundError: The dataset has no packaged contract.
        ContratoInvalido: The contract breaks the rules of a typed contract.
    """
    return load_packaged_contract(CONTRACTS_PACKAGE, dataset_id)


#: Revisão do que o conversor grava, por dataset: sobe quando a saída muda sem o bruto
#: nem o contrato mudarem. O que foi gravado com revisão menor (ausente vale 0) é
#: reconvertido no build seguinte, sem ``--force``. Dataset fora do mapa não muda.
#:
#: 1: registro de CSV com quebra de linha no texto é uma linha só (tabela ``ncm``).
REVISAO_DO_CONVERSOR: dict[str, int] = {"auxiliary-tables": 1}

#: dialeto fixo dos CSV do Comex: campos entre aspas duplas, aspa dentro do texto
#: escrita ``""``. Sem isso o DuckDB deduz o dialeto e, em arquivos com ``;`` ou
#: aspas no texto (``sh``), deixa as aspas literais e racha as linhas.
CSV_DIALECT: dict[str, str] = {"quote": '"', "escape": '"'}
_TABULAR_MEMBERS = (".csv", ".xlsx")

#: ano no nome do bruto: ``exp_2023@...``, ``EXP_2023.csv`` e também
#: ``EXP_2023_MUN.csv``. O antigo ``\b`` não separa dígito de ``_`` (os dois são
#: ``\w``), e os nomes do servidor com ``_MUN``/``_NBM`` ficavam sem ano.
_YEAR = re.compile(r"[-_](?P<ano>(?:19|20)\d{2})(?=[-_@.]|$)")

#: nome com que o servidor publica os brutos de comércio (``EXP_1997.csv``,
#: ``IMP_2024_MUN.csv``, ``EXP_1989_NBM.csv``), salvo sem carimbo ``@AAAAMMDD``
#: por downloads antigos; o fetcher grava ``exp-mun/exp-mun_2024@AAAAMMDD.csv``.
_SERVER_TRADE_NAME = re.compile(
    r"^(?P<dir>EXP|IMP)_(?P<ano>(?:19|20)\d{2})(?:_(?P<kind>MUN|NBM))?\.csv$",
    re.IGNORECASE,
)

#: nome com que o servidor publica as tabelas auxiliares (``NCM.csv``, ``NCM_SH.csv``,
#: ``PAIS_BLOCO.csv``), em minúsculas, para o id da tabela (``ncm``, ``sh``,
#: ``pais_bloco``): o nome que o fetcher dá ao bruto (``sh@AAAAMMDD.csv``).
_AUX_SERVER_NAMES: dict[str, str] = {
    server.lower(): table_id for table_id, server in AUX_TABLES.items()
}


def _folder_dataset(name: str) -> str | None:
    """Dataset id de um nome de pasta (o id ou um alias dele), ou ``None``."""
    name = name.lower()
    if name in ALL_DATASETS:
        return name
    return REVERSE_ALIASES.get(name)


def resolve_dataset(path: Path) -> str | None:
    """Infer dataset id from parent directory or filename."""
    folder = _folder_dataset(path.parent.name) or _folder_dataset(
        path.parent.parent.name
    )
    if folder:
        return folder
    for ds in ALL_DATASETS:
        if path.name.lower().startswith(ds):
            return ds
    for alias, ds in REVERSE_ALIASES.items():
        if path.name.lower().startswith(alias):
            return ds
    return None


def aux_table_id(rel: str) -> str | None:
    """Id da tabela auxiliar (``ncm``, ``sh``...) de um bruto com o nome do servidor.

    A pasta é a que :func:`resolve_dataset` usa: a imediata ou, se ela não é de nenhum
    dataset, a de cima. ``None`` se essa pasta não é ``auxiliary-tables`` (ou um alias
    dela) ou se o nome não é o de nenhuma tabela do ``AUX_TABLES``.
    """
    parts = rel.split("/")
    name = parts[-1]
    folder = None
    for candidate in reversed(parts[:-1][-2:]):
        folder = _folder_dataset(candidate)
        if folder:
            break
    if folder != "auxiliary-tables":
        return None
    return _AUX_SERVER_NAMES.get(name.lower())


def canonical_raw_rel(rel: str) -> str | None:
    """Chave do bruto ``rel`` (relativo à raiz) para escolher a versão corrente.

    Um bruto com o nome do servidor (``exp-mun/EXP_1997_MUN.csv``) e o mesmo
    bruto gravado pelo fetcher (``exp-mun/exp-mun_1997@20210407.csv``) são o
    mesmo arquivo, mas ``select_current`` agrupa por nome e os trataria como
    dois, e a partição ganharia dois Parquets com as mesmas linhas. Aqui o nome
    do servidor vira ``exp-mun/exp-mun_1997.csv``, a versão sem carimbo (a mais
    antiga) da chave do fetcher: perde para a carimbada e só é convertido
    quando está sozinho. Os demais nomes voltam inalterados.

    O mesmo vale para as tabelas auxiliares: na pasta ``auxiliary-tables`` (ou num
    alias dela), o nome do servidor (``NCM.csv``, ``NCM_SH.csv``, ``PAIS_BLOCO.csv``;
    sem diferenciar maiúsculas) vira ``auxiliary-tables/<id>.csv``, com o id do
    ``AUX_TABLES`` (``ncm``, ``sh``, ``pais_bloco``), a chave de ``ncm@AAAAMMDD.csv``;
    sem isso a tabela ganharia dois Parquets (``NCM`` e ``ncm``) com as mesmas linhas.

    Devolve ``None`` quando o nome do servidor não combina com a pasta
    (``exp-mun/EXP_1989_NBM.csv``, cópia fora do lugar): convertê-lo gravaria
    linhas NBM no dataset municipal.
    """
    parent, _, name = rel.rpartition("/")
    aux_id = aux_table_id(rel)
    if aux_id is not None:
        return f"{parent}/{aux_id}.csv" if parent else f"{aux_id}.csv"
    match = _SERVER_TRADE_NAME.match(name)
    if not match:
        return rel
    kind = (match["kind"] or "").lower()
    dataset = f"{match['dir'].lower()}-{kind}" if kind else match["dir"].lower()
    folder = parent.rsplit("/", 1)[-1].lower()
    folder_dataset = REVERSE_ALIASES.get(folder, folder)
    if folder_dataset in TRADE_DATASETS and folder_dataset != dataset:
        return None
    canonical = f"{dataset}_{match['ano']}.csv"
    return f"{parent}/{canonical}" if parent else canonical


def resolve_year(path: Path) -> int | None:
    """Extract integer 4-digit year from filename or folder."""
    match = _YEAR.search(path.name)
    if match:
        return int(match["ano"])
    if path.parent.name.isdigit() and len(path.parent.name) == 4:
        return int(path.parent.name)
    return None


#: Linhas físicas que um registro com quebra de linha no texto pode ocupar.
_MAX_LINHAS_DO_REGISTRO = 10


def _repair_quotes_line(line: str, sep: str = ";") -> str:
    """O registro com as aspas corrigidas (ver :func:`_read_record`)."""
    return _read_record(line, sep)[0]


def _read_record(line: str, sep: str = ";") -> tuple[str, int, bool]:
    """Corrige as aspas de **um** registro de CSV, sem alterar o número de campos.

    Devolve o registro, quantos campos ele tem e se o último ficou aberto (foi
    fechado aqui).

    Critério: um campo é entre aspas só se começa com ``"``; dentro dele, ``""`` é
    aspa escapada e um ``"`` só fecha o campo quando é seguido do separador ou do
    fim da linha. Qualquer outra ``"`` é texto e vira ``""``; campo que chega ao fim
    da linha sem fechar é fechado. Campo sem aspas no início fica como está.
    """
    out: list[str] = []
    fields, still_open = 1, False
    i, n = 0, len(line)
    while i <= n:
        if i < n and line[i] == '"':
            out.append('"')
            i += 1
            while True:
                if i >= n:  # campo aberto até o fim da linha: fecha
                    out.append('"')
                    still_open = True
                    break
                ch = line[i]
                if ch == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        out.append('""')
                        i += 2
                        continue
                    if i + 1 >= n or line[i + 1] == sep:
                        out.append('"')
                        i += 1
                        break
                    out.append('""')  # aspa no meio do texto
                    i += 1
                    continue
                out.append(ch)
                i += 1
        else:
            j = line.find(sep, i)
            j = n if j < 0 else j
            out.append(line[i:j])
            i = j
        if i < n and line[i] == sep:
            out.append(sep)
            fields += 1
            i += 1
            if i == n:  # separador final: campo vazio
                break
            continue
        break
    return "".join(out), fields, still_open


def _physical_lines(reader: TextIO) -> Iterator[str]:
    """Linhas terminadas em ``\n``; um ``\r`` a mais fica no fim da linha."""
    partial = ""
    for piece in reader:
        partial += piece
        if partial.endswith("\n"):
            yield partial
            partial = ""
    if partial:
        yield partial


def _join_open_record(first: str, following: list[str], width: int) -> int:
    """Quantas linhas de ``following`` continuam o registro aberto em ``first``.

    O texto de um campo pode ter quebra de linha. As linhas seguintes só são unidas
    se, com elas, as aspas fecham e o registro tem exatamente ``width`` campos; uma
    aspa que nunca fecha engoliria registros inteiros e passaria dessa largura. Zero
    quando não há continuação.
    """
    record = first
    for count, line in enumerate(following, 1):
        record += line
        _, fields, still_open = _read_record(record.rstrip("\r\n"))
        if fields > width:
            return 0
        if not still_open:
            return count if fields == width else 0
    return 0


def repair_csv_quotes(
    src: Path, dst: Path, *, encoding: str = "latin-1"
) -> tuple[int, int]:
    """Copia ``src`` para ``dst`` com as aspas de cada registro reparadas.

    Nenhuma linha é descartada. Uma linha física é um registro, salvo quando o texto
    de um campo continua nas linhas seguintes (:func:`_join_open_record`): aí o
    registro é um só e a quebra de linha fica dentro do texto. Devolve quantos
    registros foram alterados e quantas linhas de continuação foram unidas.
    """
    changed = joined = 0
    with (
        open(src, encoding=encoding, newline="") as reader,
        open(dst, "w", encoding=encoding, newline="") as writer,
    ):
        # ``newline=""`` também quebra em ``\r`` sozinho; aqui só ``\n`` separa linhas
        lines = _physical_lines(reader)
        pending: deque[str] = deque()
        width: int | None = None
        while True:
            raw = pending.popleft() if pending else next(lines, None)
            if raw is None:
                break
            body = raw.rstrip("\r\n")
            fixed, fields, still_open = (
                _read_record(body) if '"' in body else (body, 0, False)
            )
            if width is None:
                width = fields or body.count(";") + 1
            elif still_open:
                while len(pending) < _MAX_LINHAS_DO_REGISTRO - 1:
                    following = next(lines, None)
                    if following is None:
                        break
                    pending.append(following)
                count = _join_open_record(raw, list(pending), width)
                for _ in range(count):
                    raw += pending.popleft()
                joined += count
                body = raw.rstrip("\r\n")
                fixed = _repair_quotes_line(body)
            if fixed != body:
                changed += 1
            writer.write(fixed + raw[len(body) :])
    return changed, joined


def _is_csv_error(exc: BaseException) -> bool:
    message = str(exc)
    return (
        "CSV Error" in message
        # com quote/escape fixos, a aspa solta derruba a detecção do DuckDB
        or "Error when sniffing" in message
        or "csv" in type(exc).__name__.lower()
    )


def _drop_server_named_aux(
    writer: LakeWriter, aux_key: str, result: ConvertResult
) -> None:
    """Apaga o Parquet que a chave antiga do servidor deixou ao lado de ``<aux_key>``.

    Antes, um bruto com o nome do servidor (``PAIS.csv``) gravava ``PAIS.parquet``; a
    tabela agora tem a chave do fetcher (``pais.parquet``), e o antigo ficaria ao lado
    com as mesmas linhas. Só sai o Parquet que (1) tem outra chave de arquivo que
    ``aux_key``, (2) vem deste source e deste dataset e (3) foi gravado a partir de um
    bruto com o nome do servidor desta mesma tabela (``origin_file`` ``PAIS.csv``, sem
    diferenciar maiúsculas); qualquer outro Parquet da pasta fica. Cada remoção vira um
    aviso no resultado. Sem a saída ``<aux_key>`` o chamador nem chega aqui: o antigo
    só é apagado com a nova em dia.
    """
    dataset_dir = writer.dataset_dir
    descriptor = writer.descriptor
    new_name = f"{aux_key}.parquet"
    with dataset_lock(dataset_dir):
        new = dataset_dir / new_name
        if not new.is_file():
            return
        for path in sorted(dataset_dir.glob("*.parquet")):
            if path.name == new_name:
                continue
            try:
                if path.samefile(new):  # sistema de arquivos sem distinção de caixa
                    continue
                with pq.ParquetFile(path) as parquet:
                    footer = footer_from_metadata(parquet.metadata)
            except (OSError, ArrowException):
                continue
            origin = footer.get("quantilica.origin_file", "")
            if (
                footer.get(META_FILE_KEY) in (None, aux_key)
                or footer.get("quantilica.source_id") != descriptor.source_id
                or footer.get("quantilica.dataset_id") != descriptor.dataset_id
                or _AUX_SERVER_NAMES.get(origin.lower()) != aux_key
            ):
                continue
            try:
                path.unlink()
            except OSError as exc:
                result.warnings.append(f"{path.name}: não foi possível apagar ({exc})")
                continue
            result.warnings.append(
                f"{path.name}: removido; a tabela agora é {new_name} (chave do fetcher)"
            )


def _write_csv(
    writer: LakeWriter,
    src: Path,
    *,
    scratch_dir: Path,
    **kwargs: Any,
) -> Any:
    """``write_duckdb`` com repetição tolerante se o CSV tiver aspas irregulares.

    A leitura normal vem primeiro. Se o DuckDB recusar o arquivo com ``CSV Error``
    (aspa que abre e nunca fecha engole as linhas seguintes), o arquivo é copiado
    com as aspas reparadas por :func:`repair_csv_quotes` e a escrita é refeita;
    chave, ``sha256`` e origem continuam os do arquivo original.
    """
    try:
        return writer.write_duckdb(src, **kwargs)
    except (duckdb.Error, LakeError) as exc:
        if not _is_csv_error(exc):
            raise
        first = _first_line(exc)
    fixed = scratch_dir / f"reparado-{src.name}"
    changed, joined = repair_csv_quotes(
        src, fixed, encoding=kwargs.get("encoding", "latin-1")
    )
    logger.warning(
        "comex: %s: %s; reescrito com aspas reparadas em %d registro(s), "
        "%d linha(s) de continuação unida(s)",
        src.name,
        first,
        changed,
        joined,
    )
    if joined:  # quebra de linha no texto: o DuckDB só lê certo com uma thread
        kwargs["parallel"] = False
    kwargs.setdefault("src_origin", src)
    return writer.write_duckdb(fixed, **kwargs)


def read_excel_sheets(path: Path) -> dict[str, pl.DataFrame]:
    """Todas as abas de um XLSX, como texto (os tipos vêm do contrato do dataset).

    Abas vazias ficam de fora. O cabeçalho é o da planilha.
    """
    sheets = pl.read_excel(
        path, sheet_id=0, infer_schema_length=0, raise_if_empty=False
    )
    if isinstance(sheets, pl.DataFrame):  # versões que devolvem só a 1ª aba
        sheets = {"sheet1": sheets}
    return {
        name: frame
        for name, frame in sheets.items()
        if frame.width > 0 and frame.height > 0
    }


def read_ncm_vigente(path: Path) -> pl.DataFrame:
    """Lê o JSON de nomenclatura do Siscomex (``Nomenclaturas``) em tabela longa.

    Raises:
        ValueError: Se o JSON não tiver a lista ``Nomenclaturas``.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("Nomenclaturas") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("JSON do Siscomex sem 'Nomenclaturas'")
    # Cabeçalhos do JSON, em texto; ``codigo_ncm``, ``nivel_digitos`` e as duas
    # colunas do cabeçalho do arquivo (``Data_Ultima_Atualizacao_NCM``, ``Ato``) são
    # derivadas aqui. Os tipos vêm do contrato.
    df = pl.DataFrame(rows, infer_schema_length=None).select(
        pl.col("Codigo").cast(pl.String),
        pl.col("Codigo").cast(pl.String).str.replace_all(r"\D", "").alias("codigo_ncm"),
        pl.col("Descricao").cast(pl.String),
        pl.col("Data_Inicio").cast(pl.String),
        pl.col("Data_Fim").cast(pl.String),
        pl.col("Tipo_Ato_Ini").cast(pl.String),
        pl.col("Numero_Ato_Ini").cast(pl.String),
        pl.col("Ano_Ato_Ini").cast(pl.String),
    )
    return df.with_columns(
        pl.col("codigo_ncm").str.len_chars().cast(pl.Int32).alias("nivel_digitos"),
        pl.lit(payload.get("Data_Ultima_Atualizacao_NCM"), dtype=pl.String).alias(
            "Data_Ultima_Atualizacao_NCM"
        ),
        pl.lit(payload.get("Ato"), dtype=pl.String).alias("Ato"),
    )


def _first_line(exc: BaseException) -> str:
    message = str(exc).strip()
    return message.splitlines()[0] if message else repr(exc)


def _id_de_erro(nome: str) -> str:
    """Id declarado para o que não vira saída: nunca é uma chave real do lake."""
    return f"!erro/{nome}"


class LakeConverter:
    """Converter registered under the ``quantilica.lake`` entry point."""

    source_id = SOURCE_ID

    def datasets(self) -> list[str]:
        """Dataset ids this converter writes to the lake."""
        return list(ALL_DATASETS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: list[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        """Convert raw COMEX files into ``lake_dir``.

        Args:
            input_dir: Root directory containing raw files.
            lake_dir: Root of the lake.
            datasets: Optional list of dataset ids to convert; None converts all.
            force: Reconvert even if sha256 already matches in the lake.

        Returns:
            ConvertResult: Files converted, skipped, and error messages.
        """
        input_dir = Path(input_dir)
        lake_dir = Path(lake_dir)
        result = ConvertResult()
        if not input_dir.is_dir():
            result.errors.append(f"diretório '{input_dir}' não existe")
            return result

        allowed: set[str] = set()
        if datasets:
            unknown: set[str] = set()
            for d in datasets:
                resolved = REVERSE_ALIASES.get(d, d)
                if resolved in ALL_DATASETS:
                    allowed.add(resolved)
                else:
                    unknown.add(d)
            if unknown:
                for u in sorted(unknown):
                    result.errors.append(f"dataset desconhecido: {u}")
                return result
        else:
            allowed = set(ALL_DATASETS)

        candidates = sorted(
            p
            for p in input_dir.rglob("*")
            if p.is_file()
            and p.suffix.lower() in {".csv", ".xlsx", ".zip", ".json"}
            and not p.name.endswith(".manifest.json")
        )

        by_key: dict[str, list[Path]] = {}
        for path in candidates:
            key = canonical_raw_rel(path.relative_to(input_dir).as_posix())
            if key is None:
                ds = resolve_dataset(path)
                if ds and ds in allowed:
                    logger.warning(
                        "%s: nome do servidor não combina com a pasta; ignorado",
                        path.relative_to(input_dir).as_posix(),
                    )
                    result.skipped += 1
                continue
            by_key.setdefault(key, []).append(path)
        current = set(select_current(by_key))
        files = []
        for key in sorted(by_key):
            for path in by_key[key]:
                if key in current:
                    files.append(path)
                    continue
                ds = resolve_dataset(path)
                if ds and ds in allowed:
                    result.skipped += 1

        writers: dict[str, LakeWriter] = {}

        # Um dataset por vez: os arquivos de um dataset passam por uma só conexão
        # DuckDB (``LakeWriter.session()``), fechada quando o dataset muda. A
        # ordenação é estável: dentro do dataset vale a ordem de antes.
        files.sort(key=lambda p: resolve_dataset(p) or "")
        sessao_dataset: str | None = None
        with ExitStack() as sessao:
            for path in files:
                dataset_id = resolve_dataset(path)
                if not dataset_id or dataset_id not in allowed:
                    continue

                contract = contrato(dataset_id)
                is_trade = dataset_id in TRADE_DATASETS
                part_keys: list[str] = ["ano"] if is_trade else []
                part_vals: dict[str, Any] = {}

                if is_trade:
                    year = resolve_year(path)
                    if year is None:
                        result.errors.append(
                            f"{path.name}: não foi possível inferir ano da partição"
                        )
                        continue
                    part_vals["ano"] = year

                writer_key = f"{dataset_id}:" + ",".join(part_keys)
                if writer_key not in writers:
                    alias = DATASET_ALIASES.get(
                        dataset_id, dataset_id.replace("-", "_")
                    )
                    writers[writer_key] = LakeWriter(
                        lake_dir / SOURCE_ID / dataset_id,
                        DatasetDescriptor(
                            source_id=SOURCE_ID,
                            dataset_id=dataset_id,
                            alias=alias,
                            partition_keys=part_keys,
                            partition_types=partition_types_for(part_keys),
                            schema_version=SCHEMA_VERSION,
                        ),
                        force=force,
                        converter_revision=REVISAO_DO_CONVERSOR.get(dataset_id),
                        if_converter_older=(
                            True if dataset_id in REVISAO_DO_CONVERSOR else None
                        ),
                    )
                writer = writers[writer_key]
                if sessao_dataset != dataset_id:
                    sessao.close()
                    sessao.enter_context(writer.session())
                    sessao_dataset = dataset_id

                try:
                    tag = f"comex-fetcher {__version__}"
                    suffix = path.suffix.lower()
                    # Decisão de pular antes de qualquer acesso ao bruto (o bruto pode
                    # estar em disco de rede lento): só o sidecar e os rodapés do lake.
                    # CSV e JSON viram um Parquet de chave conhecida; XLSX e ZIP só
                    # conhecem suas abas e membros depois de abertos, então cada
                    # Parquet declara a lista de saídas do arquivo (origin_outputs) e o
                    # pulo exige que todas existam: conversão interrompida ou membro
                    # que falha deixa a declaração incompleta e o arquivo é reaberto.
                    # Tabela auxiliar com o nome do servidor (``NCM.csv``): a chave da
                    # saída é a do fetcher (``ncm``), não ``NCM``.
                    aux_key = (
                        aux_table_id(path.relative_to(input_dir).as_posix())
                        if suffix == ".csv" and dataset_id == "auxiliary-tables"
                        else None
                    )
                    if dataset_id == "ncm-vigente" or suffix == ".csv":
                        if writer.is_current(
                            path,
                            partitions=part_vals,
                            file_key_name=aux_key,
                            contract=contract,
                        ):
                            if aux_key is not None:
                                _drop_server_named_aux(writer, aux_key, result)
                            result.skipped += 1
                            continue
                    elif suffix in {".xlsx", ".zip"} and writer.origin_complete(
                        path, contract_version=contract.version
                    ):
                        outputs = writer.origin_outputs(
                            path, contract_version=contract.version
                        )
                        result.skipped += len(outputs or ()) or 1
                        continue

                    if dataset_id == "ncm-vigente":
                        check_file(path)
                        written = writer.write_polars(
                            read_ncm_vigente(path),
                            path,
                            partitions=part_vals,
                            contract=contract,
                            converter=tag,
                        )
                        statuses = [written.status]
                    elif suffix == ".csv":
                        check_file(path)
                        with tempfile.TemporaryDirectory(
                            dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
                        ) as tmp:
                            written = _write_csv(
                                writer,
                                path,
                                scratch_dir=Path(tmp),
                                partitions=part_vals,
                                file_key_name=aux_key,
                                separator=";",
                                encoding="latin-1",
                                contract=contract,
                                converter=tag,
                                **CSV_DIALECT,
                            )
                        statuses = [written.status]
                        if aux_key is not None:
                            _drop_server_named_aux(writer, aux_key, result)
                    elif suffix == ".xlsx":
                        statuses = self._write_sheets(
                            writer, path, part_vals, tag, contract
                        )
                    elif suffix == ".zip":
                        statuses = self._write_zip(
                            writer, path, part_vals, tag, contract
                        )
                    else:
                        result.errors.append(f"{path.name}: formato não suportado")
                        continue
                except (SoftErrorPayloadError, LakeError, OSError, duckdb.Error) as exc:
                    result.errors.append(f"{path.name}: {one_line(exc)}")
                    continue
                except Exception as exc:  # noqa: BLE001 - erro contado por arquivo
                    result.errors.append(f"{path.name}: {one_line(exc)}")
                    continue

                for status in statuses:
                    if status == "skipped":
                        result.skipped += 1
                    else:
                        result.converted += 1

        return result

    @staticmethod
    def _write_sheets(
        writer: LakeWriter,
        path: Path,
        part_vals: dict[str, Any],
        tag: str,
        contract: DataContract,
    ) -> list[str]:
        """Uma escrita por aba, com chave composta ``<arquivo>__<aba>``."""
        sheets = read_excel_sheets(path)
        if not sheets:
            raise LakeError(f"{path.name}: planilha sem abas com dados")
        outputs = [
            output_id(part_vals, composite_file_key(path, name)) for name in sheets
        ]
        return [
            writer.write_polars(
                frame,
                path,
                partitions=part_vals,
                file_key_name=composite_file_key(path, name),
                contract=contract,
                converter=tag,
                origin_outputs=outputs,
            ).status
            for name, frame in sheets.items()
        ]

    @staticmethod
    def _zip_outputs(
        zf: zipfile.ZipFile,
        path: Path,
        part_vals: dict[str, Any],
        tabular: list[zipfile.ZipInfo],
        bad: list[str],
    ) -> list[str]:
        """Todas as saídas do ZIP, conhecidas antes da primeira gravação.

        Um CSV vira uma saída, um XLSX uma por aba com dados (por isso é aberto
        aqui uma vez só para listar as abas). O que não pode ser convertido (membro
        não tabular, XLSX ilegível) entra na lista com um id ``!erro/<membro>``
        que nunca coincide com uma chave real (a chave composta tira a extensão e
        ``a.txt`` colidiria com a saída de ``a.csv``) e nunca é gravado: a
        declaração fica incompleta de propósito e o ZIP é reaberto a cada build,
        onde o erro volta a ser contado, como acontece sem o pulo.
        """
        outputs: list[str] = []
        for info in tabular:
            key = composite_file_key(path, info.filename)
            if not info.filename.lower().endswith(".xlsx"):
                outputs.append(output_id(part_vals, key))
                continue
            with tempfile.TemporaryDirectory(
                dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
            ) as tmp:
                dest = Path(tmp) / "membro.xlsx"
                try:
                    with zf.open(info) as src, open(dest, "wb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)
                    sheets = list(read_excel_sheets(dest))
                except Exception:  # noqa: BLE001 - o erro volta na gravação
                    outputs.append(_id_de_erro(info.filename))
                    continue
            outputs.extend(
                output_id(
                    part_vals, composite_file_key(path, f"{info.filename}__{sheet}")
                )
                for sheet in sheets
            )
        outputs.extend(_id_de_erro(name) for name in bad)
        return outputs

    @staticmethod
    def _write_zip(
        writer: LakeWriter,
        path: Path,
        part_vals: dict[str, Any],
        tag: str,
        contract: DataContract,
    ) -> list[str]:
        """Converte cada membro CSV/XLSX do ZIP, em streaming para disco.

        Chave composta ``<zip>__<membro>``; membro de outro tipo é erro contado
        (nunca ignorado em silêncio) e ZIP sem membro tabular também.
        """
        statuses: list[str] = []
        with zipfile.ZipFile(path) as zf:
            members = [i for i in zf.infolist() if not i.is_dir()]
            bad = [
                i.filename
                for i in members
                if not i.filename.lower().endswith(_TABULAR_MEMBERS)
            ]
            tabular = [i for i in members if i.filename not in bad]
            if not tabular:
                raise LakeError(f"{path.name}: ZIP sem membro CSV/XLSX")
            outputs = LakeConverter._zip_outputs(zf, path, part_vals, tabular, bad)
            for info in tabular:
                key = composite_file_key(path, info.filename)
                ext = Path(info.filename).suffix.lower()
                with tempfile.TemporaryDirectory(
                    dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
                ) as tmp:
                    dest = Path(tmp) / f"membro{ext}"
                    with zf.open(info) as src, open(dest, "wb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)
                    if ext == ".csv":
                        check_file(dest, info.filename)
                        written = _write_csv(
                            writer,
                            dest,
                            scratch_dir=Path(tmp),
                            partitions=part_vals,
                            file_key_name=key,
                            src_origin=path,
                            separator=";",
                            encoding="latin-1",
                            contract=contract,
                            converter=tag,
                            origin_outputs=outputs,
                            **CSV_DIALECT,
                        )
                        statuses.append(written.status)
                    else:
                        for sheet, frame in read_excel_sheets(dest).items():
                            statuses.append(
                                writer.write_polars(
                                    frame,
                                    path,
                                    partitions=part_vals,
                                    file_key_name=composite_file_key(
                                        path, f"{info.filename}__{sheet}"
                                    ),
                                    contract=contract,
                                    converter=tag,
                                    origin_outputs=outputs,
                                ).status
                            )
        if bad:
            raise LakeError(
                f"{path.name}: membros não tabulares ignorados: {', '.join(bad)}"
            )
        return statuses

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Return planned datasets for each raw file."""
        from quantilica.core.lake import Planned

        input_dir = Path(input_dir)
        if not input_dir.is_dir():
            return []

        planned: list[Planned] = []
        for path in sorted(input_dir.rglob("*")):
            if not path.is_file() or path.name.endswith((".manifest.json", ".tmp")):
                continue
            if path.suffix.lower() not in {".csv", ".xlsx", ".zip", ".json"}:
                planned.append(Planned(path, skip_reason="nao_tabular"))
                continue
            dataset_id = resolve_dataset(path)
            if dataset_id is not None:
                planned.append(Planned(path, dataset=dataset_id))
            else:
                planned.append(Planned(path, skip_reason="nao_tabular"))
        return planned


converter = LakeConverter()
