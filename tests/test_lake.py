# Copyright (c) 2026 Komesu, D.K.
# Licensed under the MIT License.

"""Tests for the Hive lake conversion of COMEX Stat data."""

from __future__ import annotations

from importlib.metadata import entry_points
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import polars as pl
from quantilica.analytics.lake import LakeWriter, check_dataset, scan_dataset
from quantilica.core.lake import DatasetDescriptor
from typer.testing import CliRunner

from comex_fetcher.lake import (
    ALL_DATASETS,
    CSV_DIALECT,
    SOURCE_ID,
    aux_table_id,
    canonical_raw_rel,
    converter,
    resolve_dataset,
    resolve_year,
)
from comex_fetcher.plugin import app


def test_entry_point_registered() -> None:
    eps = entry_points(group="quantilica.lake")
    matches = [ep for ep in eps if ep.name == "comex"]
    assert len(matches) == 1
    loaded = matches[0].load()
    assert loaded is converter
    assert loaded.source_id == SOURCE_ID


def test_resolve_dataset() -> None:
    assert resolve_dataset(Path("exp/exp_2023@20240315.csv")) == "exp"
    assert resolve_dataset(Path("imp-mun/imp-mun_2020@20240315.csv")) == "imp-mun"
    assert (
        resolve_dataset(Path("auxiliary-tables/ncm@20240315.csv")) == "auxiliary-tables"
    )
    assert resolve_dataset(Path("repetro/exp-repetro@20240315.xlsx")) == "repetro"
    assert resolve_dataset(Path("unknown/file.csv")) is None


def test_resolve_year() -> None:
    assert resolve_year(Path("exp/exp_2023@20240315.csv")) == 2023
    assert resolve_year(Path("imp-nbm/imp-nbm_1994@20240315.csv")) == 1994
    assert resolve_year(Path("auxiliary-tables/ncm@20240315.csv")) is None
    # nomes do servidor: o ano seguido de "_" também é ano
    assert resolve_year(Path("exp/EXP_1997.csv")) == 1997
    assert resolve_year(Path("exp-mun/EXP_2024_MUN.csv")) == 2024
    assert resolve_year(Path("imp-nbm/IMP_1989_NBM.csv")) == 1989
    assert resolve_year(Path("auxiliary-tables/UF_MUN.csv")) is None


def test_canonical_raw_rel() -> None:
    assert canonical_raw_rel("exp/EXP_1997.csv") == "exp/exp_1997.csv"
    assert canonical_raw_rel("imp-mun/IMP_2024_MUN.csv") == "imp-mun/imp-mun_2024.csv"
    assert canonical_raw_rel("exp-nbm/EXP_1989_NBM.csv") == "exp-nbm/exp-nbm_1989.csv"
    assert canonical_raw_rel("trade_exp_mun/EXP_2024_MUN.csv") == (
        "trade_exp_mun/exp-mun_2024.csv"
    )
    # nomes do fetcher e tabelas auxiliares não mudam
    for unchanged in (
        "exp/exp_1997@20210727.csv",
        "auxiliary-tables/uf_mun@20261006.csv",
        "auxiliary-tables/leia-me.csv",
        "exp/NCM.csv",
    ):
        assert canonical_raw_rel(unchanged) == unchanged
    # tabelas auxiliares com o nome do servidor: a chave do fetcher
    assert canonical_raw_rel("auxiliary-tables/NCM.csv") == "auxiliary-tables/ncm.csv"
    assert canonical_raw_rel("auxiliary-tables/NCM_SH.csv") == "auxiliary-tables/sh.csv"
    assert canonical_raw_rel("auxiliary-tables/ncm_cuci.csv") == (
        "auxiliary-tables/cuci.csv"
    )
    assert canonical_raw_rel("auxiliary-tables/PAIS_BLOCO.csv") == (
        "auxiliary-tables/pais_bloco.csv"
    )
    assert canonical_raw_rel("auxiliary-tables/UF_MUN.csv") == (
        "auxiliary-tables/uf_mun.csv"
    )
    assert canonical_raw_rel("tabelas_auxiliares_ncm_sh/PAIS.csv") == (
        "tabelas_auxiliares_ncm_sh/pais.csv"
    )
    # NBM dentro da pasta municipal: fora do lugar
    assert canonical_raw_rel("exp-mun/EXP_1989_NBM.csv") is None
    assert canonical_raw_rel("imp/IMP_2024_MUN.csv") is None


_PAIS = "CO_PAIS;NO_PAIS\n105;Brasil\n249;Estados Unidos\n"


def _aux_parquets(lake_dir: Path) -> list[str]:
    folder = lake_dir / SOURCE_ID / "auxiliary-tables"
    return sorted(p.name for p in folder.rglob("*.parquet"))


def test_auxiliar_com_nome_do_servidor_e_versao_carimbada_dao_um_parquet(
    tmp_path: Path,
) -> None:
    raw_dir, lake_dir = tmp_path / "raw", tmp_path / "lake"
    aux = raw_dir / "auxiliary-tables"
    aux.mkdir(parents=True)
    (aux / "PAIS.csv").write_text(_PAIS, encoding="latin-1")
    (aux / "pais@20261006.csv").write_text(_PAIS, encoding="latin-1")

    res = converter.convert(raw_dir, lake_dir)
    assert not res.errors, res.errors
    assert res.converted == 1
    assert _aux_parquets(lake_dir) == ["pais.parquet"]
    assert scan_dataset(lake_dir / SOURCE_ID / "auxiliary-tables").collect().height == 2


def test_auxiliar_so_com_nome_do_servidor_grava_a_chave_do_id(tmp_path: Path) -> None:
    raw_dir, lake_dir = tmp_path / "raw", tmp_path / "lake"
    aux = raw_dir / "auxiliary-tables"
    aux.mkdir(parents=True)
    (aux / "PAIS_BLOCO.csv").write_text("CO_PAIS;CO_BLOCO\n105;1\n", encoding="latin-1")

    res = converter.convert(raw_dir, lake_dir)
    assert not res.errors, res.errors
    assert _aux_parquets(lake_dir) == ["pais_bloco.parquet"]
    # segunda rodada: em dia, sem reescrever
    again = converter.convert(raw_dir, lake_dir)
    assert again.converted == 0 and again.skipped == 1


def _grava_como_antes(
    lake_dir: Path, raw: Path, key: str, dataset_id: str = "auxiliary-tables"
) -> None:
    """Grava ``raw`` com a chave do nome do servidor, como a versão anterior fazia."""
    writer = LakeWriter(
        lake_dir / SOURCE_ID / "auxiliary-tables",
        DatasetDescriptor(
            source_id=SOURCE_ID,
            dataset_id=dataset_id,
            alias="auxiliary_tables",
            partition_keys=[],
            partition_types={},
        ),
    )
    with writer.session():
        writer.write_duckdb(
            raw,
            file_key_name=key,
            separator=";",
            encoding="latin-1",
            converter="comex-fetcher 2.8.1",
            **CSV_DIALECT,
        )


def test_auxiliar_com_chave_antiga_do_servidor_perde_o_parquet_antigo(
    tmp_path: Path,
) -> None:
    raw_dir, lake_dir = tmp_path / "raw", tmp_path / "lake"
    aux = raw_dir / "auxiliary-tables"
    aux.mkdir(parents=True)
    raw = aux / "PAIS.csv"
    raw.write_text(_PAIS, encoding="latin-1")
    _grava_como_antes(lake_dir, raw, "PAIS")
    assert _aux_parquets(lake_dir) == ["PAIS.parquet"]

    res = converter.convert(raw_dir, lake_dir)
    assert not res.errors, res.errors
    assert _aux_parquets(lake_dir) == ["pais.parquet"]
    assert len(res.warnings) == 1 and "PAIS.parquet" in res.warnings[0]
    assert scan_dataset(lake_dir / SOURCE_ID / "auxiliary-tables").collect().height == 2

    # segunda rodada: em dia, nada a remover
    again = converter.convert(raw_dir, lake_dir)
    assert again.converted == 0 and again.warnings == []
    assert _aux_parquets(lake_dir) == ["pais.parquet"]


def test_auxiliar_antigo_com_a_nova_em_dia_tambem_e_removido(tmp_path: Path) -> None:
    raw_dir, lake_dir = tmp_path / "raw", tmp_path / "lake"
    aux = raw_dir / "auxiliary-tables"
    aux.mkdir(parents=True)
    raw = aux / "PAIS.csv"
    raw.write_text(_PAIS, encoding="latin-1")
    assert not converter.convert(raw_dir, lake_dir).errors
    _grava_como_antes(lake_dir, raw, "PAIS")
    assert _aux_parquets(lake_dir) == ["PAIS.parquet", "pais.parquet"]

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 0 and res.skipped == 1
    assert _aux_parquets(lake_dir) == ["pais.parquet"]
    assert len(res.warnings) == 1


def test_auxiliar_so_sai_o_parquet_com_origem_do_nome_do_servidor(
    tmp_path: Path,
) -> None:
    raw_dir, lake_dir = tmp_path / "raw", tmp_path / "lake"
    aux = raw_dir / "auxiliary-tables"
    aux.mkdir(parents=True)
    raw = aux / "PAIS.csv"
    raw.write_text(_PAIS, encoding="latin-1")
    # mesma chave "PAIS", mas a origem é outro arquivo: fica
    outro = tmp_path / "outro" / "PAIS_extra.csv"
    outro.parent.mkdir()
    outro.write_text(_PAIS, encoding="latin-1")
    _grava_como_antes(lake_dir, outro, "PAIS")
    # outro dataset no rodapé, mesma origem: fica
    _grava_como_antes(lake_dir, raw, "PAIS_antigo", dataset_id="repetro")

    res = converter.convert(raw_dir, lake_dir)
    assert not res.errors, res.errors
    assert res.warnings == []
    assert _aux_parquets(lake_dir) == [
        "PAIS.parquet",
        "PAIS_antigo.parquet",
        "pais.parquet",
    ]


def test_aux_table_id_aceita_a_pasta_de_cima_como_resolve_dataset() -> None:
    assert aux_table_id("auxiliary-tables/PAIS.csv") == "pais"
    assert aux_table_id("auxiliary-tables/sub/PAIS.csv") == "pais"
    assert aux_table_id("raw/auxiliary-tables/PAIS.csv") == "pais"
    assert aux_table_id("tabelas_auxiliares_ncm_sh/x/NCM_SH.csv") == "sh"
    assert aux_table_id("auxiliary-tables/exp/PAIS.csv") is None
    assert aux_table_id("exp/sub/PAIS.csv") is None
    assert canonical_raw_rel("auxiliary-tables/sub/PAIS.csv") == (
        "auxiliary-tables/sub/pais.csv"
    )


def test_converter_datasets() -> None:
    assert converter.datasets() == ALL_DATASETS


def test_convert_end_to_end(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"

    # 1. Trade dataset (partitioned by ano)
    exp_dir = raw_dir / "exp"
    exp_dir.mkdir(parents=True)
    exp_csv = exp_dir / "exp_2023@20240315.csv"
    exp_csv.write_text(
        "CO_ANO;CO_MES;CO_NCM;CO_UNID;CO_PAIS;SG_UF_NCM;CO_VIA;CO_URF;QT_ESTAT;KG_LIQUIDO;VL_FOB\n"
        "2023;01;01012100;10;105;SP;01;0817600;100;500;12000\n"
        "2023;02;01012100;10;105;SP;01;0817600;200;1000;24000\n",
        encoding="latin-1",
    )

    # 2. Auxiliary table (unpartitioned)
    aux_dir = raw_dir / "auxiliary-tables"
    aux_dir.mkdir(parents=True)
    aux_csv = aux_dir / "ncm@20240315.csv"
    aux_csv.write_text(
        "CO_NCM;NO_NCM_POR\n01012100;Cavalos reprodutores de raca pura\n",
        encoding="latin-1",
    )

    res = converter.convert(raw_dir, lake_dir)
    assert not res.errors, res.errors
    assert res.converted == 2
    assert res.skipped == 0

    # Verify exp dataset in lake
    exp_lake = lake_dir / SOURCE_ID / "exp"
    assert check_dataset(exp_lake) == []
    df_exp = scan_dataset(exp_lake).collect()
    assert df_exp.height == 2
    assert "ano" in df_exp.columns
    assert df_exp["ano"][0] == 2023
    assert "valor_fob_usd" in df_exp.columns

    # Verify auxiliary table in lake
    aux_lake = lake_dir / SOURCE_ID / "auxiliary-tables"
    assert check_dataset(aux_lake) == []
    df_aux = scan_dataset(aux_lake).collect()
    assert df_aux.height == 1
    assert "codigo_ncm" in df_aux.columns

    # Second pass skips
    res2 = converter.convert(raw_dir, lake_dir)
    assert not res2.errors
    assert res2.converted == 0
    assert res2.skipped == 2


def test_cli_convert(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"

    exp_dir = raw_dir / "exp"
    exp_dir.mkdir(parents=True)
    exp_csv = exp_dir / "exp_2024@20240501.csv"
    exp_csv.write_text(
        "CO_ANO;CO_MES;CO_NCM;VL_FOB\n2024;05;01012100;5000\n",
        encoding="latin-1",
    )

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["convert", "-i", str(raw_dir), "--lake", str(lake_dir), "--dataset", "exp"],
    )
    assert result.exit_code == 0
    assert (lake_dir / SOURCE_ID / "exp").exists()


def test_convert_nbm_and_code_columns(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"

    nbm_dir = raw_dir / "exp-nbm"
    nbm_dir.mkdir(parents=True)
    nbm_csv = nbm_dir / "exp-nbm_1994@19950201.csv"
    nbm_csv.write_text(
        "CO_ANO;CO_MES;CO_NBM;CO_PAIS;SG_UF_NBM;VL_FOB\n1994;07;01010101;105;SP;8500\n",
        encoding="latin-1",
    )

    res = converter.convert(raw_dir, lake_dir, datasets=["exp-nbm"])
    assert not res.errors, res.errors
    assert res.converted == 1

    nbm_lake = lake_dir / SOURCE_ID / "exp-nbm"
    assert check_dataset(nbm_lake) == []
    df = scan_dataset(nbm_lake).collect()
    assert df.height == 1
    assert df["ano"][0] == 1994
    assert df["codigo_nbm"][0] == "01010101"


def test_reject_soft_206_php(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"

    exp_dir = raw_dir / "exp"
    exp_dir.mkdir(parents=True)
    bad_csv = exp_dir / "exp_1999@20200101.csv"
    bad_csv.write_text(
        "<?php\n/** Joomla CMS Error Page */\necho 'Not Found';\n",
        encoding="latin-1",
    )

    res = converter.convert(raw_dir, lake_dir, datasets=["exp"])
    assert len(res.errors) == 1
    assert "soft-206" in res.errors[0]
    assert res.converted == 0


def test_convert_canonical_alias(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"

    exp_dir = raw_dir / "exp"
    exp_dir.mkdir(parents=True)
    exp_csv = exp_dir / "exp_2022@20230101.csv"
    exp_csv.write_text(
        "CO_ANO;CO_MES;CO_NCM;VL_FOB\n2022;03;01012100;1000\n",
        encoding="latin-1",
    )

    res = converter.convert(raw_dir, lake_dir, datasets=["trade_exp_ncm"])
    assert not res.errors, res.errors
    assert res.converted == 1


def test_convert_unknown_dataset_comex(tmp_path: Path) -> None:
    res = converter.convert(tmp_path, tmp_path, datasets=["nao_existe_xyz"])
    assert len(res.errors) == 1
    assert "dataset desconhecido: nao_existe_xyz" in res.errors[0]


def test_inventory_comex(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    exp_dir = raw_dir / "exp"
    exp_dir.mkdir()
    (exp_dir / "exp_2023@20240101.csv").write_text("a;b\n")
    (raw_dir / "doc.pdf").write_text("dummy")

    planned = converter.inventory(raw_dir)
    assert len(planned) == 2
    datasets = {p.path.name: (p.dataset, p.skip_reason) for p in planned}
    assert datasets["exp_2023@20240101.csv"] == ("exp", None)
    assert datasets["doc.pdf"] == (None, "nao_tabular")


_NCM_HEAD = '"CO_NCM";"CO_UNID";"NO_NCM_POR"\n'
_NCM_GOOD = "".join(f'"{i:08d}";"10";"Desc {i}"\n' for i in range(3000))


def test_csv_with_unclosed_quote_keeps_every_line(tmp_path: Path) -> None:
    """Aspa que abre e não fecha (ncm@20261006.csv) não pode derrubar o arquivo."""
    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    bad = (
        _NCM_HEAD
        + _NCM_GOOD
        + '"99999999";"10";"Cavalo\n'  # aspa aberta, nunca fechada
        + '"99999998";"10";"Cavalo "puro" sangue"\n'  # aspas no meio do texto
        + '"99999997";"10";"Tubo de 5" de diametro"\n'
        + '"99999996";"10";"Normal"\n'
    )
    (aux / "ncm@20261006.csv").write_bytes(bad.encode("latin-1"))
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert (res.converted, res.errors) == (1, [])
    dataset = tmp_path / "lake" / SOURCE_ID / "auxiliary-tables"
    assert check_dataset(dataset) == []
    df = scan_dataset(dataset).collect()
    assert df.height == 3004  # nenhuma linha perdida nem unida
    by_code = dict(zip(df["codigo_ncm"], df["nome_ncm"], strict=True))
    assert by_code["99999999"] == "Cavalo"
    assert by_code["99999998"] == 'Cavalo "puro" sangue'
    assert by_code["99999997"] == 'Tubo de 5" de diametro'
    assert by_code["99999996"] == "Normal"


def test_csv_com_quebra_de_linha_no_texto_e_um_registro_so(tmp_path: Path) -> None:
    """Campo que continua na linha seguinte (ncm@20261204.csv) não vira outra linha."""
    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    bad = (
        _NCM_HEAD
        + _NCM_GOOD
        + '"99999999";"10";"\r\nOther palm oils"\r\n'  # só a aspa de abertura
        + '"99999998";"10";"Hilado \r\r\ncrudo; sencillo \r\r\ntorsion"\r\n'
        + '"99999997";"10";"Cavalo\n'  # aspa que nunca fecha
        + '"99999996";"10";"Normal"\n'
    )
    (aux / "ncm@20261204.csv").write_bytes(bad.encode("latin-1"))

    res = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (res.converted, res.errors) == (1, [])
    df = scan_dataset(tmp_path / "lake" / SOURCE_ID / "auxiliary-tables").collect()
    assert df.height == 3004
    nomes = dict(zip(df["codigo_ncm"], df["nome_ncm"], strict=True))
    assert nomes["99999999"] == "Other palm oils"
    assert nomes["99999998"].split() == "Hilado crudo; sencillo torsion".split()
    assert nomes["99999997"] == "Cavalo"
    assert nomes["99999996"] == "Normal"


def test_auxiliares_gravadas_antes_da_correcao_sao_reconvertidas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from comex_fetcher import lake as lake_mod

    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    (aux / "ncm@20261204.csv").write_text(_NCM_HEAD + _NCM_GOOD, encoding="latin-1")
    with monkeypatch.context() as m:
        m.setattr(lake_mod, "REVISAO_DO_CONVERSOR", {})
        assert converter.convert(tmp_path / "raw", tmp_path / "lake").converted == 1
    assert converter.convert(tmp_path / "raw", tmp_path / "lake").converted == 1
    assert converter.convert(tmp_path / "raw", tmp_path / "lake").skipped == 1


def test_repair_csv_quotes_line() -> None:
    from comex_fetcher.lake import _repair_quotes_line as fix

    assert fix('"a";"b"') == '"a";"b"'
    assert fix('"a";"b') == '"a";"b"'
    assert fix('"a";"x"y"z";"c"') == '"a";"x""y""z";"c"'
    assert fix('"a";"q""r";"c"') == '"a";"q""r";"c"'
    assert fix('1;"a;b";') == '1;"a;b";'
    assert fix('x"y;z') == 'x"y;z'


def test_sh_csv_com_ponto_e_virgula_e_aspas_no_texto(tmp_path: Path) -> None:
    """Texto com ``;`` e aspas dobradas fica numa só célula (tabela ``sh``)."""
    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    head = '"CO_SH6";"NO_SH6_ING";"CO_SH2";"NO_SH2_ING"\n'
    corpo = "".join(f'"{i:06d}";"Item {i}";"01";"Animais"\n' for i in range(3000))
    corpo += (
        '"010110";"Pure-bred ""gallipavos"" horses";"01";'
        '"Live animals; Animal products"\n'
        '"010111";"Outro";"01";"Live animals; Animal products"\n'
        # aspa solta no meio do texto, como no arquivo real
        '"010112";"Paineis oriented strand board" (OSB)";"01";"Animais"\n'
    )
    (aux / "sh@20261006.csv").write_bytes((head + corpo).encode("latin-1"))
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert (res.converted, res.errors) == (1, [])
    df = scan_dataset(tmp_path / "lake" / SOURCE_ID / "auxiliary-tables").collect()
    # O dataset tem um contrato só: as colunas das outras tabelas ficam nulas.
    preenchidas = [c for c in df.columns if df[c].null_count() < df.height]
    assert preenchidas == [
        "codigo_sh6",
        "nome_sh6_ingles",
        "codigo_sh2",
        "nome_sh2_ingles",
    ]
    assert df.height == 3003
    linha = df.filter(pl.col("codigo_sh6") == "010110").row(0, named=True)
    assert linha["nome_sh6_ingles"] == 'Pure-bred "gallipavos" horses'
    assert linha["nome_sh2_ingles"] == "Live animals; Animal products"
    assert not any(c.startswith("column") for c in df.columns)
    assert not df["nome_sh2_ingles"].str.starts_with('"').any()


def test_codigos_das_abas_do_xlsx_ficam_texto_como_no_csv(tmp_path: Path) -> None:
    import xlsxwriter

    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    wb = xlsxwriter.Workbook(aux / "tabelas-auxiliares@20261006.xlsx")
    ws = wb.add_worksheet("SIIT")
    ws.write_row(0, 0, ["CO_SIIT", "NO_SIIT", "CO_PAIS_ISON3"])
    ws.write_row(1, 0, [1, "Alimentos", 76])  # números, como no Excel real
    wb.close()
    (aux / "siit@20261006.csv").write_bytes(
        '"CO_SIIT";"NO_SIIT"\n"1";"Alimentos"\n'.encode("latin-1")
    )
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert (res.converted, res.errors) == (2, [])
    dataset = tmp_path / "lake" / SOURCE_ID / "auxiliary-tables"
    aba = pl.read_parquet(dataset / "tabelas-auxiliares__siit.parquet")
    csv = pl.read_parquet(dataset / "siit.parquet")
    assert aba.schema["codigo_siit"] == csv.schema["codigo_siit"] == pl.String
    assert aba.schema["codigo_pais_iso_numerico"] == pl.String
    assert aba["codigo_siit"][0] == "1"


def test_csv_com_aspa_solta_na_amostra_e_reparado_sem_perder_linha(
    tmp_path: Path,
) -> None:
    """Com quote/escape fixos a aspa solta derruba a detecção do DuckDB."""
    aux = tmp_path / "raw" / "auxiliary-tables"
    aux.mkdir(parents=True)
    linhas = [f'"{9000 + i}";"Item {i}";"x"\n' for i in range(60)]
    linhas[1] = '"9001";"Paineis oriented strand board" (OSB)";"x"\n'
    (aux / "ppe@20261006.csv").write_bytes(
        ('"CO_PPE";"NO_PPE";"NO_PPE_ING"\n' + "".join(linhas)).encode("latin-1")
    )
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert (res.converted, res.errors) == (1, [])
    df = scan_dataset(tmp_path / "lake" / SOURCE_ID / "auxiliary-tables").collect()
    assert df.height == 60
    assert df.filter(pl.col("codigo_ppe") == "9001")["nome_ppe"][0] == (
        'Paineis oriented strand board" (OSB)'
    )


_MUN_HEADER = "CO_ANO;CO_MES;SH4;CO_PAIS;SG_UF_MUN;CO_MUN;KG_LIQUIDO;VL_FOB\n"
_NBM_HEADER = "CO_ANO;CO_MES;CO_NBM;CO_PAIS;SG_UF_NBM;VL_FOB\n"


def test_server_names_do_not_duplicate_partitions(tmp_path: Path) -> None:
    """Nome do servidor ao lado da versão carimbada: um Parquet por partição."""
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"
    mun = raw_dir / "exp-mun"
    nbm = raw_dir / "exp-nbm"
    mun.mkdir(parents=True)
    nbm.mkdir(parents=True)
    row_2023 = "2023;01;0101;105;SP;3550308;10;1000\n"
    # 2023: bruto do servidor e o mesmo bruto carimbado pelo fetcher
    (mun / "EXP_2023_MUN.csv").write_text(_MUN_HEADER + row_2023, encoding="latin-1")
    (mun / "exp-mun_2023@20240315.csv").write_text(
        _MUN_HEADER + row_2023, encoding="latin-1"
    )
    # 2024: só o nome do servidor
    (mun / "EXP_2024_MUN.csv").write_text(
        _MUN_HEADER + "2024;02;0101;105;SP;3550308;20;2000\n", encoding="latin-1"
    )
    # NBM fora do lugar (cópia dentro da pasta municipal) e no lugar certo
    nbm_body = _NBM_HEADER + "1994;07;01010101;105;SP;8500\n"
    (mun / "EXP_1994_NBM.csv").write_text(nbm_body, encoding="latin-1")
    (nbm / "EXP_1994_NBM.csv").write_text(nbm_body, encoding="latin-1")

    res = converter.convert(raw_dir, lake_dir, datasets=["exp-mun", "exp-nbm"])
    assert not res.errors, res.errors
    assert res.converted == 3  # mun 2023 (carimbado), mun 2024, nbm 1994
    assert res.skipped == 2  # mun 2023 do servidor e o NBM fora do lugar

    mun_lake = lake_dir / SOURCE_ID / "exp-mun"
    assert check_dataset(mun_lake) == []
    assert sorted(p.parent.name for p in mun_lake.rglob("*.parquet")) == [
        "ano=2023",
        "ano=2024",
    ]
    df = scan_dataset(mun_lake).collect().sort("ano")
    assert df["ano"].to_list() == [2023, 2024]
    assert df["valor_fob_usd"].to_list() == [1000, 2000]

    nbm_lake = lake_dir / SOURCE_ID / "exp-nbm"
    df_nbm = scan_dataset(nbm_lake).collect()
    assert df_nbm["ano"].to_list() == [1994]

    res2 = converter.convert(raw_dir, lake_dir, datasets=["exp-mun", "exp-nbm"])
    assert not res2.errors, res2.errors
    assert res2.converted == 0
