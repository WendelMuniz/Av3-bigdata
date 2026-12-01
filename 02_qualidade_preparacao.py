"""
02_qualidade_preparacao.py
(a) Perfil de qualidade da base COMPLETA (12 meses, Brasil) com DuckDB.
(b) Recorte: Salvador (IBGE 292740) como local de atendimento, jan-jun/2024.
(c) Limpeza e criação de variáveis; avaliação de normalização.

Saídas:
  results/tables/02_qualidade_nulos_brasil.csv
  results/tables/02_qualidade_problemas_brasil.csv
  results/tables/02_qualidade_antes_depois_salvador.csv
  results/tables/02_normalizacao_assimetria.csv
  results/figures/fig01_normalizacao.png
  data/processed/salvador_jan_jun_2024_limpo.parquet
"""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
PQ = str(RAIZ / "data/parquet/*.parquet")
TAB, FIG = RAIZ / "results/tables", RAIZ / "results/figures"
PROC = RAIZ / "data/processed"
for p in (TAB, FIG, PROC):
    p.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
con.execute(f"CREATE VIEW brasil AS SELECT * FROM read_parquet('{PQ}')")
colunas = [r[0] for r in con.execute("DESCRIBE brasil").fetchall() if r[0] != "ARQUIVO_ORIGEM"]

# ---------------------------------------------------------------- (a) Brasil
total = con.execute("SELECT count(*) FROM brasil").fetchone()[0]
nulos = []
for c in colunas:
    n_null, n_dist = con.execute(
        f'SELECT count(*) FILTER (WHERE "{c}" IS NULL), count(DISTINCT "{c}") FROM brasil').fetchone()
    nulos.append({"variavel": c, "nulos": n_null, "pct_nulos": round(100 * n_null / total, 2),
                  "valores_distintos": n_dist})
pd.DataFrame(nulos).to_csv(TAB / "02_qualidade_nulos_brasil.csv", index=False)

VAL = "replace(VALOR, ',', '.')::DOUBLE"
QTD = "replace(QUANTIDADE, ',', '.')::DOUBLE"
UFS_VALIDAS = "('11','12','13','14','15','16','17','21','22','23','24','25','26','27','28','29'," \
              "'31','32','33','35','41','42','43','50','51','52','53')"
problemas = {
    "Complexidade com acento corrompido ('M dia')":
        "COMPLEXIDADE_PROCEDIMENTO LIKE '02 - M dia%'",
    "CNPJ ausente": "CNPJ IS NULL",
    "VALOR igual a zero": f"{VAL} = 0",
    "VALOR negativo": f"{VAL} < 0",
    "QUANTIDADE <= 0": f"{QTD} <= 0",
    "Código IBGE do paciente inválido (UF)":
        f"length(IBGE_MUNICIPIO_PACIENTE) <> 6 OR left(IBGE_MUNICIPIO_PACIENTE,2) NOT IN {UFS_VALIDAS}",
    "Valor unitário > R$ 100 mil por procedimento": f"{VAL}/{QTD} > 100000",
}
linhas = []
for nome, cond in problemas.items():
    n = con.execute(f"SELECT count(*) FROM brasil WHERE {cond}").fetchone()[0]
    linhas.append({"problema": nome, "registros": n, "pct": round(100 * n / total, 3)})
chave = "ANO_MES, CNES, IBGE_MUNICIPIO_PACIENTE, FINANCIAMENTO, PROCEDIMENTO, COMPLEXIDADE_PROCEDIMENTO"
dup_chave = con.execute(
    f"SELECT count(*) - count(DISTINCT ({chave})) FROM brasil").fetchone()[0]
linhas.append({"problema": "Duplicatas pela chave (mês, CNES, município paciente, financ., procedimento, complex.)",
               "registros": dup_chave, "pct": round(100 * dup_chave / total, 3)})
pd.DataFrame(linhas).to_csv(TAB / "02_qualidade_problemas_brasil.csv", index=False)
print(pd.DataFrame(linhas).to_string(index=False))

# ------------------------------------------------------------ (b) Recorte
bruto = con.execute("""
    SELECT * FROM brasil
    WHERE IBGE = '292740' AND ANO_MES BETWEEN '202401' AND '202406'
""").df()
n0 = len(bruto)

# ------------------------------------------------------------ (c) Limpeza
df = bruto.copy()
df["valor"] = df["VALOR"].str.replace(",", ".", regex=False).astype(float)
df["quantidade"] = df["QUANTIDADE"].str.replace(",", ".", regex=False).astype(float)
df["cnes"] = df["CNES"].astype(str)

# 1) Complexidade: padroniza pelo código (resolve o acento corrompido)
df["complexidade"] = np.where(df["COMPLEXIDADE_PROCEDIMENTO"].str.startswith("03"),
                              "Alta", "Média")
# 2) Códigos separados dos rótulos
df["cod_procedimento"] = df["PROCEDIMENTO"].str.split(" - ", n=1).str[0]
df["nome_procedimento"] = df["PROCEDIMENTO"].str.split(" - ", n=1).str[1]
df["cod_nat_jur"] = df["NATUREZA_JURIDICA"].str.split(" - ", n=1).str[0]
df["financiamento"] = np.where(df["FINANCIAMENTO"].str.startswith("04"), "FAEC", "MAC")
# 3) Grupo do prestador e definição de "conveniado"
df["grupo"] = df["GRUPO_NAT_JUR"].map({"PUBLICO": "Público",
                                       "SEM FINS LUCRATIVOS": "Sem fins lucrativos",
                                       "PRIVADO": "Privado"})
df["vinculo"] = np.where(df["grupo"] == "Público", "Público", "Conveniado/contratado")
# 4) Origem do paciente
cod = df["IBGE_MUNICIPIO_PACIENTE"].astype(str)
df["origem"] = np.select([cod == "292740", cod.str[:2] == "29"],
                         ["Salvador", "Outro município da BA"], default="Outra UF")
df["nao_residente"] = df["origem"] != "Salvador"

# 5) Registros inválidos para análise de custo
zeros = df["valor"] <= 0
n_zero = int(zeros.sum())
df = df.loc[~zeros].copy()

# 6) Variável-resposta: custo médio por procedimento (valor / quantidade)
df["custo_unit"] = df["valor"] / df["quantidade"]
df["log_custo_unit"] = np.log(df["custo_unit"])

# 7) Outliers (IQR sobre o log do custo unitário, por complexidade) -> apenas sinalizados
def sinaliza(g):
    q1, q3 = g.quantile([.25, .75])
    i = q3 - q1
    return (g < q1 - 1.5 * i) | (g > q3 + 1.5 * i)
df["outlier_iqr"] = df.groupby("complexidade")["log_custo_unit"].transform(sinaliza)
# winsorização 1%/99% do custo unitário (usada só como análise de sensibilidade)
lo, hi = df["custo_unit"].quantile([.01, .99])
df["custo_unit_wins"] = df["custo_unit"].clip(lo, hi)

df["mes"] = df["ANO_MES"].astype(str)
df["hospital"] = df["NOME_FANTASIA"]
colunas_final = ["mes", "cnes", "hospital", "cod_nat_jur", "NATUREZA_JURIDICA", "grupo", "vinculo",
                 "IBGE_MUNICIPIO_PACIENTE", "origem", "nao_residente", "financiamento",
                 "cod_procedimento", "nome_procedimento", "complexidade", "quantidade", "valor",
                 "custo_unit", "log_custo_unit", "outlier_iqr", "custo_unit_wins"]
df[colunas_final].to_parquet(PROC / "salvador_jan_jun_2024_limpo.parquet", index=False)

antes_depois = pd.DataFrame([
    {"etapa": "Recorte Salvador, jan-jun/2024 (bruto)", "registros": n0},
    {"etapa": "Remoção de registros com VALOR = 0", "registros": -n_zero},
    {"etapa": "Base analítica", "registros": len(df)},
    {"etapa": "Complexidade 'M dia' corrigida (padronização pelo código)",
     "registros": int(bruto["COMPLEXIDADE_PROCEDIMENTO"].str.startswith("02 - M dia").sum())},
    {"etapa": "CNPJ ausente (mantido; chave de análise = CNES)",
     "registros": int(bruto["CNPJ"].isna().sum())},
    {"etapa": "Outliers sinalizados por IQR (mantidos)", "registros": int(df["outlier_iqr"].sum())},
])
antes_depois.to_csv(TAB / "02_qualidade_antes_depois_salvador.csv", index=False)
print(antes_depois.to_string(index=False))

# -------------------------------------------------- Avaliação de normalização
def resumo(x, nome):
    return {"escala": nome, "assimetria": stats.skew(x), "curtose": stats.kurtosis(x),
            "mediana": np.median(x), "media": np.mean(x)}

amostra = df["custo_unit"].sample(5000, random_state=42)
shapiro_p = stats.shapiro(np.log(amostra))[1]
norm = pd.DataFrame([
    resumo(df["custo_unit"], "Custo unitário (R$)"),
    resumo(df["log_custo_unit"], "ln(custo unitário)"),
    resumo(stats.zscore(df["log_custo_unit"]), "z-score de ln(custo unitário)"),
])
norm["shapiro_p_amostra5000_ln"] = [np.nan, shapiro_p, np.nan]
norm.round(3).to_csv(TAB / "02_normalizacao_assimetria.csv", index=False)
print(norm.round(3).to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].hist(df["custo_unit"].clip(upper=df["custo_unit"].quantile(.99)), bins=60, color="#4C72B0")
ax[0].set_title("Custo unitário (R$) – truncado no P99")
ax[0].set_xlabel("R$ por procedimento"); ax[0].set_ylabel("Frequência")
ax[1].hist(df["log_custo_unit"], bins=60, color="#55A868")
ax[1].set_title("ln(custo unitário)")
ax[1].set_xlabel("ln(R$ por procedimento)")
plt.tight_layout()
plt.savefig(FIG / "fig01_normalizacao.png", dpi=170)
print("OK, linhas analíticas:", len(df))
