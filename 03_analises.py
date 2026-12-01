"""
03_analises.py
Análises estatísticas sobre a base limpa (Salvador, jan-jun/2024).

Eixos da pergunta de negócio:
  E1. Distribuição do volume e dos recursos entre hospitais públicos e conveniados
  E2. Peso e custo da alta complexidade
  E3. Pacientes de outros municípios e seu impacto nos custos

Saídas: results/tables/03_*.csv, results/tables/03_numeros_chave.json, results/figures/fig02..fig06
"""
import json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
import statsmodels.api as sm

RAIZ = Path(__file__).resolve().parents[1]
TAB, FIG = RAIZ / "results/tables", RAIZ / "results/figures"
df = pd.read_parquet(RAIZ / "data/processed/salvador_jan_jun_2024_limpo.parquet")
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
COR = {"Público": "#4C72B0", "Sem fins lucrativos": "#DD8452", "Privado": "#8C8C8C"}
chave = {}
ORDEM = ["Público", "Sem fins lucrativos", "Privado"]

def cramer(tab):
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    n = tab.values.sum()
    return chi2, p, dof, np.sqrt(chi2 / (n * (min(tab.shape) - 1)))

def custo_medio(g):          # custo médio ponderado por procedimento
    return g["valor"].sum() / g["quantidade"].sum()

V_TOTAL, Q_TOTAL = df["valor"].sum(), df["quantidade"].sum()
chave.update(registros=len(df), valor_total=V_TOTAL, qtd_total=Q_TOTAL,
             hospitais=df["cnes"].nunique(), municipios_origem=df["IBGE_MUNICIPIO_PACIENTE"].nunique(),
             procedimentos_distintos=df["cod_procedimento"].nunique(),
             custo_medio_geral=V_TOTAL / Q_TOTAL)

# ------------------------------------------------------------------ E1
t1 = (df.groupby("grupo")
        .apply(lambda g: pd.Series({
            "hospitais": g["cnes"].nunique(), "linhas": len(g),
            "procedimentos": g["quantidade"].sum(), "valor_R$": g["valor"].sum(),
            "pct_procedimentos": 100 * g["quantidade"].sum() / Q_TOTAL,
            "pct_valor": 100 * g["valor"].sum() / V_TOTAL,
            "custo_medio_R$": custo_medio(g),
            "mediana_custo_unit_R$": g["custo_unit"].median()}), include_groups=False)
        .reindex(ORDEM))
t1.round(2).to_csv(TAB / "03_E1_por_grupo.csv")
vinc = (df.groupby("vinculo").agg(valor=("valor", "sum"), qtd=("quantidade", "sum")))
vinc["pct_valor"] = 100 * vinc["valor"] / V_TOTAL
vinc["pct_qtd"] = 100 * vinc["qtd"] / Q_TOTAL
vinc.round(2).to_csv(TAB / "03_E1_publico_vs_conveniado.csv")
chave["pct_valor_publico"] = vinc.loc["Público", "pct_valor"]
chave["pct_valor_conveniado"] = vinc.loc["Conveniado/contratado", "pct_valor"]
chave["pct_qtd_publico"] = vinc.loc["Público", "pct_qtd"]

hosp = (df.groupby(["cnes", "hospital", "grupo"])
          .apply(lambda g: pd.Series({
              "valor_R$": g["valor"].sum(), "procedimentos": g["quantidade"].sum(),
              "pct_valor_alta": 100 * g.loc[g.complexidade == "Alta", "valor"].sum() / g["valor"].sum(),
              "pct_valor_nao_residente": 100 * g.loc[g.nao_residente, "valor"].sum() / g["valor"].sum()}),
                 include_groups=False)
          .reset_index().sort_values("valor_R$", ascending=False))
hosp["pct_valor_rede"] = 100 * hosp["valor_R$"] / V_TOTAL
hosp.round(2).to_csv(TAB / "03_E1_hospitais.csv", index=False)
share = hosp["valor_R$"] / V_TOTAL
chave["hhi_hospitais"] = float((share ** 2).sum() * 10000)
chave["top5_pct_valor"] = float(100 * share.head(5).sum())
chave["top10_pct_valor"] = float(100 * share.head(10).sum())

# teste: proporção de procedimentos públicos vs conveniados difere do esperado? (descritivo; sem hipótese nula útil)
# Concentração por mês (estabilidade)
mensal = (df.groupby(["mes", "grupo"])["valor"].sum().unstack().reindex(columns=ORDEM))
mensal.round(0).to_csv(TAB / "03_E1_mensal_valor.csv")

# ------------------------------------------------------------------ E2
ct = pd.crosstab(df["grupo"], df["complexidade"]).reindex(ORDEM)
chi2, p, dof, v = cramer(ct)
chave["E2_chi2_grupo_cx"] = dict(chi2=chi2, p=p, dof=dof, cramer_v=v)
t2 = (df.groupby(["grupo", "complexidade"])
        .apply(lambda g: pd.Series({"valor_R$": g["valor"].sum(), "procedimentos": g["quantidade"].sum(),
                                    "custo_medio_R$": custo_medio(g),
                                    "mediana_custo_unit_R$": g["custo_unit"].median()}), include_groups=False)
        .reset_index())
t2["pct_valor_no_grupo"] = 100 * t2["valor_R$"] / t2.groupby("grupo")["valor_R$"].transform("sum")
t2["pct_proc_no_grupo"] = 100 * t2["procedimentos"] / t2.groupby("grupo")["procedimentos"].transform("sum")
t2.round(2).to_csv(TAB / "03_E2_complexidade_por_grupo.csv", index=False)
cx = df.groupby("complexidade").apply(lambda g: pd.Series({
    "valor_R$": g["valor"].sum(), "pct_valor": 100 * g["valor"].sum() / V_TOTAL,
    "procedimentos": g["quantidade"].sum(), "pct_proc": 100 * g["quantidade"].sum() / Q_TOTAL,
    "custo_medio_R$": custo_medio(g), "mediana_custo_unit_R$": g["custo_unit"].median()}), include_groups=False)
cx.round(2).to_csv(TAB / "03_E2_complexidade_geral.csv")
chave["pct_valor_alta"] = cx.loc["Alta", "pct_valor"]
chave["pct_proc_alta"] = cx.loc["Alta", "pct_proc"]
chave["custo_medio_alta"] = cx.loc["Alta", "custo_medio_R$"]
chave["custo_medio_media"] = cx.loc["Média", "custo_medio_R$"]

# Kruskal-Wallis entre grupos, dentro de cada complexidade
kw = []
for c in ["Média", "Alta"]:
    gr = [df.loc[(df.complexidade == c) & (df.grupo == g), "log_custo_unit"] for g in ORDEM]
    H, pk = stats.kruskal(*gr)
    kw.append({"complexidade": c, "H": H, "p": pk,
               **{f"mediana_{g}": np.exp(x.median()) for g, x in zip(ORDEM, gr)}})
pd.DataFrame(kw).round(4).to_csv(TAB / "03_E2_kruskal_grupos.csv", index=False)
chave["E2_kruskal"] = kw

# ------------------------------------------------------------------ E3
cto = pd.crosstab(df["grupo"], df["origem"]).reindex(ORDEM)
chi2, p, dof, v = cramer(cto)
chave["E3_chi2_grupo_origem"] = dict(chi2=chi2, p=p, dof=dof, cramer_v=v)
cto2 = pd.crosstab(df["complexidade"], df["nao_residente"])
chi2b, pb, dofb, vb = cramer(cto2)
chave["E3_chi2_cx_naoresidente"] = dict(chi2=chi2b, p=pb, dof=dofb, cramer_v=vb)

t3 = (df.groupby("origem").apply(lambda g: pd.Series({
        "linhas": len(g), "procedimentos": g["quantidade"].sum(), "valor_R$": g["valor"].sum(),
        "pct_valor": 100 * g["valor"].sum() / V_TOTAL, "pct_proc": 100 * g["quantidade"].sum() / Q_TOTAL,
        "custo_medio_R$": custo_medio(g), "mediana_custo_unit_R$": g["custo_unit"].median(),
        "pct_valor_alta": 100 * g.loc[g.complexidade == "Alta", "valor"].sum() / g["valor"].sum()}),
        include_groups=False))
t3.round(2).to_csv(TAB / "03_E3_origem.csv")
for o in t3.index:
    chave[f"pct_valor_{o}"] = t3.loc[o, "pct_valor"]
nr = df[df.nao_residente]
chave["pct_valor_nao_residente"] = 100 * nr["valor"].sum() / V_TOTAL
chave["pct_proc_nao_residente"] = 100 * nr["quantidade"].sum() / Q_TOTAL
chave["valor_nao_residente"] = nr["valor"].sum()

t3g = (df.groupby(["grupo", "origem"])["valor"].sum().unstack().reindex(ORDEM).fillna(0))
t3g_pct = t3g.div(t3g.sum(axis=1), axis=0) * 100
t3g_pct.round(2).to_csv(TAB / "03_E3_origem_por_grupo_pct_valor.csv")
t3c = (df.groupby(["complexidade", "origem"])["valor"].sum().unstack())
(t3c.div(t3c.sum(axis=1), axis=0) * 100).round(2).to_csv(TAB / "03_E3_origem_por_complexidade_pct_valor.csv")

# nomes dos municípios (a partir da própria base nacional, quando o município tem hospital)
con = duckdb.connect()
nomes = con.execute(f"""SELECT DISTINCT IBGE AS cod, MUNICIPIO AS nome, UF
    FROM read_parquet('{RAIZ / "data/parquet/*.parquet"}')""").df()
nomes = dict(zip(nomes.cod, nomes.nome.str.title()))
top_origem = (df[df.nao_residente].groupby("IBGE_MUNICIPIO_PACIENTE")
                .apply(lambda g: pd.Series({"valor_R$": g["valor"].sum(), "procedimentos": g["quantidade"].sum(),
                                            "pct_valor_alta": 100 * g.loc[g.complexidade == "Alta", "valor"].sum() / g["valor"].sum()}),
                       include_groups=False)
                .sort_values("valor_R$", ascending=False).head(10).reset_index())
top_origem["municipio"] = top_origem["IBGE_MUNICIPIO_PACIENTE"].map(nomes).fillna("(nome não disponível na base)")
top_origem["pct_valor_total"] = 100 * top_origem["valor_R$"] / V_TOTAL
top_origem.round(2).to_csv(TAB / "03_E3_top10_municipios_origem.csv", index=False)
chave["top10_origem_pct_valor"] = float(top_origem["pct_valor_total"].sum())

# Mann-Whitney: residente x não residente, dentro de cada complexidade
mw = []
for c in ["Média", "Alta"]:
    a = df.loc[(df.complexidade == c) & df.nao_residente, "log_custo_unit"]
    b = df.loc[(df.complexidade == c) & ~df.nao_residente, "log_custo_unit"]
    U, pm = stats.mannwhitneyu(a, b, alternative="two-sided")
    rbc = 2 * U / (len(a) * len(b)) - 1           # correlação bisserial por postos
    mw.append({"complexidade": c, "n_nao_res": len(a), "n_res": len(b),
               "mediana_nao_res": np.exp(a.median()), "mediana_res": np.exp(b.median()),
               "razao_medianas": np.exp(a.median() - b.median()), "U": U, "p": pm,
               "rank_biserial": rbc})
pd.DataFrame(mw).round(4).to_csv(TAB / "03_E3_mannwhitney.csv", index=False)
chave["E3_mannwhitney"] = mw

# Decomposição (Oaxaca) da diferença no custo médio por procedimento: não residentes x residentes
def pesos_precos(g):
    q = g.groupby("complexidade")["quantidade"].sum()
    v = g.groupby("complexidade")["valor"].sum()
    return q / q.sum(), v / q
w_nr, c_nr = pesos_precos(df[df.nao_residente])
w_r, c_r = pesos_precos(df[~df.nao_residente])
tot_nr, tot_r = (w_nr * c_nr).sum(), (w_r * c_r).sum()
efeito_comp = ((w_nr - w_r) * c_r).sum()          # mix de complexidade (a preços de residentes)
efeito_preco = (w_nr * (c_nr - c_r)).sum()        # custo dentro da mesma complexidade
dec = pd.DataFrame({"componente": ["Custo médio – não residentes", "Custo médio – residentes",
                                   "Diferença total", "Efeito composição (mix de complexidade)",
                                   "Efeito custo dentro da complexidade"],
                    "R$ por procedimento": [tot_nr, tot_r, tot_nr - tot_r, efeito_comp, efeito_preco]})
dec["% da diferença"] = [np.nan, np.nan, 100.0, 100 * efeito_comp / (tot_nr - tot_r),
                         100 * efeito_preco / (tot_nr - tot_r)]
dec.round(2).to_csv(TAB / "03_E3_decomposicao.csv", index=False)
chave["decomposicao"] = dict(custo_nr=tot_nr, custo_r=tot_r, dif=tot_nr - tot_r,
                             composicao=efeito_comp, preco=efeito_preco,
                             pct_comp=100 * efeito_comp / (tot_nr - tot_r),
                             pct_preco=100 * efeito_preco / (tot_nr - tot_r),
                             pct_alta_nr=100 * w_nr["Alta"], pct_alta_r=100 * w_r["Alta"])

# Impacto financeiro simples: quanto do valor dos não residentes vem de alta complexidade
chave["valor_nr_alta"] = nr.loc[nr.complexidade == "Alta", "valor"].sum()
chave["pct_valor_nr_alta_sobre_nr"] = 100 * chave["valor_nr_alta"] / nr["valor"].sum()
chave["pct_valor_alta_nao_residente"] = 100 * chave["valor_nr_alta"] / df.loc[df.complexidade == "Alta", "valor"].sum()

# ------------------------------------------------------------------ Regressão
def prepara(d):
    X = pd.DataFrame({
        "alta_complexidade": (d.complexidade == "Alta").astype(float),
        "nao_residente": d.nao_residente.astype(float),
        "alta_x_nao_residente": ((d.complexidade == "Alta") & d.nao_residente).astype(float),
        "sem_fins_lucrativos": (d.grupo == "Sem fins lucrativos").astype(float),
        "privado": (d.grupo == "Privado").astype(float),
        "faec": (d.financiamento == "FAEC").astype(float)})
    return X, d["log_custo_unit"]

def ols_cluster(d, efeitos_proc=False, efeitos_hosp=False):
    X, y = prepara(d)
    if efeitos_proc:   # transformação intra-procedimento (absorve 1.169 efeitos fixos)
        key = d["cod_procedimento"].values
        if efeitos_hosp:   # + efeitos fixos de hospital (dummies, também centradas por procedimento – FWL)
            X = X.drop(columns=["sem_fins_lucrativos", "privado"])
            H = pd.get_dummies(d["cnes"], prefix="hosp", drop_first=True).astype(float)
            X = pd.concat([X, H], axis=1)
        X = X - X.groupby(key).transform("mean")
        y = y - y.groupby(key).transform("mean")
        # alta_complexidade é constante dentro do procedimento -> absorvida
        X = X.drop(columns=["alta_complexidade"])
        m = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": d["cnes"].values})
    else:
        m = sm.OLS(y, sm.add_constant(X)).fit(cov_type="cluster", cov_kwds={"groups": d["cnes"].values})
    return m

def tabela(m, nome):
    ci = m.conf_int()
    out = pd.DataFrame({"modelo": nome, "coef": m.params, "ep_cluster": m.bse,
                        "p": m.pvalues, "ic95_inf": ci[0], "ic95_sup": ci[1],
                        "efeito_pct": 100 * (np.exp(m.params) - 1)})
    return out[~out.index.str.startswith("hosp_")]

m1 = ols_cluster(df)
m2 = ols_cluster(df, efeitos_proc=True)
m2h = ols_cluster(df, efeitos_proc=True, efeitos_hosp=True)
m3 = ols_cluster(df[~df.hospital.isin(["HOSPITAL ESPANHOL", "HOSPITAL FAMILIA SAGRADA"])])
d4 = df.copy(); d4["log_custo_unit"] = np.log(d4["custo_unit_wins"])
m4 = ols_cluster(d4)
m5 = ols_cluster(df[~df.outlier_iqr])
reg = pd.concat([tabela(m1, "M1 – completo"), tabela(m2, "M2 – efeitos fixos de procedimento"),
                 tabela(m2h, "M3 – efeitos fixos de procedimento e de hospital"),
                 tabela(m3, "S1 – sem 2 hospitais com natureza duvidosa"),
                 tabela(m4, "S2 – custo winsorizado 1%/99%"), tabela(m5, "S3 – sem outliers IQR")])
reg.round(4).to_csv(TAB / "03_regressao.csv")
chave["regressao"] = {"R2_M1": m1.rsquared, "R2_M2_within": m2.rsquared, "n": int(m1.nobs),
                      "clusters": int(df.cnes.nunique())}
# efeito de não residente nas duas complexidades (M1): média = b_nr ; alta = b_nr + b_int
b = m1.params; V = m1.cov_params()
ef_media = b["nao_residente"]
ef_alta = b["nao_residente"] + b["alta_x_nao_residente"]
ep_alta = np.sqrt(V.loc["nao_residente", "nao_residente"] + V.loc["alta_x_nao_residente", "alta_x_nao_residente"]
                  + 2 * V.loc["nao_residente", "alta_x_nao_residente"])
chave["efeito_nr_media_pct"] = 100 * (np.exp(ef_media) - 1)
chave["efeito_nr_alta_pct"] = 100 * (np.exp(ef_alta) - 1)
chave["efeito_nr_alta_p"] = float(2 * (1 - stats.norm.cdf(abs(ef_alta / ep_alta))))
chave["efeito_alta_pct"] = 100 * (np.exp(b["alta_complexidade"]) - 1)

def efeito_alta_nr(m):   # efeito do paciente não residente na alta complexidade (combinação linear)
    bb, VV = m.params, m.cov_params()
    e = bb["nao_residente"] + bb["alta_x_nao_residente"]
    ep = np.sqrt(VV.loc["nao_residente", "nao_residente"] + VV.loc["alta_x_nao_residente", "alta_x_nao_residente"]
                 + 2 * VV.loc["nao_residente", "alta_x_nao_residente"])
    return dict(media_pct=100 * (np.exp(bb["nao_residente"]) - 1), media_p=float(m.pvalues["nao_residente"]),
                alta_pct=100 * (np.exp(e) - 1), alta_p=float(2 * (1 - stats.norm.cdf(abs(e / ep)))),
                alta_ic_inf=100 * (np.exp(e - 1.96 * ep) - 1), alta_ic_sup=100 * (np.exp(e + 1.96 * ep) - 1))
chave["M2_efeitos_nr"] = efeito_alta_nr(m2)
chave["M3_efeitos_nr"] = efeito_alta_nr(m2h)
chave["M3_n_params"] = int(len(m2h.params))

# Robustez do M3: excluir procedimentos "guarda-chuva" (agrupam cirurgias distintas -> custo unitário heterogêneo)
GENERICOS = df["nome_procedimento"].str.contains("CIRURGIAS MULTIPLAS|PROCEDIMENTOS SEQUENCIAIS", regex=True)
d_sg = df[~GENERICOS]
m3_sg = ols_cluster(d_sg, efeitos_proc=True, efeitos_hosp=True)
chave["M3_sem_genericos"] = efeito_alta_nr(m3_sg)
chave["M3_sem_genericos"]["linhas_excluidas"] = int(GENERICOS.sum())
chave["M3_sem_genericos"]["pct_valor_excluido"] = float(100 * df.loc[GENERICOS, "valor"].sum() / V_TOTAL)
chave["M3_so_genericos"] = efeito_alta_nr(ols_cluster(df[GENERICOS], efeitos_proc=True, efeitos_hosp=True))
reg = pd.concat([reg, tabela(m3_sg, "S4 – M3 sem procedimentos genéricos (cirurgias múltiplas/sequenciais)")])
reg.round(4).to_csv(TAB / "03_regressao.csv")

# top procedimentos
tp = (df.groupby(["cod_procedimento", "nome_procedimento", "complexidade"])
        .apply(lambda g: pd.Series({"valor_R$": g["valor"].sum(), "procedimentos": g["quantidade"].sum(),
                                    "pct_valor_nao_residente": 100 * g.loc[g.nao_residente, "valor"].sum() / g["valor"].sum()}),
               include_groups=False)
        .reset_index().sort_values("valor_R$", ascending=False).head(10))
tp["pct_valor_total"] = 100 * tp["valor_R$"] / V_TOTAL
tp.round(2).to_csv(TAB / "03_E2_top10_procedimentos.csv", index=False)

# ------------------------------------------------------------------ Figuras
# fig02: valor e complexidade por grupo
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
ax[0].bar(ORDEM, t1["valor_R$"] / 1e6, color=[COR[g] for g in ORDEM])
for i, g in enumerate(ORDEM):
    ax[0].text(i, t1.loc[g, "valor_R$"] / 1e6, f'{t1.loc[g, "pct_valor"]:.1f}%', ha="center", va="bottom")
ax[0].set_ylabel("Valor aprovado (R$ milhões)"); ax[0].set_title("Recursos por tipo de prestador")
pv = t2.pivot(index="grupo", columns="complexidade", values="pct_valor_no_grupo").reindex(ORDEM)
ax[1].bar(ORDEM, pv["Média"], label="Média", color="#9ecae1")
ax[1].bar(ORDEM, pv["Alta"], bottom=pv["Média"], label="Alta", color="#08519c")
ax[1].set_ylabel("% do valor do grupo"); ax[1].set_title("Composição por complexidade")
ax[1].legend(frameon=False)
plt.tight_layout(); plt.savefig(FIG / "fig02_grupos_complexidade.png", dpi=170); plt.close()

# fig03: origem do paciente
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
ordem_o = ["Salvador", "Outro município da BA", "Outra UF"]
cores_o = ["#4C72B0", "#C44E52", "#8172B2"]
bottom = np.zeros(3)
for o, c in zip(ordem_o, cores_o):
    vals = t3g_pct[o].reindex(ORDEM).values
    ax[0].bar(ORDEM, vals, bottom=bottom, color=c, label=o); bottom += vals
ax[0].set_ylabel("% do valor"); ax[0].set_title("Origem do paciente por tipo de prestador")
ax[0].legend(frameon=False, fontsize=8, loc="lower left")
tc = (t3c.div(t3c.sum(axis=1), axis=0) * 100).reindex(["Média", "Alta"])
bottom = np.zeros(2)
for o, c in zip(ordem_o, cores_o):
    ax[1].bar(["Média", "Alta"], tc[o].values, bottom=bottom, color=c); bottom += tc[o].values
ax[1].set_ylabel("% do valor"); ax[1].set_title("Origem do paciente por complexidade")
plt.tight_layout(); plt.savefig(FIG / "fig03_origem_paciente.png", dpi=170); plt.close()

# fig04: boxplot custo unitário
fig, ax = plt.subplots(figsize=(7, 3.8))
dados, rot = [], []
for c in ["Média", "Alta"]:
    for r, nome in [(False, "Residente"), (True, "Não residente")]:
        dados.append(df.loc[(df.complexidade == c) & (df.nao_residente == r), "log_custo_unit"])
        rot.append(f"{c}\n{nome}")
bp = ax.boxplot(dados, tick_labels=rot, showfliers=False, patch_artist=True)
for patch, col in zip(bp["boxes"], ["#9ecae1", "#fcae91", "#9ecae1", "#fcae91"]):
    patch.set_facecolor(col)
ticks = [100, 300, 1000, 3000, 10000, 30000]
ax.set_yticks(np.log(ticks)); ax.set_yticklabels([f"{t:,}".replace(",", ".") for t in ticks])
ax.set_ylabel("Custo por procedimento (R$, escala log)")
ax.set_title("Custo unitário por complexidade e origem do paciente")
plt.tight_layout(); plt.savefig(FIG / "fig04_boxplot_custo.png", dpi=170); plt.close()

# fig05: hospitais
h = hosp.head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(8.5, 4.6))
res = h["valor_R$"] * (1 - h["pct_valor_nao_residente"] / 100) / 1e6
nrv = h["valor_R$"] * (h["pct_valor_nao_residente"] / 100) / 1e6
nomes_h = [n.title()[:34] for n in h["hospital"]]
ax.barh(nomes_h, res, color="#4C72B0", label="Pacientes de Salvador")
ax.barh(nomes_h, nrv, left=res, color="#C44E52", label="Pacientes de outros municípios/UF")
ax.set_xlabel("Valor aprovado (R$ milhões)"); ax.set_title("12 maiores hospitais por valor aprovado")
ax.legend(frameon=False, loc="lower right")
plt.tight_layout(); plt.savefig(FIG / "fig05_hospitais.png", dpi=170); plt.close()

# fig06: série mensal
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
mm = mensal / 1e6
labels = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun"]
bottom = np.zeros(len(mm))
for g in ORDEM:
    ax[0].bar(labels, mm[g].values, bottom=bottom, color=COR[g], label=g); bottom += mm[g].values
ax[0].set_ylabel("R$ milhões"); ax[0].set_title("Valor mensal por tipo de prestador"); ax[0].legend(frameon=False, fontsize=8)
sh = df.groupby("mes").apply(lambda g: 100 * g.loc[g.nao_residente, "valor"].sum() / g["valor"].sum(), include_groups=False)
ax[1].plot(labels, sh.values, marker="o", color="#C44E52"); ax[1].set_ylim(0, 100)
ax[1].set_ylabel("% do valor"); ax[1].set_title("Participação de pacientes não residentes")
plt.tight_layout(); plt.savefig(FIG / "fig06_serie_mensal.png", dpi=170); plt.close()
chave["pct_nr_mensal_min"] = float(sh.min()); chave["pct_nr_mensal_max"] = float(sh.max())

def conv(o):
    if isinstance(o, (np.floating, np.integer)): return o.item()
    if isinstance(o, np.bool_): return bool(o)
    raise TypeError(type(o))
(TAB / "03_numeros_chave.json").write_text(json.dumps(chave, indent=2, default=conv, ensure_ascii=False))
print(json.dumps(chave, indent=1, default=conv, ensure_ascii=False))
