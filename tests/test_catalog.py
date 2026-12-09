"""Catálogo do COMEX: grupos de comércio e tabelas, apelidos e entradas.

O catálogo é estático em ``catalog.GROUPS`` (com o ano corrente calculado a cada
listagem para os arquivos de comércio). Os testes travam a estrutura e a cobertura
dos grupos, sem rede; o conteúdo do ``list`` e a marca de ano pendente têm testes
próprios.
"""

from __future__ import annotations

import datetime as dt

import pytest

from comex_fetcher import catalog
from comex_fetcher.catalog import GROUP_ALIASES, GROUPS, list_datasets
from comex_fetcher.constants import TABLES

_TODAY = dt.date(2026, 12, 9)


def test_groups_declarados_com_nome() -> None:
    for key, info in GROUPS.items():
        assert info["name"], f"{key}: grupo sem nome"


def test_apelidos_cobrem_todos_os_grupos() -> None:
    cobertos = [g for grupos in GROUP_ALIASES.values() for g in grupos]
    assert len(cobertos) == len(set(cobertos)), "grupo em mais de um apelido"
    assert set(cobertos) == set(GROUPS)


def test_list_datasets_cobre_todos_os_grupos() -> None:
    entradas = list_datasets(today=_TODAY)
    assert {e["group"] for e in entradas} == set(GROUPS)
    ids = [e["id"] for e in entradas]
    assert len(ids) == len(set(ids)), "id duplicado no catálogo"


def test_entradas_de_comercio_tem_ano_e_url_https() -> None:
    for group in ("trade-exp", "trade-imp", "trade-exp-mun", "trade-imp-mun"):
        entradas = list_datasets(group, today=_TODAY)
        assert entradas, group
        assert all(e["url"].startswith("https://") for e in entradas)
        assert all(e["ext"] == "csv" for e in entradas)
        assert [e["year"] for e in entradas] == list(range(1997, 2027))


def test_entradas_nbm_cobrem_1989_a_1996() -> None:
    for group in ("trade-exp-nbm", "trade-imp-nbm"):
        entradas = list_datasets(group, today=_TODAY)
        assert [e["year"] for e in entradas] == list(range(1989, 1997))


def test_tabelas_auxiliares_saem_do_declarado() -> None:
    entradas = list_datasets("auxiliary", today=_TODAY)
    assert {e["id"] for e in entradas} == set(TABLES)
    assert all(e.get("is_table") for e in entradas)
    assert all("year" not in e for e in entradas)


def test_apelido_trade_concatena_os_seis_grupos() -> None:
    via_apelido = list_datasets("trade", today=_TODAY)
    via_grupos = [
        e
        for group in GROUP_ALIASES["trade"]
        for e in list_datasets(group, today=_TODAY)
    ]
    assert via_apelido == via_grupos


def test_grupo_desconhecido_levanta_value_error() -> None:
    with pytest.raises(ValueError, match="Unknown group"):
        list_datasets("nao-existe", today=_TODAY)


def test_ano_corrente_e_calculado_na_listagem() -> None:
    assert (
        catalog.list_datasets("trade-exp", today=dt.date(2027, 1, 1))[-1]["year"]
        == 2027
    )
    assert list_datasets("trade-exp", today=dt.date(2026, 1, 1))[-1]["year"] == 2026


def test_ano_nbm_nao_depende_da_data() -> None:
    assert list_datasets("trade-exp-nbm", today=_TODAY) == list_datasets(
        "trade-exp-nbm", today=dt.date(2030, 1, 1)
    )
