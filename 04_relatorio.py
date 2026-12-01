"""
04_relatorio.py
Gera o relatório em PDF lendo as tabelas/figuras produzidas por 01-03.
Edite o bloco CONFIGURAÇÃO e rode novamente para atualizar nomes e links.

Saída: relatorio_AV3.pdf (na raiz do projeto)
"""
import json
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle, KeepTogether)

# ============================ CONFIGURAÇÃO (editar aqui) ============================
INTEGRANTES = ["[Nome completo do integrante 1]", "[Nome completo do integrante 2]",
               "[Nome completo do integrante 3]", "[Nome completo do integrante 4]",
               "[Nome completo do integrante 5]"]
URL_GITHUB = "https://github.com/USUARIO/REPOSITORIO"
URL_VIDEO = "https://youtu.be/ID_DO_VIDEO"
URL_DATASET = "[COLAR AQUI O LINK ESPECÍFICO DO DATASET ORIGINAL]"
DATA_ACESSO = "03/11/2026"
# ====================================================================================

RAIZ = Path(__file__).resolve().parents[1]
T, F = RAIZ / "results/tables", RAIZ / "results/figures"
K = json.loads((T / "03_numeros_chave.json").read_text())

def n(x, d=0):          # número no padrão pt-BR
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def rs(x, d=0): return "R$ " + n(x, d)
def mi(x, d=1): return "R$ " + n(x / 1e6, d) + " milhões"
def pc(x, d=1): return n(x, d) + "%"
def ph(txt):            # destaca campo a preencher
    return f'<font backColor="#FFF176">{txt}</font>'

# ---------------------------------------------------------------- estilos
ss = getSampleStyleSheet()
AZUL = colors.HexColor("#1F3A5F")
corpo = ParagraphStyle("corpo", parent=ss["Normal"], fontName="Helvetica", fontSize=10, leading=14.2,
                       alignment=TA_JUSTIFY, spaceAfter=6)
peq = ParagraphStyle("peq", parent=corpo, fontSize=8.5, leading=11, alignment=0, spaceAfter=2)
legenda = ParagraphStyle("leg", parent=peq, textColor=colors.HexColor("#444444"), spaceAfter=10)
h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=AZUL,
                    spaceBefore=12, spaceAfter=7)
h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, textColor=AZUL,
                    spaceBefore=9, spaceAfter=4)
cel = ParagraphStyle("cel", parent=peq, fontSize=8.3, leading=10.3)
celh = ParagraphStyle("celh", parent=cel, fontName="Helvetica-Bold", textColor=colors.white)
bullet = ParagraphStyle("bul", parent=corpo, leftIndent=14, bulletIndent=3, spaceAfter=3)
capa_t = ParagraphStyle("capa_t", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=22, leading=27,
                        textColor=AZUL, alignment=TA_CENTER)
capa_s = ParagraphStyle("capa_s", parent=corpo, fontSize=12, alignment=TA_CENTER, leading=17)

def P(t, s=corpo): return Paragraph(t, s)
def B(t): return Paragraph(t, bullet, bulletText="•")

def tabela(linhas, larguras, cab=True, zebra=True, alinha_dir_a_partir=1):
    dados = [[Paragraph(str(c), celh if (cab and i == 0) else cel) for c in l] for i, l in enumerate(linhas)]
    t = Table(dados, colWidths=[w * cm for w in larguras], repeatRows=1 if cab else 0)
    est = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3),
           ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#CCCCCC"))]
    if cab: est.append(("BACKGROUND", (0, 0), (-1, 0), AZUL))
    if zebra:
        for i in range(1, len(linhas)):
            if i % 2 == 0: est.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F2F5F9")))
    t.setStyle(TableStyle(est))
    return t

def fig(nome, largura=16.5):
    from PIL import Image as PI
    w, h = PI.open(F / nome).size
    return Image(str(F / nome), width=largura * cm, height=largura * cm * h / w)

def rodape(c, d):
    c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#666666"))
    c.drawString(2 * cm, 1.2 * cm, "AV3 – Análises de Negócios com Uso de Big Data")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {d.page}")
    c.restoreState()

# ---------------------------------------------------------------- dados
inv = pd.read_csv(T / "01_inventario_volume.csv")
nulos = pd.read_csv(T / "02_qualidade_nulos_brasil.csv")
prob = pd.read_csv(T / "02_qualidade_problemas_brasil.csv")
ad = pd.read_csv(T / "02_qualidade_antes_depois_salvador.csv")
norm = pd.read_csv(T / "02_normalizacao_assimetria.csv")
g1 = pd.read_csv(T / "03_E1_por_grupo.csv", index_col=0)
hosp = pd.read_csv(T / "03_E1_hospitais.csv", dtype={"cnes": str})
cxg = pd.read_csv(T / "03_E2_complexidade_por_grupo.csv")
cxa = pd.read_csv(T / "03_E2_complexidade_geral.csv", index_col=0)
kw = pd.read_csv(T / "03_E2_kruskal_grupos.csv")
org = pd.read_csv(T / "03_E3_origem.csv", index_col=0)
top_o = pd.read_csv(T / "03_E3_top10_municipios_origem.csv")
mw = pd.read_csv(T / "03_E3_mannwhitney.csv")
dec = pd.read_csv(T / "03_E3_decomposicao.csv")
reg = pd.read_csv(T / "03_regressao.csv", index_col=0)
top_p = pd.read_csv(T / "03_E2_top10_procedimentos.csv")
tot_row = inv[inv.mes == "TOTAL"].iloc[0]
d = K["decomposicao"]; m2 = K["M2_efeitos_nr"]; m3 = K["M3_efeitos_nr"]; ms = K["M3_sem_genericos"]; mg = K["M3_so_genericos"]
aq = ad.set_index("etapa")["registros"]

S = []   # story
# ================================================================= CAPA
S += [Spacer(1, 2.2 * cm), P("Disciplina", capa_s),
      P("<b>Análises de Negócios com Uso de Big Data</b>", capa_s), P("Trabalho avaliativo AV3", capa_s),
      Spacer(1, 1.6 * cm),
      P("Rede hospitalar do SUS em Salvador (jan–jun/2024): recursos, alta complexidade e pacientes de outros municípios", capa_t),
      Spacer(1, 0.8 * cm),
      P("Análise estatística de 5,56 milhões de registros do SIH/SUS 2024", capa_s), Spacer(1, 1.6 * cm),
      P("<b>Integrantes</b>", capa_s)]
S += [P(ph(nome), capa_s) for nome in INTEGRANTES]
S += [Spacer(1, 1.2 * cm),
      P(f'<b>Repositório no GitHub:</b> <link href="{URL_GITHUB}" color="blue">{ph(URL_GITHUB)}</link>', capa_s),
      P(f'<b>Vídeo de apresentação:</b> <link href="{URL_VIDEO}" color="blue">{ph(URL_VIDEO)}</link>', capa_s),
      Spacer(1, 1.2 * cm), P(f"Data de acesso à base: {DATA_ACESSO}", capa_s), PageBreak()]

# ================================================================= RESUMO
S += [P("Resumo executivo", h1),
      P(f"Este trabalho investiga, com dados reais do Sistema de Informações Hospitalares do SUS (SIH/SUS), "
        f"como os procedimentos hospitalares e os recursos aprovados em Salvador, entre janeiro e junho de 2024, "
        f"se distribuem entre hospitais públicos e conveniados, e qual o impacto da alta complexidade e dos pacientes "
        f"vindos de outros municípios nos custos da rede. A base nacional (12 arquivos, {n(tot_row.registros)} registros, "
        f"{n(tot_row.csv_MB / 1000, 2)} GB em CSV) foi importada, perfilada e convertida para Parquet; o recorte de "
        f"Salvador reúne {n(K['registros'])} registros, {K['hospitais']} estabelecimentos e {mi(K['valor_total'])} em valor aprovado."),
      P("<b>Principais resultados</b>", corpo),
      B(f"<b>Distribuição:</b> hospitais públicos concentram {pc(K['pct_valor_publico'])} do valor e {pc(K['pct_qtd_publico'])} "
        f"dos procedimentos; conveniados/contratados (sem fins lucrativos e privados) respondem por {pc(K['pct_valor_conveniado'])} do valor. "
        f"Cinco hospitais reúnem {pc(K['top5_pct_valor'])} dos recursos."),
      B(f"<b>Alta complexidade:</b> representa apenas {pc(K['pct_proc_alta'])} dos procedimentos, mas {pc(K['pct_valor_alta'])} do valor; "
        f"o custo médio por procedimento é {rs(K['custo_medio_alta'])}, cerca de 5 vezes o da média complexidade ({rs(K['custo_medio_media'])})."),
      B(f"<b>Pacientes de outros municípios:</b> geram {pc(K['pct_valor_nao_residente'])} do valor ({mi(K['valor_nao_residente'])}) e "
        f"{pc(K['pct_valor_alta_nao_residente'])} de todo o valor da alta complexidade; a participação é estável ao longo dos meses "
        f"({pc(K['pct_nr_mensal_min'])} a {pc(K['pct_nr_mensal_max'])})."),
      B(f"<b>Custo:</b> o custo médio por procedimento dos pacientes de fora é {rs(d['custo_nr'])}, contra {rs(d['custo_r'])} dos residentes; "
        f"{pc(d['pct_comp'], 0)} da diferença decorre do maior peso da alta complexidade. Comparando o mesmo procedimento no mesmo hospital, "
        f"o paciente de fora em alta complexidade custa {pc(m3['alta_pct'], 0)} mais, mas esse efeito vem de dois procedimentos genéricos "
        f"(cirurgias múltiplas e procedimentos sequenciais em oncologia, {pc(ms['pct_valor_excluido'], 0)} do valor): sem eles a diferença cai para "
        f"{pc(ms['alta_pct'], 1)} e deixa de ser significativa."),
      P("As conclusões descrevem associações nos dados de faturamento aprovado; não identificam causas clínicas (ver Seção 8).", corpo),
      PageBreak()]

# ================================================================= 1 CONTEXTO
S += [P("1. Contexto e problema de negócio", h1),
      P("Salvador é o principal polo hospitalar da Bahia e atende, além de seus moradores, pacientes encaminhados de outros municípios. "
        "Para um gestor do SUS, saber <i>quem presta</i> os serviços (hospitais públicos ou conveniados), <i>quanto custa</i> a "
        "alta complexidade e <i>quanto da rede é consumido por pacientes de fora</i> é essencial para planejar financiamento, "
        "pactuação regional e distribuição de leitos."),
      P("<b>Pergunta de negócio.</b> Como o volume de procedimentos hospitalares e os recursos financeiros aprovados pelo SUS em Salvador "
        "(jan–jun/2024) se distribuem entre hospitais públicos e conveniados, e qual o impacto da alta complexidade e dos pacientes "
        "vindos de outros municípios nos custos da rede?"),
      P("Desdobramos a pergunta em três eixos:", corpo),
      B("<b>E1 – Distribuição:</b> quanto do volume e do valor está em hospitais públicos, sem fins lucrativos e privados? Há concentração em poucos hospitais?"),
      B("<b>E2 – Complexidade:</b> qual o peso e o custo da alta complexidade, e ela se distribui de forma diferente entre os tipos de prestador?"),
      B("<b>E3 – Origem do paciente:</b> qual a participação de pacientes não residentes e como ela se relaciona com a complexidade e com o custo por procedimento?"),
      P("<b>Definições operacionais.</b> <i>Público</i> = grupo de natureza jurídica “PÚBLICO” da base. <i>Conveniado/contratado</i> = hospitais "
        "“sem fins lucrativos” (filantrópicos) somados aos “privados”: estabelecimentos não públicos que prestam serviço ao SUS (todos os "
        "registros da base são faturamento SUS). <i>Paciente não residente</i> = município de residência diferente de Salvador (outro município "
        "da Bahia ou outra UF). <i>Custo unitário</i> = valor aprovado dividido pela quantidade de procedimentos de cada linha.")]

# ================================================================= 2 DADOS
S += [P("2. Obtenção da base e identificação da origem", h1),
      P(f"<b>Base:</b> SIH/SUS – Procedimentos hospitalares do SUS, 2024 (Ministério da Saúde/DATASUS), distribuída em 12 arquivos CSV mensais "
        f"(<i>sih_procedimentos_hospitalares_sus_&lt;mês&gt;_2024.csv</i>). <b>Link específico do dataset:</b> {ph(URL_DATASET)}. "
        f"<b>Data de acesso:</b> {DATA_ACESSO}."),
      P("Cada linha corresponde a uma combinação de mês × estabelecimento (CNES) × município de residência do paciente × procedimento × "
        "financiamento, com a quantidade de procedimentos e o valor aprovado. Não há linha por paciente nem por internação."),
      P("<b>Volume (exigido pelo enunciado)</b>", h2)]
S += [tabela([["Item", "Valor"],
              ["Arquivos", "12 CSV mensais (separador “;”, decimal com vírgula)"],
              ["Registros (Brasil, 2024)", n(tot_row.registros)],
              ["Variáveis", str(int(tot_row.variaveis))],
              ["Tamanho em CSV", f"{n(tot_row.csv_MB, 0)} MB (cerca de {n(tot_row.csv_MB / 1000, 2)} GB)"],
              ["Tamanho em Parquet (após conversão)", f"{n(tot_row.parquet_MB, 0)} MB"],
              ["Volume efetivamente processado", f"100% da base (perfil de qualidade em {n(tot_row.registros)} registros)"],
              ["Recorte analítico (Salvador, jan–jun/2024)", f"{n(aq['Recorte Salvador, jan-jun/2024 (bruto)'])} registros brutos; {n(K['registros'])} após limpeza"]],
             [6, 10.5]), Spacer(1, 4),
      P("A leitura do CSV foi feita em blocos de 64 MB (pyarrow) para caber na memória e gravada em Parquet com compressão Snappy "
        "(redução de cerca de 94% do tamanho). As consultas de perfil usam DuckDB diretamente sobre os 12 arquivos Parquet.", corpo),
      P("<b>Justificativa e limites do recorte.</b> O recorte (hospitais localizados em Salvador, código IBGE 292740, de janeiro a junho de 2024) "
        "decorre diretamente da pergunta e ainda supera 50 mil registros. Limitações: (i) seis meses não permitem avaliar sazonalidade anual; "
        "(ii) a unidade de análise é a linha agregada, e não o paciente; (iii) a base cobre apenas faturamento aprovado pelo SUS.", corpo),
      P("<b>Variáveis utilizadas</b>", h2),
      tabela([["Variável", "Descrição", "Uso"],
              ["ANO_MES, IBGE, MUNICIPIO, UF", "Competência e município do estabelecimento", "Recorte"],
              ["CNES, NOME_FANTASIA, CNPJ", "Identificação do estabelecimento", "Chave de hospital"],
              ["NATUREZA_JURIDICA, GRUPO_NAT_JUR", "Natureza jurídica e grupo (público, privado, sem fins lucrativos)", "E1"],
              ["IBGE_MUNICIPIO_PACIENTE", "Município de residência do paciente", "E3"],
              ["FINANCIAMENTO", "MAC ou FAEC", "Controle"],
              ["PROCEDIMENTO", "Código SIGTAP e nome do procedimento", "Efeitos fixos"],
              ["COMPLEXIDADE_PROCEDIMENTO", "Média ou alta complexidade", "E2"],
              ["QUANTIDADE, VALOR", "Procedimentos aprovados e valor aprovado (R$)", "Custos"]],
             [6.2, 7.2, 3.1])]

# ================================================================= 3 QUALIDADE
S += [P("3. Análise exploratória e qualidade dos dados", h1),
      P("O perfil de qualidade foi calculado sobre a base nacional completa (todos os meses), para demonstrar que os problemas não são "
        "particulares do recorte. Os problemas encontrados e o tratamento adotado estão na tabela abaixo.")]
mapa_trat = {
    "Complexidade com acento corrompido ('M dia')": "Padronizada pelo código (02/03) – a categoria não pode ser duplicada",
    "CNPJ ausente": "Mantido; a chave de análise é o CNES (sem nulos)",
    "VALOR igual a zero": "Removidos do recorte (3 linhas), pois impedem custo unitário em escala log",
    "VALOR negativo": "Nenhum caso", "QUANTIDADE <= 0": "Nenhum caso",
    "Código IBGE do paciente inválido (UF)": "Nenhum caso (validado: 6 dígitos e UF existente)",
    "Valor unitário > R$ 100 mil por procedimento": "Mantidos e sinalizados; análise por mediana, log e sensibilidade",
}
linhas = [["Problema de qualidade (Brasil, 12 meses)", "Registros", "%", "Tratamento"]]
for _, r in prob.iterrows():
    nome = r.problema if not r.problema.startswith("Duplicatas") else "Duplicatas pela chave (mês, CNES, município do paciente, financiamento, procedimento, complexidade)"
    linhas.append([nome, n(r.registros), pc(r.pct, 2), mapa_trat.get(r.problema, "Nenhuma duplicata; verificação registrada")])
S += [tabela(linhas, [6.2, 2.1, 1.6, 6.6]), Spacer(1, 6),
      P("<b>Outros achados.</b> (a) <i>VALOR</i> e <i>QUANTIDADE</i> chegam como texto com vírgula decimal e foram convertidos para número. "
        "(b) Variáveis categóricas trazem código e rótulo concatenados (“1023 - ÓRGÃO PÚBLICO…”) e foram separadas. "
        "(c) A classificação público/privado merece cautela: o Hospital Espanhol aparece como órgão público estadual e o Hospital Família Sagrada como "
        "municipal; como a natureza vem do cadastro, mantivemos a classificação e testamos a sensibilidade removendo esses dois hospitais (Seção 6). "
        "(d) A distribuição do valor é muito assimétrica (mediana R$ 1.257 por linha; P99 próximo de R$ 64 mil).", corpo),
      tabela([["Etapa de preparação (Salvador, jan–jun/2024)", "Registros"]] +
             [[e, n(v)] for e, v in aq.items()], [11.5, 3.5]), Spacer(1, 4),
      P("As linhas sinalizadas como outliers (critério do intervalo interquartil sobre o log do custo unitário, por complexidade) não foram "
        "removidas: são procedimentos de alto custo legítimos (por exemplo, transplante de fígado, tratamento com cirurgias múltiplas e tratamento de doenças bacterianas) e fazem parte do problema "
        "de negócio. Foram tratados com métodos robustos e testes de sensibilidade.", corpo)]

# ================================================================= 4 NORMALIZAÇÃO
s_raw = norm.iloc[0]; s_log = norm.iloc[1]
S += [P("4. Preparação e normalização", h1),
      P(f"O custo unitário apresenta forte assimetria à direita (assimetria = {n(s_raw.assimetria, 2)}; curtose = {n(s_raw.curtose, 1)}), o que "
        f"viola as premissas de testes paramétricos e de regressão linear. A transformação logarítmica reduz a assimetria para "
        f"{n(s_log.assimetria, 2)} e a curtose para {n(s_log.curtose, 2)} (Figura 1). Adotamos portanto <b>ln(custo unitário)</b> como variável de "
        f"análise inferencial, e interpretamos os coeficientes como variações percentuais. Para médias e totais usamos valores em reais, "
        f"ponderados pela quantidade."),
      fig("fig01_normalizacao.png", 15.5),
      P("Figura 1 – Distribuição do custo unitário antes e depois da transformação logarítmica.", legenda),
      P("<b>Padronização (z-score) e escalonamento.</b> A padronização foi calculada para avaliação (a assimetria não muda, apenas a escala), "
        "mas não foi necessária: os modelos usam uma única variável contínua em log e preditores binários, e os testes de postos "
        "(Kruskal-Wallis e Mann-Whitney) são invariantes a transformações monótonas. Não aplicamos min-max nem normalização de variáveis "
        "categóricas, pois não há algoritmos baseados em distância. O teste de Shapiro-Wilk em amostra de 5.000 linhas ainda rejeita normalidade "
        "exata (como esperado em dados reais), por isso usamos testes não paramétricos como análise principal e a regressão com erros-padrão "
        "robustos agrupados por hospital como complemento.", corpo)]

# ================================================================= 5 E1
S += [P("5. Resultados", h1), P("5.1 E1 – Distribuição entre públicos e conveniados", h2)]
l = [["Tipo de prestador", "Hospitais", "Procedimentos", "% proc.", "Valor aprovado", "% valor", "Custo médio (R$/proc.)"]]
for g, r in g1.iterrows():
    l.append([g, n(r.hospitais), n(r.procedimentos), pc(r.pct_procedimentos), mi(r["valor_R$"]), pc(r.pct_valor), n(r["custo_medio_R$"], 0)])
l.append(["<b>Total</b>", n(K["hospitais"]), n(K["qtd_total"]), "100%", mi(K["valor_total"]), "100%", n(K["custo_medio_geral"], 0)])
S += [tabela(l, [3.4, 1.7, 2.6, 1.6, 3, 1.6, 2.6]), P("Tabela 1 – Volume e recursos por tipo de prestador (Salvador, jan–jun/2024).", legenda),
      P(f"Os hospitais públicos concentram {pc(K['pct_valor_publico'])} do valor e {pc(K['pct_qtd_publico'])} dos procedimentos; os conveniados/contratados, "
        f"{pc(K['pct_valor_conveniado'])} do valor. Os 10 hospitais sem fins lucrativos respondem por quase todo o setor conveniado "
        f"({pc(g1.loc['Sem fins lucrativos', 'pct_valor'])} do valor); os privados têm presença marginal ({pc(g1.loc['Privado', 'pct_valor'])}). "
        f"Há concentração em poucos estabelecimentos: os 5 maiores respondem por {pc(K['top5_pct_valor'])} do valor e os 10 maiores por "
        f"{pc(K['top10_pct_valor'])} (HHI = {n(K['hhi_hospitais'], 0)}, baixo em termos de mercado, mas com dois hospitais acima de 15% cada)."),
      fig("fig02_grupos_complexidade.png", 15.5), P("Figura 2 – Recursos por tipo de prestador e composição por complexidade.", legenda)]
l = [["Hospital", "Tipo", "Valor (R$ mi)", "% da rede", "% alta compl.", "% pac. de fora"]]
for _, r in hosp.head(8).iterrows():
    l.append([r.hospital.title(), r.grupo, n(r["valor_R$"] / 1e6, 1), pc(r.pct_valor_rede), pc(r.pct_valor_alta, 0), pc(r.pct_valor_nao_residente, 0)])
S += [tabela(l, [5.6, 3, 1.9, 1.8, 2, 2.2]), P("Tabela 2 – Oito maiores hospitais por valor aprovado. Lista completa: results/tables/03_E1_hospitais.csv.", legenda),
      fig("fig05_hospitais.png", 13.5), P("Figura 3 – Doze maiores hospitais, separando pacientes de Salvador e de fora.", legenda)]

# ================================================================= 5.2 E2
S += [P("5.2 E2 – Alta complexidade", h2),
      P(f"A alta complexidade corresponde a {pc(K['pct_proc_alta'])} dos procedimentos e a {pc(K['pct_valor_alta'])} do valor. O custo médio por procedimento é "
        f"{rs(K['custo_medio_alta'])} contra {rs(K['custo_medio_media'])} da média complexidade. O perfil difere entre os tipos de prestador "
        f"(qui-quadrado = {n(K['E2_chi2_grupo_cx']['chi2'], 0)}, gl = 2, p &lt; 0,001, V de Cramér = {n(K['E2_chi2_grupo_cx']['cramer_v'], 2)}, efeito pequeno a moderado):")]
l = [["Tipo de prestador", "Alta compl. – valor", "% do valor do grupo", "% dos proc. do grupo", "Custo médio alta (R$)", "Custo médio média (R$)"]]
for g in ["Público", "Sem fins lucrativos", "Privado"]:
    a = cxg[(cxg.grupo == g) & (cxg.complexidade == "Alta")].iloc[0]; m = cxg[(cxg.grupo == g) & (cxg.complexidade == "Média")].iloc[0]
    l.append([g, mi(a["valor_R$"]), pc(a.pct_valor_no_grupo), pc(a.pct_proc_no_grupo), n(a["custo_medio_R$"], 0), n(m["custo_medio_R$"], 0)])
S += [tabela(l, [3.4, 3, 2.6, 2.6, 2.6, 2.6]), P("Tabela 3 – Alta complexidade por tipo de prestador.", legenda),
      P(f"Em termos absolutos, os hospitais públicos executam a maior parte da alta complexidade ({mi(cxg[(cxg.grupo=='Público')&(cxg.complexidade=='Alta')].iloc[0]['valor_R$'])}). "
        f"Em termos relativos, porém, os conveniados dependem mais dela: {pc(cxg[(cxg.grupo=='Sem fins lucrativos')&(cxg.complexidade=='Alta')].iloc[0].pct_valor_no_grupo)} "
        f"do valor dos sem fins lucrativos é alta complexidade, contra {pc(cxg[(cxg.grupo=='Público')&(cxg.complexidade=='Alta')].iloc[0].pct_valor_no_grupo)} dos públicos. "
        f"Dentro de cada nível de complexidade, o custo unitário também difere entre os grupos (Kruskal-Wallis: média complexidade, H = {n(kw.iloc[0].H, 1)}; "
        f"alta complexidade, H = {n(kw.iloc[1].H, 1)}; ambos p &lt; 0,001). Na alta complexidade, a mediana é maior nos públicos "
        f"({rs(kw.iloc[1]['mediana_Público'])}) que nos sem fins lucrativos ({rs(kw.iloc[1]['mediana_Sem fins lucrativos'])}), o que pode refletir o mix de procedimentos "
        f"dentro da alta complexidade (a ser verificado) e não necessariamente eficiência."),
      P("<b>Nota estatística:</b> com mais de 50 mil linhas, quase qualquer diferença é “significativa”; por isso reportamos tamanhos de efeito e "
        "medianas junto aos valores-p.", corpo)]

# ================================================================= 5.3 E3
S += [P("5.3 E3 – Pacientes de outros municípios e impacto nos custos", h2)]
l = [["Origem do paciente", "% procedimentos", "% valor", "Valor (R$ mi)", "Custo médio (R$)", "% valor em alta compl."]]
for o in ["Salvador", "Outro município da BA", "Outra UF"]:
    r = org.loc[o]; l.append([o, pc(r.pct_proc), pc(r.pct_valor), n(r["valor_R$"] / 1e6, 1), n(r["custo_medio_R$"], 0), pc(r.pct_valor_alta, 0)])
S += [tabela(l, [4, 2.5, 2, 2.5, 2.6, 2.9]), P("Tabela 4 – Origem do paciente (Salvador, jan–jun/2024).", legenda),
      P(f"Pacientes que não residem em Salvador representam {pc(K['pct_proc_nao_residente'])} dos procedimentos, mas {pc(K['pct_valor_nao_residente'])} do valor "
        f"aprovado, porque sua demanda é mais concentrada em alta complexidade: {pc(d['pct_alta_nr'])} dos procedimentos de não residentes são de alta "
        f"complexidade, contra {pc(d['pct_alta_r'])} entre residentes. Os não residentes respondem por {pc(K['pct_valor_alta_nao_residente'])} de todo o valor de alta complexidade. "
        f"Quase todos vêm de outros municípios baianos; outras UF somam apenas {pc(K['pct_valor_Outra UF'])} do valor. A associação entre complexidade e condição de "
        f"não residente é estatisticamente significativa (qui-quadrado = {n(K['E3_chi2_cx_naoresidente']['chi2'], 0)}, p &lt; 0,001, V = {n(K['E3_chi2_cx_naoresidente']['cramer_v'], 2)})."),
      fig("fig03_origem_paciente.png", 15.5), P("Figura 4 – Origem do paciente por tipo de prestador e por complexidade (% do valor).", legenda),
      fig("fig06_serie_mensal.png", 15.5),
      P(f"Figura 5 – Série mensal. A participação dos não residentes é estável ({pc(K['pct_nr_mensal_min'])} a {pc(K['pct_nr_mensal_max'])}), indicando um padrão estrutural da rede, e não um pico pontual.", legenda)]
l = [["Município de residência", "Valor (R$ mi)", "% do valor total", "% em alta compl."]]
for _, r in top_o.iterrows():
    l.append([r.municipio, n(r["valor_R$"] / 1e6, 2), pc(r.pct_valor_total, 2), pc(r.pct_valor_alta, 0)])
S += [tabela(l, [6, 3, 3.5, 3.5]),
      P(f"Tabela 5 – Dez principais municípios de origem (fora de Salvador); juntos somam {pc(K['top10_origem_pct_valor'])} do valor da rede. "
        f"A origem é pulverizada: {n(K['municipios_origem'])} municípios aparecem na base.", legenda)]

S += [P("<b>Impacto no custo por procedimento.</b> O custo médio por procedimento dos não residentes é "
        f"{rs(d['custo_nr'])} contra {rs(d['custo_r'])} dos residentes (diferença de {rs(d['dif'])}). Uma decomposição do tipo Oaxaca-Blinder "
        f"separa a diferença em (i) efeito de composição, ou seja, maior peso da alta complexidade ({rs(d['composicao'])}; {pc(d['pct_comp'], 0)}) e "
        f"(ii) efeito do custo dentro da mesma complexidade ({rs(d['preco'])}; {pc(d['pct_preco'], 0)}).", corpo)]
mm, ma = mw.iloc[0], mw.iloc[1]
S += [P(f"Comparando apenas as linhas do mesmo nível de complexidade (Mann-Whitney), as medianas são parecidas: na média complexidade {rs(mm.mediana_nao_res)} (não residentes) "
        f"contra {rs(mm.mediana_res)} (residentes; p = {n(mm.p, 2)}), e na alta complexidade {rs(ma.mediana_nao_res)} contra {rs(ma.mediana_res)} (p &lt; 0,001, mas correlação "
        f"bisserial por postos de apenas {n(ma.rank_biserial, 2)}, efeito muito pequeno). Isso sugere que a diferença restante da decomposição vem do <i>mix de "
        f"procedimentos dentro da complexidade</i>, e não de um preço maior para o mesmo procedimento. Para testar isso, estimamos regressões."),
      fig("fig04_boxplot_custo.png", 12)]
S += [P("Figura 6 – Custo unitário por complexidade e origem do paciente (escala logarítmica; sem pontos extremos).", legenda)]

# ================================================================= 6 REGRESSÃO
def lin(modelo, var, rotulo):
    r = reg[(reg.modelo == modelo) & (reg.index == var)].iloc[0]
    import numpy as _np
    lo, hi = 100 * (_np.exp(r.ic95_inf) - 1), 100 * (_np.exp(r.ic95_sup) - 1)
    return [rotulo, n(r.efeito_pct, 1) + "%", f"{n(lo, 0)}% a {n(hi, 0)}%", "&lt; 0,001" if r.p < 0.001 else n(r.p, 3)]
mod1 = "M1 – completo"; mod2 = "M2 – efeitos fixos de procedimento"; mod3 = "M3 – efeitos fixos de procedimento e de hospital"
S += [P("6. Modelagem estatística (regressão linear em log)", h1),
      P("Para separar efeitos, estimamos modelos de regressão de <i>ln(custo unitário)</i> com erros-padrão robustos agrupados por hospital "
        f"({K['regressao']['clusters']} <i>clusters</i>), pois linhas do mesmo hospital não são independentes. Não treinamos modelos de machine learning, conforme o enunciado. Os modelos são:"),
      B("<b>M1:</b> complexidade, não residente, interação complexidade × não residente, tipo de prestador e financiamento."),
      B("<b>M2:</b> acrescenta efeitos fixos de procedimento (1.169 códigos SIGTAP), comparando o mesmo procedimento."),
      B("<b>M3:</b> acrescenta também efeitos fixos de hospital, comparando o mesmo procedimento no mesmo estabelecimento."),
      Spacer(1, 4)]
l = [["Efeito (variação % no custo unitário mediano)", "Efeito", "IC 95% (do efeito)", "p"],
     ["<b>M1</b> – Alta vs média complexidade"] + lin(mod1, "alta_complexidade", "")[1:],
     ["<b>M1</b> – Não residente (média complexidade)"] + lin(mod1, "nao_residente", "")[1:],
     ["<b>M1</b> – Sem fins lucrativos vs público"] + lin(mod1, "sem_fins_lucrativos", "")[1:],
     ["<b>M1</b> – Privado vs público"] + lin(mod1, "privado", "")[1:],
     ["<b>M1</b> – FAEC vs MAC"] + lin(mod1, "faec", "")[1:],
     ["<b>M2</b> – Não residente (média complexidade)", f"{n(m2['media_pct'], 1)}%", "—", "&lt; 0,01"],
     ["<b>M2</b> – Não residente (alta complexidade)", f"{n(m2['alta_pct'], 1)}%", f"{n(m2['alta_ic_inf'], 0)}% a {n(m2['alta_ic_sup'], 0)}%", "&lt; 0,001"],
     ["<b>M3</b> – Não residente (média complexidade)", f"{n(m3['media_pct'], 1)}%", "—", "&lt; 0,001"],
     ["<b>M3</b> – Não residente (alta complexidade)", f"{n(m3['alta_pct'], 1)}%", f"{n(m3['alta_ic_inf'], 0)}% a {n(m3['alta_ic_sup'], 0)}%", "&lt; 0,001"],
     ["<b>M3 sem genéricos</b> – Não residente (média compl.)", f"{n(ms['media_pct'], 1)}%", "—", "&lt; 0,001"],
     ["<b>M3 sem genéricos</b> – Não residente (alta compl.)", f"{n(ms['alta_pct'], 1)}%", f"{n(ms['alta_ic_inf'], 1)}% a {n(ms['alta_ic_sup'], 1)}%", n(ms['alta_p'], 2)],
     ["<b>M3 só genéricos</b> – Não residente (alta compl.)", f"{n(mg['alta_pct'], 1)}%", f"{n(mg['alta_ic_inf'], 0)}% a {n(mg['alta_ic_sup'], 0)}%", n(mg['alta_p'], 3)]]
S += [tabela(l, [7.6, 2.2, 4.4, 2.3]), P("Tabela 6 – Principais efeitos estimados. “Genéricos” = tratamento com cirurgias múltiplas e procedimentos sequenciais em oncologia. Coeficientes completos: results/tables/03_regressao.csv.", legenda),
      P(f"<b>Leitura.</b> (1) A complexidade é, de longe, o principal fator de custo: a alta complexidade multiplica o custo unitário mediano por cerca de "
        f"{n(1 + K['efeito_alta_pct'] / 100, 1)} (M1, R<super>2</super> = {n(K['regressao']['R2_M1'], 2)}). (2) No M1, a condição de não residente e o tipo de prestador "
        f"não têm efeito estatisticamente distinguível de zero, o que confirma que a diferença bruta de custo vem principalmente do perfil de procedimentos. "
        f"(3) Quando comparamos o <i>mesmo procedimento</i> (M2) e o <i>mesmo procedimento no mesmo hospital</i> (M3), a alta complexidade de pacientes de fora aparece "
        f"{n(m3['alta_pct'], 0)}% mais cara (IC 95%: {n(m3['alta_ic_inf'], 0)}% a {n(m3['alta_ic_sup'], 0)}%). Porém, esse resultado é guiado por dois procedimentos <i>genéricos</i>, "
        f"que agrupam cirurgias diferentes sob o mesmo código: “tratamento com cirurgias múltiplas” e “procedimentos sequenciais em oncologia” "
        f"({n(ms['linhas_excluidas'])} linhas; {pc(ms['pct_valor_excluido'], 0)} do valor, e 14,9% do valor total só no primeiro, na versão de alta complexidade). "
        f"Excluindo-os, a diferença na alta complexidade cai para {n(ms['alta_pct'], 1)}% (IC 95%: {n(ms['alta_ic_inf'], 1)}% a {n(ms['alta_ic_sup'], 1)}%; p = {n(ms['alta_p'], 2)}), "
        f"ou seja, <b>não há evidência de que o mesmo procedimento específico custe mais para o paciente de fora</b>. Nos genéricos, o custo unitário depende do que foi feito dentro do código, "
        f"e os dados não permitem separar maior gravidade de maior preço. Na média complexidade, o custo é de {n(abs(ms['media_pct']), 0)}% a {n(abs(m3['media_pct']), 0)}% menor para pacientes de fora, sem explicação disponível na base. "
        f"(4) O financiamento FAEC (compensação estratégica) está associado a custos unitários bem maiores (M1: +{n(reg[(reg.modelo == mod1) & (reg.index == 'faec')].iloc[0].efeito_pct, 0)}%)."),
      P("<b>Robustez.</b> Repetimos o M1 (a) sem os dois hospitais de natureza jurídica duvidosa, (b) com o custo winsorizado em 1%/99% e (c) sem os outliers "
        "sinalizados pelo IQR. Os sinais e a significância dos coeficientes principais não mudaram (tabela completa no repositório). "
        "Para M2/M3, a única verificação de robustez feita foi a exclusão dos procedimentos genéricos, que alterou a conclusão; outliers e winsorização não foram reestimados nesses modelos (limitação).", corpo)]

# ================================================================= 7 CONCLUSÕES
S += [P("7. Conclusões para a gestão", h1),
      B(f"<b>A rede de Salvador é regional.</b> Metade do valor aprovado ({mi(K['valor_nao_residente'])}) atende pacientes de outros municípios, "
        f"sobretudo da Bahia, e essa parcela é estável no semestre. O planejamento de financiamento e a pactuação regional não devem considerar apenas a população de Salvador."),
      B(f"<b>O custo da rede é decidido pela alta complexidade.</b> Com {pc(K['pct_proc_alta'])} dos procedimentos, ela absorve {pc(K['pct_valor_alta'])} dos recursos, e "
        f"{pc(K['pct_valor_alta_nao_residente'])} desse valor é de pacientes de fora. Salvador funciona como referência de alta complexidade para o interior."),
      B(f"<b>Os públicos sustentam o volume; os conveniados, a alta complexidade relativa.</b> Públicos têm {pc(K['pct_qtd_publico'])} dos procedimentos, mas "
        f"mais da metade do valor dos filantrópicos vem de alta complexidade. A dependência de poucos hospitais (5 hospitais = {pc(K['top5_pct_valor'])} do valor) "
        f"é um risco operacional para a rede."),
      B(f"<b>O custo maior dos pacientes de fora vem do perfil do que é feito, não de um preço maior pelo mesmo procedimento.</b> "
        f"Cerca de {pc(d['pct_comp'], 0)} da diferença de {rs(d['dif'])} por procedimento é explicada pelo peso da alta complexidade, e o restante concentra-se em procedimentos genéricos "
        f"(cirurgias múltiplas e sequenciais em oncologia), em que a base não distingue o conteúdo. Para procedimentos específicos, a diferença é de cerca de {n(ms['alta_pct'], 0)}% e não significativa."),
      P("<b>Recomendações:</b> (1) monitorar mensalmente a participação de não residentes por hospital e por complexidade; (2) comparar hospitais pelo custo por procedimento "
        "<i>ajustado pelo mix</i>, e não pelo custo médio bruto; (3) tratar separadamente os procedimentos genéricos (cirurgias múltiplas e sequenciais), "
        "que somam um quarto do valor, cruzando-os com diagnóstico e dias de permanência (dados não disponíveis nesta base) antes de qualquer decisão de repasse.", corpo)]

# ================================================================= 8 LIMITAÇÕES
S += [P("8. Limitações", h1),
      B("A base é agregada por hospital × município do paciente × procedimento; não há paciente, diagnóstico, gravidade nem dias de permanência. "
        "<i>QUANTIDADE</i> é quantidade de procedimentos, não de internações."),
      B("O <i>valor aprovado</i> é um valor de faturamento SUS, não o custo real de produção do hospital."),
      B("Seis meses de dados; sem comparação com anos anteriores. A estabilidade mensal observada não garante o mesmo padrão no ano."),
      B("Procedimentos genéricos (cirurgias múltiplas e sequenciais em oncologia) agrupam conteúdos diferentes e somam 25% do valor; o custo unitário neles é pouco interpretável com esta base."),
      B("Os resultados do M2/M3 são associações; não se pode atribuir o maior custo da alta complexidade de pacientes de fora a uma causa específica."),
      B("A classificação público/conveniado depende do cadastro (natureza jurídica); dois hospitais têm classificação questionável, testada na robustez."),
      B("Valores-p são muito sensíveis ao tamanho da amostra; priorizamos tamanhos de efeito. A inferência usa 44 hospitais como <i>clusters</i>, número moderado."),
      B("Nomes de municípios de origem vêm da própria base e só existem para municípios que possuem hospital na base; não há população para calcular taxas per capita.")]

# ================================================================= 9 REPRODUTIBILIDADE
S += [P("9. Reprodutibilidade e ferramentas", h1),
      P(f"Código, tabelas e figuras estão no repositório {ph(URL_GITHUB)}. A ordem de execução é: <font face='Courier'>01_importacao.py</font>, "
        f"<font face='Courier'>02_qualidade_preparacao.py</font>, <font face='Courier'>03_analises.py</font> e por fim <font face='Courier'>04_relatorio.py</font>. "
        "Ferramentas: Python 3.12, pandas, pyarrow, DuckDB, SciPy, statsmodels e Matplotlib (versões em requirements.txt). "
        "Os arquivos de dados não estão no repositório (1,75 GB); o README traz o link do dataset original e as instruções para obtê-los."),
      tabela([["Etapa", "Script", "Saídas principais"],
              ["Importação e volume", "src/01_importacao.py", "data/parquet/*.parquet; 01_inventario_volume.csv"],
              ["Qualidade e preparação", "src/02_qualidade_preparacao.py", "02_*.csv; fig01; data/processed/*.parquet"],
              ["Análises estatísticas", "src/03_analises.py", "03_*.csv/json; fig02–fig06"],
              ["Relatório", "src/04_relatorio.py", "relatorio_AV3.pdf"]], [4, 5.5, 7])]

doc = BaseDocTemplate(str(RAIZ / "relatorio_AV3.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=2 * cm,
                      title="AV3 – Rede hospitalar do SUS em Salvador (jan–jun/2024)", author="Grupo AV3")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=rodape)])
doc.build(S)
print("PDF gerado")
