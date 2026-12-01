"""O build abre uma conexão DuckDB por dataset, não uma por arquivo."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
duckdb = pytest.importorskip("duckdb")

from comex_fetcher.lake import converter  # noqa: E402

_EXP = (
    "CO_ANO;CO_MES;CO_NCM;CO_UNID;CO_PAIS;SG_UF_NCM;CO_VIA;CO_URF;QT_ESTAT;"
    "KG_LIQUIDO;VL_FOB\n{ano};01;01012100;10;105;SP;01;0817600;100;500;12000\n"
)
_NBM = "CO_ANO;CO_MES;CO_NBM;CO_PAIS;SG_UF_NBM;VL_FOB\n{ano};07;01010101;105;SP;8500\n"


def test_uma_conexao_por_dataset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = tmp_path / "raw"
    (raw / "exp").mkdir(parents=True)
    (raw / "exp-nbm").mkdir()
    for ano in (2021, 2022, 2023):
        (raw / "exp" / f"exp_{ano}@20240315.csv").write_text(
            _EXP.format(ano=ano), encoding="latin-1"
        )
    for ano in (1993, 1994):
        (raw / "exp-nbm" / f"exp-nbm_{ano}@19950201.csv").write_text(
            _NBM.format(ano=ano), encoding="latin-1"
        )
    lake = tmp_path / "lake"

    conexoes: list[int] = []
    real = duckdb.connect

    def espiao(*args, **kwargs):
        conexoes.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(duckdb, "connect", espiao)

    res = converter.convert(raw, lake)

    assert res.errors == []
    assert res.converted == 5
    # Sem sessão seriam 5 (uma por arquivo); com ela, uma por dataset.
    assert len(conexoes) == 2
