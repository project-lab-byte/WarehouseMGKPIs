"""KPIs de Recebimento calculados a partir do histórico (data/historico).

Só saem números agregados: nada de NF, chave de acesso ou fornecedor por linha (o site é público).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

from indicators.paths import RAIZ_PROJETO

CONFIG_PADRAO = RAIZ_PROJETO / "config" / "recebimento.yaml"
ORIGEM_IMPORTACAO = "Import"
ORIGEM_FORNECEDOR = "Domestic suppliers"
ORIGEM_OUTRA_TRANSF = "Other transfers"
ESTAGIOS_IMPORTACAO = ["Pre-shipment", "In transit", "At port", "Customs (DI filed)", "Released", "Picked up"]


@dataclass
class Regras:
    versao: str
    tarifa_m3: float
    iss_pct: float
    lado_min: float
    lado_max: float
    centros_cd: dict[str, str]
    centros_importacao: dict[str, str]
    origem_por_uf: dict[str, str]
    aging_faixas: list[int]
    semanas_previsao: int

    @property
    def tarifa_com_iss(self) -> float:
        return self.tarifa_m3 * (1 + self.iss_pct / 100)


def carregar_regras(caminho: Path = CONFIG_PADRAO) -> Regras:
    c = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    return Regras(
        versao=str(c["versao_regras"]), tarifa_m3=float(c["custo"]["tarifa_m3"]),
        iss_pct=float(c["custo"].get("iss_pct") or 0), lado_min=float(c["cubagem"]["lado_min_mm"]),
        lado_max=float(c["cubagem"]["lado_max_mm"]), centros_cd={str(k): v for k, v in c["centros_cd"].items()},
        centros_importacao={str(k): str(v) for k, v in c["centros_importacao"].items()},
        origem_por_uf={str(k): v for k, v in c["origem_por_uf"].items()},
        aging_faixas=list(c["aging_faixas"]), semanas_previsao=int(c["semanas_previsao"]),
    )


def _semana(datas: pd.Series) -> pd.Series:
    iso = datas.dt.isocalendar()
    return iso["year"].astype(str) + "-W" + iso["week"].astype(int).map("{:02d}".format).astype(str)


def _ultimo_snapshot(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "_dia_extracao" not in df:
        return df
    return df[df["_dia_extracao"] == df["_dia_extracao"].max()]


def _r(v, casas=2):
    return None if v is None or pd.isna(v) else round(float(v), casas)


# --------------------------------------------------------------------------- cubagem

def cubagem_por_material(embalagem: pd.DataFrame, regras: Regras) -> pd.DataFrame:
    """Uma embalagem por produto: ativa, fator 1 e com medidas válidas. Devolve material → m³ por unidade."""
    if embalagem.empty:
        return pd.DataFrame(columns=["material", "m3_unit"])
    e = embalagem.copy()
    lados = e[["altura_mm", "largura_mm", "comprimento_mm"]].astype(float)
    e["valida"] = lados.ge(regras.lado_min).all(axis=1) & lados.le(regras.lado_max).all(axis=1)
    e["m3_unit"] = lados.prod(axis=1) / 1_000_000_000
    e["_prio"] = (e["ativo"].eq("S").astype(int) * 2 + e["fator_conversao"].fillna(1).eq(1).astype(int))
    e = e[e["valida"]].sort_values(["codigo_produto", "_prio"], ascending=[True, False])
    e = e.drop_duplicates("codigo_produto")
    return e.rename(columns={"codigo_produto": "material"})[["material", "m3_unit"]].reset_index(drop=True)


# --------------------------------------------------------------------------- realizado (ZMM336)

def origem_recebimento(r: pd.DataFrame, regras: Regras) -> pd.Series:
    uf = r["chave_acesso"].astype("string").str[:2]
    transf = r["fornecedor"].astype("string").str.match(r"^B\d+$").fillna(False)
    origem = pd.Series(ORIGEM_FORNECEDOR, index=r.index, dtype=object)
    origem[transf] = uf[transf].map(regras.origem_por_uf).fillna(ORIGEM_OUTRA_TRANSF)
    origem[r["centro"].isin(regras.centros_importacao.keys())] = ORIGEM_IMPORTACAO
    return origem


def base_realizado(zmm336: pd.DataFrame, embalagem: pd.DataFrame, regras: Regras) -> pd.DataFrame:
    if zmm336.empty:
        return pd.DataFrame(columns=["dia", "semana", "mes", "origem", "centro", "chave_acesso", "material",
                                     "unidades", "m3", "coberto"])
    r = zmm336.copy()
    r["origem"] = origem_recebimento(r, regras)
    cub = cubagem_por_material(embalagem, regras)
    r = r.merge(cub, on="material", how="left")
    r["unidades"] = r["quantidade"].astype(float)
    r["coberto"] = r["m3_unit"].notna()
    r["m3"] = (r["m3_unit"] * r["unidades"]).astype(float)
    r["dia"] = r["data_lancamento"].dt.strftime("%Y-%m-%d")
    r["semana"] = _semana(r["data_lancamento"])
    r["mes"] = r["data_lancamento"].dt.strftime("%Y-%m")
    centro_cd = r["centro"].map(lambda c: regras.centros_importacao.get(c, c))
    r["centro"] = centro_cd.map(regras.centros_cd).fillna(centro_cd)
    return r


def agregar_realizado(b: pd.DataFrame, por: list[str], regras: Regras) -> list[dict]:
    if b.empty:
        return []
    saida = []
    for chave, g in b.groupby(por, sort=True):
        chave = chave if isinstance(chave, tuple) else (chave,)
        und_cob = g.loc[g["coberto"], "unidades"].sum()
        m3 = g["m3"].sum()
        custo = m3 * regras.tarifa_com_iss
        saida.append({
            **dict(zip(por, chave)),
            "nfs": int(g["chave_acesso"].nunique()),
            "itens": len(g),
            "unidades": _r(g["unidades"].sum(), 0),
            "m3": _r(m3, 3),
            "custo": _r(custo),
            "custo_por_unidade": _r(custo / und_cob) if und_cob else None,
            "cobertura_cubagem_pct": _r(100 * und_cob / g["unidades"].sum()) if g["unidades"].sum() else None,
        })
    return saida


# --------------------------------------------------------------------------- em trânsito (ZMM213)

def rotulos_aging(faixas: list[int]) -> list[str]:
    inicios = [0, *[f + 1 for f in faixas[:-1]]]
    return [f"{a}-{b}" for a, b in zip(inicios, faixas)] + [f">{faixas[-1]}"]


def faixa_aging(dias: pd.Series, faixas: list[int]) -> pd.Series:
    return pd.cut(dias, bins=[-1, *faixas, float("inf")], labels=rotulos_aging(faixas)).astype(object)


def transito(zmm213: pd.DataFrame, regras: Regras) -> dict:
    t = _ultimo_snapshot(zmm213)
    if t.empty:
        return {"data_foto": None, "nfs": 0, "valor": 0, "faixas": [], "por_origem": [], "por_centro": []}
    t = t.copy()
    t["origem"] = t["chave_acesso"].astype("string").str[:2].map(regras.origem_por_uf).fillna(ORIGEM_OUTRA_TRANSF)
    t["centro"] = t["centro_receptor"].map(regras.centros_cd).fillna(t["centro_receptor"])
    t["faixa"] = faixa_aging(t["aging"].astype(float), regras.aging_faixas)
    rotulos = rotulos_aging(regras.aging_faixas)

    def por(col):
        out = []
        for k, g in t.groupby(col, sort=True):
            out.append({col: k, "nfs": len(g), "valor": _r(g["valor_total_nf"].sum()),
                        "faixas": {f: int((g["faixa"] == f).sum()) for f in rotulos}})
        return out

    return {
        "data_foto": t["_dia_extracao"].max().date().isoformat(),
        "nfs": len(t),
        "valor": _r(t["valor_total_nf"].sum()),
        "aging_mediano": _r(t["aging"].median(), 0),
        "acima_90": int((t["aging"] > 90).sum()),
        "faixas": [{"faixa": f, "nfs": int((t["faixa"] == f).sum()),
                    "valor": _r(t.loc[t["faixa"] == f, "valor_total_nf"].sum())} for f in rotulos],
        "por_origem": por("origem"),
        "por_centro": por("centro"),
    }


# --------------------------------------------------------------------------- importação (ZMM067)

def estagio_importacao(z: pd.DataFrame) -> pd.Series:
    e = pd.Series(ESTAGIOS_IMPORTACAO[0], index=z.index, dtype=object)
    for col, nome in [("conf_embarque", 1), ("conf_chegada", 2), ("conf_registro_di", 3),
                      ("liberacao_final", 4), ("retirada_porto", 5)]:
        e[z[col].notna()] = ESTAGIOS_IMPORTACAO[nome]
    return e


def importacao(zmm067: pd.DataFrame, regras: Regras) -> dict:
    z = _ultimo_snapshot(zmm067)
    if z.empty:
        return {"data_foto": None, "estagios": [], "previsao_semanal": [], "atrasados": {}, "sem_data": {}}
    z = z.copy()
    z["estagio"] = estagio_importacao(z)
    cd = z["centro"].map(regras.centros_importacao).fillna(z["centro"])
    z["centro_cd"] = cd.map(regras.centros_cd).fillna(cd)
    foto = z["_dia_extracao"].max()
    estagios = [{"estagio": s, "itens": int((z["estagio"] == s).sum()),
                 "unidades": _r(z.loc[z["estagio"] == s, "quantidade"].sum(), 0),
                 "pos": int(z.loc[z["estagio"] == s, "po"].nunique())} for s in ESTAGIOS_IMPORTACAO]

    abertos = z[z["estagio"] != "Picked up"]
    com_data = abertos[abertos["prev_entrega_fabrica"].notna()]
    atrasados = com_data[com_data["prev_entrega_fabrica"] < foto]
    futuro = com_data[com_data["prev_entrega_fabrica"] >= foto].copy()
    futuro["semana"] = _semana(futuro["prev_entrega_fabrica"])
    semanas = sorted(futuro["semana"].unique())[: regras.semanas_previsao]
    previsao = []
    for s in semanas:
        g = futuro[futuro["semana"] == s]
        previsao.append({"semana": s, "itens": len(g), "unidades": _r(g["quantidade"].sum(), 0),
                         "por_centro": {c: _r(gg["quantidade"].sum(), 0) for c, gg in g.groupby("centro_cd")}})
    sem_data = abertos[abertos["prev_entrega_fabrica"].isna()]
    return {
        "data_foto": foto.date().isoformat(),
        "itens": len(z), "pos": int(z["po"].nunique()), "unidades": _r(z["quantidade"].sum(), 0),
        "estagios": estagios,
        "previsao_semanal": previsao,
        "atrasados": {"itens": len(atrasados), "unidades": _r(atrasados["quantidade"].sum(), 0)},
        "sem_data": {"itens": len(sem_data), "unidades": _r(sem_data["quantidade"].sum(), 0)},
        "modal": {m: int(n) for m, n in z["modal"].fillna("N/A").value_counts().items()},
    }


# --------------------------------------------------------------------------- planejado x realizado

def planejado_vs_realizado(real: pd.DataFrame, zmm067: pd.DataFrame) -> dict:
    """Plano congelado: para cada semana, o que a ZMM067 previa na foto mais recente ANTERIOR à semana.

    Com uma foto só, ainda não há semana passada com plano congelado: o frontend mostra o realizado e avisa.
    """
    semanas_real = {} if real.empty else real.groupby("semana")["unidades"].sum().to_dict()
    nfs_real = {} if real.empty else real.groupby("semana")["chave_acesso"].nunique().to_dict()
    planos = {}
    if not zmm067.empty:
        z = zmm067[zmm067["prev_entrega_fabrica"].notna()].copy()
        z["semana"] = _semana(z["prev_entrega_fabrica"])
        z["inicio_semana"] = z["prev_entrega_fabrica"].dt.to_period("W-SUN").dt.start_time
        z = z[z["_dia_extracao"] < z["inicio_semana"]]
        for s, g in z.groupby("semana"):
            foto = g["_dia_extracao"].max()
            planos[s] = float(g.loc[g["_dia_extracao"] == foto, "quantidade"].sum())
    semanas = sorted(set(semanas_real) | set(planos))
    linhas = [{"semana": s, "realizado_unidades": _r(semanas_real.get(s), 0), "realizado_nfs": nfs_real.get(s),
               "planejado_importacao_unidades": _r(planos.get(s), 0)} for s in semanas]
    return {"semanas": linhas, "semanas_com_plano": len(planos),
            "fotos_zmm067": int(zmm067["_dia_extracao"].nunique()) if not zmm067.empty else 0}
