"""Tests for the typed Parquet of the COMEX lake (column contracts)."""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal  # noqa: F401
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
import xlsxwriter  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from comex_fetcher.lake import (  # noqa: E402
    ALL_DATASETS,
    SOURCE_ID,
    TRADE_DATASETS,
    contrato,
    converter,
)

FIXTURES = Path(__file__).parent / "fixtures"

# Tipo Arrow que cada tipo do contrato grava.
ARROW = {
    "string": "string",
    "int32": "int32",
    "int64": "int64",
    "float64": "double",
    "date": "date32[day]",
}
# Valor de amostra, em texto como o Comex Stat publica, por tipo do contrato.
AMOSTRA = {"string": "Abc", "int32": "7", "int64": "5000000000", "float64": "1.5"}
# Contratos que subiram de versão ao ganhar `limpeza = "aparar"`; os demais seguem em 2.
VERSAO_DO_CONTRATO = {"auxiliary-tables": 3, "ncm-vigente": 3}
FORMA_DO_BRUTO = {  # arquivo de cada dataset que não é de comércio
    "auxiliary-tables": "ncm@20261006.csv",
    "validacao": "exp-validacao@20261006.csv",
}


def _csv(dataset_id: str, *, linhas: int = 2, sobra: str | None = None) -> str:
    """CSV sintético, com o cabeçalho cru e aspas como o Comex Stat."""
    campos = [f for f in contrato(dataset_id).fields]
    cab = ";".join(f'"{f.nome_na_fonte[0]}"' for f in campos)
    if sobra:
        cab += f';"{sobra}"'
    corpo = []
    for _ in range(linhas):
        valores = []
        for f in campos:
            if f.name == "ano" and dataset_id in TRADE_DATASETS:
                valores.append("2024")
            elif f.name == "mes":
                valores.append("08")
            else:
                valores.append(AMOSTRA[f.tipo])
        if sobra:
            valores.append("x")
        corpo.append(";".join(f'"{v}"' for v in valores))
    return "\n".join([cab, *corpo]) + "\n"


def _bruto(tmp_path: Path, dataset_id: str, texto: str | None = None) -> Path:
    nome = FORMA_DO_BRUTO.get(dataset_id, f"{dataset_id}_2024@20261006.csv")
    pasta = tmp_path / "raw" / dataset_id
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / nome).write_text(texto or _csv(dataset_id), encoding="latin-1")
    return tmp_path / "raw"


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


CSV_DATASETS = sorted(set(ALL_DATASETS) - {"repetro", "ncm-vigente"})


# --- contracts packaged with the fetcher ----


def test_every_dataset_has_a_contract() -> None:
    assert len(ALL_DATASETS) == 10
    folder = resources.files("comex_fetcher") / "contratos"
    names = {
        item.name.removesuffix(".columns.toml")
        for item in folder.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert names == set(ALL_DATASETS)


@pytest.mark.parametrize("dataset_id", ALL_DATASETS)
def test_contract_is_packaged_and_found_by_importlib_resources(
    dataset_id: str,
) -> None:
    resource = (
        resources.files("comex_fetcher") / "contratos" / f"{dataset_id}.columns.toml"
    )
    assert resource.is_file()

    contract = contrato(dataset_id)

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == dataset_id
    assert contract.version == VERSAO_DO_CONTRATO.get(dataset_id, 2)
    assert contract.conformado
    assert contract.colunas_extras == "erro"
    assert contrato(dataset_id) is contract  # cached


def test_missing_contract_is_an_error() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", ALL_DATASETS)
def test_contract_definition_names_and_descriptions(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    contract.check_definition()
    names = [f.name for f in contract.fields]
    assert len(set(names)) == len(names)
    for f in contract.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"
        assert f.tipo in ARROW, f"{dataset_id}.{f.name}: {f.tipo}"
        if f.tipo in ("int64", "float64"):
            assert f.unidade, f"{dataset_id}.{f.name} sem unidade"
        if f.tipo == "float64":
            assert f.separador_decimal == ".", f"{dataset_id}.{f.name}"
        # Prefixos crípticos da fonte nunca chegam ao lake.
        assert not f.name.startswith(("co_", "no_", "sg_", "vl_", "qt_", "nu_"))


@pytest.mark.parametrize("dataset_id", ALL_DATASETS)
def test_contract_survives_a_toml_round_trip(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    again = DataContract.from_toml(contract.to_toml())

    assert again.sha256() == contract.sha256()
    assert [f.name for f in again.fields] == [f.name for f in contract.fields]


def test_codes_are_text_and_money_is_never_a_float_in_trade_data() -> None:
    for dataset_id in TRADE_DATASETS:
        for f in contrato(dataset_id).fields:
            if f.name.startswith(("codigo_", "sigla_")):
                assert f.tipo == "string", (dataset_id, f.name)
            if f.name.startswith(("valor_", "peso_", "quantidade_")):
                assert f.tipo == "int64", (dataset_id, f.name)


# --- one conversion per CSV dataset ----


@pytest.mark.parametrize("dataset_id", CSV_DATASETS)
def test_dataset_is_converted_with_names_and_types_of_the_contract(
    dataset_id: str, tmp_path: Path
) -> None:
    raw, lake = _bruto(tmp_path, dataset_id), tmp_path / "lake"

    result = converter.convert(raw, lake, datasets=[dataset_id])

    assert (result.converted, result.skipped, result.errors) == (1, 0, [])
    [parquet] = _parquets(lake, dataset_id)
    schema = pq.read_schema(parquet)
    # A coluna de ano dos dados de comércio é a partição `ano`: fora do Parquet.
    esperadas = [
        f
        for f in contrato(dataset_id).fields
        if not (dataset_id in TRADE_DATASETS and f.name == "ano")
    ]
    assert {f.name: str(f.type) for f in schema} == {
        f.name: ARROW[f.tipo] for f in esperadas
    }
    assert schema.names == [f.name for f in esperadas]
    for f in schema:
        assert not pa.types.is_large_string(f.type), f.name
        assert not pa.types.is_null(f.type), f.name
        assert not pa.types.is_dictionary(f.type), f.name
        expected = tipos_logicos_esperados(f.name)
        if expected is not None:
            assert tipo_logico_de_arrow(str(f.type)) in expected, f.name
    assert check_dataset(lake / SOURCE_ID / dataset_id) == []
    table = pq.read_table(parquet)
    assert table.num_rows == 2
    for f in esperadas:
        assert table.column(f.name).null_count == 0, f.name
    meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items()}
    assert meta["quantilica.schema_version"] == "2"
    assert meta["quantilica.contract.version"] == str(
        VERSAO_DO_CONTRATO.get(dataset_id, 2)
    )
    assert meta["quantilica.contract.id"] == dataset_id
    assert meta["quantilica.contract.sha256"] == contrato(dataset_id).sha256()
    assert "comex-fetcher" in meta["quantilica.converter"]
    assert not json.loads(meta.get("quantilica.cast_nulls", "{}"))
    descriptor = json.loads(
        (lake / SOURCE_ID / dataset_id / "_dataset.json").read_text()
    )
    assert (descriptor["schema_version"], descriptor["contract_version"]) == (
        2,
        VERSAO_DO_CONTRATO.get(dataset_id, 2),
    )


@pytest.mark.parametrize("dataset_id", CSV_DATASETS)
def test_raw_header_in_lower_case_still_matches(
    dataset_id: str, tmp_path: Path
) -> None:
    texto = _csv(dataset_id)
    cab, _, resto = texto.partition("\n")
    raw = _bruto(tmp_path, dataset_id, cab.lower() + "\n" + resto)

    result = converter.convert(raw, tmp_path / "lake", datasets=[dataset_id])

    assert result.errors == []


# --- values ----


def test_trade_values_codes_keep_leading_zeros_and_money_is_int64(
    tmp_path: Path,
) -> None:
    texto = (
        '"CO_ANO";"CO_MES";"CO_NCM";"CO_UNID";"CO_PAIS";"SG_UF_NCM";"CO_VIA";'
        '"CO_URF";"QT_ESTAT";"KG_LIQUIDO";"VL_FOB"\n'
        '"2024";"08";"04032000";"10";"063";"ND";"01";"0217800";145;24030871000;626\n'
        '"2024";"12";"84818092";"11";"476";"MG";"07";"1017503";0;77;2102966398\n'
    )
    raw = _bruto(tmp_path, "exp", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["exp"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "exp")
    first, second = pq.read_table(parquet).to_pylist()
    assert (first["mes"], second["mes"]) == (8, 12)  # "08" na fonte
    assert first["codigo_ncm"] == "04032000"
    assert first["codigo_pais"] == "063"
    assert first["codigo_urf"] == "0217800"
    assert first["sigla_uf"] == "ND"
    assert first["peso_liquido_kg"] == 24_030_871_000  # não cabe em int32
    assert second["valor_fob_usd"] == 2_102_966_398
    assert second["quantidade_estatistica"] == 0
    assert "ano" not in pq.read_schema(parquet).names  # é a partição
    assert parquet.parent.name == "ano=2024"


def test_year_column_that_differs_from_the_partition_is_not_dropped(
    tmp_path: Path,
) -> None:
    texto = _csv("exp").replace('"2024"', '"2023"', 1)
    raw = _bruto(tmp_path, "exp", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["exp"])

    # A coluna difere da partição em alguma linha: o motor não a descarta em silêncio
    # (guarda `ano_dado`) e o arquivo continua convertido.
    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "exp")
    assert "ano_dado" in pq.read_schema(parquet).names


def test_server_header_of_the_nbm_files_is_an_alias(tmp_path: Path) -> None:
    texto = (
        '"CO_ANO";"CO_MES";"CO_NBM";"CO_PAIS";"SG_UF_NBM";"KG_LIQUIDO";"VL_FOB"\n'
        '"1994";"07";"0101010100";"105";"SP";13;189\n'
    )
    raw = _bruto(tmp_path, "exp-nbm", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["exp-nbm"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "exp-nbm")
    [row] = pq.read_table(parquet).to_pylist()
    assert (row["codigo_nbm"], row["sigla_uf"]) == ("0101010100", "SP")


def test_municipality_code_is_text_with_seven_digits(tmp_path: Path) -> None:
    texto = (
        '"CO_ANO";"CO_MES";"SH4";"CO_PAIS";"SG_UF_MUN";"CO_MUN";"KG_LIQUIDO";"VL_FOB"\n'
        '"2024";"01";"0101";"105";"RO";"1100015";10;1000\n'
    )
    raw = _bruto(tmp_path, "imp-mun", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["imp-mun"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "imp-mun")
    [row] = pq.read_table(parquet).to_pylist()
    assert (row["codigo_sh4"], row["codigo_municipio_ibge"]) == ("0101", "1100015")


def test_validation_totals_are_int64(tmp_path: Path) -> None:
    texto = (
        '"ARQUIVO";"CO_ANO";"QT_ESTAT";"KG_LIQUIDO";"VL_FOB";"NUMERO_LINHAS"\n'
        '"EXP_1997.csv";"1997";12627973856;208817826940;52947495532;529815\n'
    )
    raw = _bruto(tmp_path, "validacao", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["validacao"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "validacao")
    [row] = pq.read_table(parquet).to_pylist()
    assert row["nome_arquivo"] == "EXP_1997.csv"
    assert row["ano"] == 1997
    assert row["soma_valor_fob_usd"] == 52_947_495_532
    # só na importação por NCM: não é gravada, consta em missing_columns
    assert "soma_valor_frete_usd" not in row
    assert "soma_valor_frete_usd" in json.loads(
        pq.read_schema(parquet).metadata[b"quantilica.missing_columns"]
    )
    assert row["quantidade_linhas"] == 529_815


def _xlsx(path: Path, rows: list[list[object]]) -> None:
    wb = xlsxwriter.Workbook(str(path))
    ws = wb.add_worksheet("Sheet 1")
    for r, row in enumerate(rows):
        ws.write_row(r, 0, row)
    wb.close()


def test_repetro_measures_are_float64_with_the_spreadsheet_noise(
    tmp_path: Path,
) -> None:
    pasta = tmp_path / "raw" / "repetro"
    pasta.mkdir(parents=True)
    cab = ["CO_ANO", "CO_MES", "CO_NCM", "CO_PAIS", "VL_FOB", "KG_LIQUIDO", "QT_ESTAT"]
    _xlsx(
        pasta / "exp-repetro@20261204.xlsx",
        [
            cab,
            ["2001", "01", "39174000", "137", "39253297.770000003", "16978.5", "17"],
            ["2001", "02", "73079100", "063", "1255250", "8270", "32"],
        ],
    )
    _xlsx(
        pasta / "imp-repetro@20261204.xlsx",
        [cab, ["2018", "02", "89059000", "105", "1985998896", "90511000", "2"]],
    )

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (2, [])
    assert check_dataset(tmp_path / "lake" / SOURCE_ID / "repetro") == []
    rows = []
    for parquet in _parquets(tmp_path / "lake", "repetro"):
        schema = pq.read_schema(parquet)
        assert str(schema.field("valor_fob_usd").type) == "double"
        assert str(schema.field("ano").type) == "int32"
        rows += pq.read_table(parquet).to_pylist()
    exp = next(r for r in rows if r["ano"] == 2001 and r["mes"] == 1)
    assert exp["valor_fob_usd"] == 39253297.770000003
    assert exp["peso_liquido_kg"] == 16978.5
    assert exp["codigo_pais"] == "137"
    assert (
        next(r for r in rows if r["mes"] == 2 and r["ano"] == 2001)["codigo_pais"]
        == "063"
    )


def test_auxiliary_xlsx_index_sheet_and_table_sheet(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / "auxiliary-tables"
    pasta.mkdir(parents=True)
    wb = xlsxwriter.Workbook(str(pasta / "tabelas-auxiliares@20261204.xlsx"))
    indice = wb.add_worksheet("ÍNDICE")
    indice.write_row(
        0,
        0,
        [
            "Número da aba",
            "Nome",
            "Descrição",
            "Arquivo Referência",
            "Chave de cruzamento",
        ],
    )
    indice.write_row(
        1, 0, [1, "SH - Sistema Harmonizado", "Códigos do SH.", "NCM_SH.csv", "CO_SH6"]
    )
    pais = wb.add_worksheet("PAIS")
    pais.write_row(0, 0, ["CO_PAIS", "CO_PAIS_ISON3", "CO_PAIS_ISOA3", "NO_PAIS"])
    pais.write_row(1, 0, ["013", "004", "AFG", "Afeganistão"])
    wb.close()

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (2, [])
    dataset = tmp_path / "lake" / SOURCE_ID / "auxiliary-tables"
    assert check_dataset(dataset) == []
    por_aba = {
        p.stem: pq.read_table(p).to_pylist()[0] for p in dataset.glob("*.parquet")
    }
    ind = por_aba["tabelas-auxiliares__indice"]
    assert (ind["numero_aba"], ind["nome_arquivo_referencia"]) == (1, "NCM_SH.csv")
    assert ind["nome_tabela"] == "SH - Sistema Harmonizado"
    pa_ = por_aba["tabelas-auxiliares__pais"]
    assert (pa_["codigo_pais"], pa_["codigo_pais_iso_numerico"]) == ("013", "004")
    assert pa_["nome_pais"] == "Afeganistão"
    # coluna de outra tabela do mesmo dataset: não é gravada, consta em missing_columns
    assert "codigo_ncm" not in pa_
    pais_parquet = dataset / "tabelas-auxiliares__pais.parquet"
    assert "codigo_ncm" in json.loads(
        pq.read_schema(pais_parquet).metadata[b"quantilica.missing_columns"]
    )


def test_ncm_vigente_is_typed(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / "ncm-vigente"
    pasta.mkdir(parents=True)
    (pasta / "ncm-vigente@20261104.json").write_bytes(
        (FIXTURES / "siscomex_nomenclatura_sample.json").read_bytes()
    )

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(tmp_path / "lake", "ncm-vigente")
    schema = pq.read_schema(parquet)
    assert str(schema.field("data_inicio_vigencia").type) == "date32[day]"
    assert str(schema.field("quantidade_digitos").type) == "int32"
    rows = pq.read_table(parquet).to_pylist()
    row = next(r for r in rows if r["codigo_formatado"] == "0101.21.00")
    assert row["codigo_ncm"] == "01012100"
    assert row["data_inicio_vigencia"] == dt.date(2022, 4, 1)
    assert row["data_fim_vigencia"] == dt.date(9999, 12, 31)
    assert row["descricao_vigencia"].startswith("Vigente em")


def test_auxiliary_csv_trims_fixed_width_padding(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / "auxiliary-tables"
    pasta.mkdir(parents=True)
    (pasta / "unidade@20261006.csv").write_text(
        '"CO_UNID";"NO_UNID";"SG_UNID"\n'
        '"10";"QUILOGRAMA LIQUIDO";"KGL  "\n'
        '"11";"  METRO ";"M   "\n'
        '"12";"UNIDADE";"   "\n',
        encoding="latin-1",
    )

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(tmp_path / "lake", "auxiliary-tables")
    rows = pq.read_table(parquet).to_pylist()
    por_codigo = {r["codigo_unidade_estatistica"]: r for r in rows}
    assert por_codigo["10"]["sigla_unidade_estatistica"] == "KGL"
    assert por_codigo["11"]["nome_unidade_estatistica"] == "METRO"
    assert por_codigo["11"]["sigla_unidade_estatistica"] == "M"
    assert por_codigo["12"]["sigla_unidade_estatistica"] is None  # só espaços


def test_auxiliary_xlsx_trims_fixed_width_padding(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / "auxiliary-tables"
    pasta.mkdir(parents=True)
    wb = xlsxwriter.Workbook(str(pasta / "tabelas-auxiliares@20261204.xlsx"))
    aba = wb.add_worksheet("UNIDADE")
    aba.write_row(0, 0, ["CO_UNID", "NO_UNID", "SG_UNID"])
    aba.write_row(1, 0, ["10", "QUILOGRAMA LIQUIDO", "KGL  "])
    wb.close()

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(tmp_path / "lake", "auxiliary-tables")
    [linha] = pq.read_table(parquet).to_pylist()
    assert linha["sigla_unidade_estatistica"] == "KGL"


def test_ncm_vigente_trims_the_description(tmp_path: Path) -> None:
    pasta = tmp_path / "raw" / "ncm-vigente"
    pasta.mkdir(parents=True)
    payload = {
        "Data_Ultima_Atualizacao_NCM": "Vigente em 04/11/2026",
        "Ato": "Resolução Gecex nº 926/2026",
        "Nomenclaturas": [
            {
                "Codigo": "0101.21.00",
                "Descricao": "Reprodutores de raça pura  ",
                "Data_Inicio": "01/04/2022",
                "Data_Fim": "31/12/9999",
                "Tipo_Ato_Ini": "Res Gecex",
                "Numero_Ato_Ini": "272",
                "Ano_Ato_Ini": "2021",
            }
        ],
    }
    (pasta / "ncm-vigente@20261104.json").write_text(json.dumps(payload))

    result = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (result.converted, result.errors) == (1, [])
    [parquet] = _parquets(tmp_path / "lake", "ncm-vigente")
    [linha] = pq.read_table(parquet).to_pylist()
    assert linha["descricao_ncm"] == "Reprodutores de raça pura"


# --- failures ----


def test_extra_column_fails_with_its_name(tmp_path: Path) -> None:
    raw = _bruto(tmp_path, "exp", _csv("exp", sobra="NOVA_COLUNA"))

    result = converter.convert(raw, tmp_path / "lake", datasets=["exp"])

    assert result.converted == 0
    assert "NOVA_COLUNA" in result.errors[0]
    assert _parquets(tmp_path / "lake", "exp") == []


def test_fractional_value_in_an_integer_column_is_a_failure(tmp_path: Path) -> None:
    texto = _csv("exp").replace("5000000000", "12.5", 4)
    raw = _bruto(tmp_path, "exp", texto)

    result = converter.convert(raw, tmp_path / "lake", datasets=["exp"])

    assert result.converted == 0
    assert "peso_liquido_kg" in result.errors[0] or "quantidade" in result.errors[0]
    assert "12.5" in result.errors[0]


def test_second_run_skips_what_is_current_for_the_contract(tmp_path: Path) -> None:
    raw = _bruto(tmp_path, "exp")
    first = converter.convert(raw, tmp_path / "lake", datasets=["exp"])
    assert first.converted == 1

    again = converter.convert(raw, tmp_path / "lake", datasets=["exp"])

    assert (again.converted, again.skipped) == (0, 1)
