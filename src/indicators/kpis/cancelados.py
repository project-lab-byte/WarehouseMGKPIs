"""Indicador de Cancelados: regras de negócio (base tratada) e cálculos.

Regras aprovadas: docs/superpowers/specs/2026-12-04-indicador-cancelados-design.md (R2–R13).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from indicators.kpis.motivos import Regra, categorizar_motivo
from indicators.sources.wms_controle_nf import LeituraWMS

FAIXAS = ["D0", "D1", "D2", "D3", "D4", "D5+"]
SLA = 2.0
INICIO = pd.Timestamp("2026-03-01")
DEPOSITANTE = "SPRINGER CARRIER LTDA"
DIAS_MATURACAO = 14
CATEGORIA_TESTE = "Teste"
FATOR_EVENTO = 15  # evento = dia com cancelamentos > mediana + 15 × MAD (desvio absoluto mediano)

COLUNAS_BASE = ["id", "canal", "canal_codigo", "cadastro_dt", "cancelamento_dt", "cancelado", "dias", "faixa",
                "motivo_cat", "mes", "semana", "dia_cancelamento"]


@dataclass
class BasePedidos:
    pedidos: pd.DataFrame
    data_ref: pd.Timestamp
    exclusoes: dict[str, int] = field(default_factory=dict)


def _faixa(dias: int) -> str:
    return "D5+" if dias >= 5 else f"D{dias}"


def montar_base(leitura: LeituraWMS, regras: list[Regra]) -> BasePedidos:
    df = leitura.df
    exclusoes: dict[str, int] = {}

    def filtrar(chave: str, manter: pd.Series) -> pd.DataFrame:
        exclusoes[chave] = int((~manter).sum())
        return df[manter]

    df = filtrar("outro_depositante", df["Depositante"].str.strip().eq(DEPOSITANTE))
    hoje = pd.Timestamp.today().normalize()
    datas = pd.concat([df["cadastro_dt"], df["cancelamento_dt"]]).dropna()
    datas = datas[datas.dt.normalize() <= hoje]  # data digitada errada no futuro não define a referência
    data_ref = datas.max().normalize() if len(datas) else hoje
    df = filtrar("entrada", df["Tipo"].str.strip().eq("SAIDA"))
    df = filtrar("sem_canal", df["Classificação Tipo Pedido"].str.strip().ne(""))
    df = filtrar("cadastro_invalido", df["cadastro_dt"].notna())
    df = filtrar("antes_inicio", df["cadastro_dt"] >= INICIO)

    cancelado = df["Status"].str.strip().eq("CANCELADO")
    motivo_cat = pd.Series(
        np.where(cancelado, df["Motivo de Cancelamento"].map(lambda t: categorizar_motivo(t, regras)), None),
        index=df.index, dtype=object,
    )
    df = filtrar("teste", motivo_cat.ne(CATEGORIA_TESTE))
    cancelado, motivo_cat = cancelado[df.index], motivo_cat[df.index]

    dias = (df["cancelamento_dt"].dt.normalize() - df["cadastro_dt"].dt.normalize()).dt.days.astype("Int64")
    valido = cancelado & dias.notna() & (dias >= 0)
    exclusoes["cancelado_data_invalida"] = int((cancelado & ~valido).sum())
    dias = dias.where(valido)

    classif = df["Classificação Tipo Pedido"].str.strip()
    partes = classif.str.split(" - ", n=1)
    tem_hifen = partes.str.len() == 2
    iso = df["cadastro_dt"].dt.isocalendar()

    pedidos = pd.DataFrame({
        "id": df["idNotaFiscal"],
        "canal": np.where(tem_hifen, partes.str[1].str.strip(), classif),
        "canal_codigo": np.where(tem_hifen, partes.str[0].str.strip(), classif),
        "cadastro_dt": df["cadastro_dt"],
        "cancelamento_dt": df["cancelamento_dt"].where(cancelado),
        "cancelado": cancelado.astype(bool),
        "dias": dias,
        "faixa": pd.Series([_faixa(int(d)) if pd.notna(d) else None for d in dias], index=df.index, dtype=object),
        "motivo_cat": motivo_cat,
        "mes": df["cadastro_dt"].dt.strftime("%Y-%m"),
        "semana": iso["year"].astype(str) + "-W" + iso["week"].astype(int).map("{:02d}".format).astype(str),
        "dia_cancelamento": pd.Series(
            [t.date() if pd.notna(t) and v else None for t, v in zip(df["cancelamento_dt"], valido)],
            index=df.index, dtype=object),
    }).reset_index(drop=True)
    return BasePedidos(pedidos=pedidos[COLUNAS_BASE], data_ref=data_ref, exclusoes=exclusoes)


# ---------------------------------------------------------------- cálculos
def _taxa(cancelados: int, pedidos: int) -> float:
    return round(cancelados / pedidos * 100, 2) if pedidos else 0.0


def _provisorio(mes: str, data_ref: pd.Timestamp) -> bool:
    fim = pd.Period(mes, "M").end_time.normalize()
    return bool(fim + pd.Timedelta(days=DIAS_MATURACAO) > data_ref)


def _cancelados_validos(b: BasePedidos) -> pd.DataFrame:
    p = b.pedidos
    return p[p["cancelado"] & p["faixa"].notna()]


def taxa_mensal(b: BasePedidos) -> list[dict]:
    p = b.pedidos
    out = []
    for mes, g in p.groupby("mes", sort=True):
        ped, canc = len(g), int(g["cancelado"].sum())
        taxa = _taxa(canc, ped)
        out.append({"mes": mes, "pedidos": ped, "cancelados": canc, "taxa": taxa, "acima_sla": taxa > SLA,
                    "provisorio": _provisorio(mes, b.data_ref)})
    return out


def faixas_por_periodo(b: BasePedidos, periodo: str) -> list[dict]:
    c = _cancelados_validos(b)
    chave = {"mes": c["mes"], "semana": c["semana"], "dia": c["cadastro_dt"].dt.strftime("%Y-%m-%d")}[periodo]
    out = []
    for valor, g in c.groupby(chave, sort=True):
        cont = g["faixa"].value_counts()
        total = len(g)
        linha = {"periodo": valor, "total": total}
        linha.update({f: int(cont.get(f, 0)) for f in FAIXAS})
        linha["pct"] = {f: _taxa(linha[f], total) for f in FAIXAS}
        out.append(linha)
    return out


def por_canal(b: BasePedidos) -> list[dict]:
    p = b.pedidos
    out = []
    for canal, g in p.groupby("canal"):
        mensal = [{"mes": m, "pedidos": len(gm), "cancelados": int(gm["cancelado"].sum()),
                   "taxa": _taxa(int(gm["cancelado"].sum()), len(gm))} for m, gm in g.groupby("mes", sort=True)]
        canc = int(g["cancelado"].sum())
        out.append({"canal": canal, "pedidos": len(g), "cancelados": canc, "taxa": _taxa(canc, len(g)),
                    "mensal": mensal})
    return sorted(out, key=lambda r: (-r["pedidos"], r["canal"]))


def por_motivo(b: BasePedidos) -> list[dict]:
    c = b.pedidos[b.pedidos["cancelado"]]
    total = len(c)
    out = []
    for motivo, g in c.groupby("motivo_cat"):
        out.append({"motivo": motivo, "qtd": len(g), "pct": _taxa(len(g), total),
                    "mensal": [{"mes": m, "qtd": len(gm)} for m, gm in g.groupby("mes", sort=True)]})
    return sorted(out, key=lambda r: (-r["qtd"], r["motivo"]))


def diario(b: BasePedidos) -> list[dict]:
    dias = b.pedidos["dia_cancelamento"].dropna()
    if dias.empty:
        return []
    cont = pd.Series(pd.to_datetime(dias)).value_counts().sort_index()
    idx = pd.date_range(cont.index.min(), cont.index.max(), freq="D")
    serie = cont.reindex(idx, fill_value=0)
    positivos = serie[serie > 0]
    med = float(positivos.median())
    mad = float((positivos - med).abs().median())
    limite = med + FATOR_EVENTO * mad if mad > 0 else 5 * med
    return [{"dia": d.strftime("%Y-%m-%d"), "qtd": int(q), "evento": bool(q > limite)} for d, q in serie.items()]


def resumo(b: BasePedidos) -> dict:
    p = b.pedidos
    c = _cancelados_validos(b)
    ped, canc = len(p), int(p["cancelado"].sum())
    meses = taxa_mensal(b)
    fechados = [m for m in meses if not m["provisorio"]]
    dias = c["dias"].astype(float)
    return {
        "pedidos": ped,
        "cancelados": canc,
        "taxa": _taxa(canc, ped),
        "ate_d1_pct": _taxa(int(c["faixa"].isin(["D0", "D1"]).sum()), len(c)),
        "mediana_dias": round(float(dias.median()), 2) if len(c) else 0.0,
        "p90_dias": round(float(dias.quantile(0.9)), 2) if len(c) else 0.0,
        "meses_fora_sla": sum(m["acima_sla"] for m in fechados),
        "meses_fechados": len(fechados),
        "data_ref": b.data_ref.strftime("%Y-%m-%d"),
    }
