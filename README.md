# Rede hospitalar do SUS em Salvador (jan–jun/2024): recursos, alta complexidade e pacientes de outros municípios

Trabalho avaliativo **AV3** – disciplina *Análises de Negócios com Uso de Big Data*.

## Notebook no Google Colab

Abra `AV3_analise_SIH_Salvador.ipynb` no Colab (badge no topo do notebook) e clique em **Executar tudo**.
O notebook baixa sozinho a base limpa de `data/processed/salvador_jan_jun_2024_limpo.parquet` deste repositório,
então não é preciso enviar nenhum arquivo. Para o modo completo (5,56 milhões de registros), envie os 12 CSVs
do SIH/SUS para `/content` antes de executar.

Antes de usar, na célula da seção 1 do notebook, troque `GITHUB_USUARIO` e `GITHUB_REPO` pelos valores deste repositório.

## Objetivo

Responder, com dados reais do SIH/SUS, à pergunta de negócio:

> Como o volume de internações e os recursos financeiros aprovados pelo SUS em Salvador (jan–jun/2024) se distribuem entre hospitais públicos e conveniados, e qual o impacto da alta complexidade e dos pacientes vindos de outros municípios nos custos da rede?

Eixos: **E1** distribuição entre públicos e conveniados · **E2** alta complexidade · **E3** pacientes de outros municípios e custo.

## Integrantes

- [Nome completo do integrante 1]
- [Nome completo do integrante 2]
- [Nome completo do integrante 3]
- [Nome completo do integrante 4]
- [Nome completo do integrante 5]

## Links

- Relatório (PDF): enviado pelo Canvas (`relatorio_AV3.pdf` neste repositório)
- Vídeo de apresentação: [COLAR LINK DO VÍDEO]

## Fonte dos dados

| Item | Informação |
|---|---|
| Base | SIH/SUS – Procedimentos hospitalares do SUS, 2024 (Ministério da Saúde / DATASUS) |
| **Link específico do dataset** | **[COLAR AQUI O LINK ESPECÍFICO DO DATASET ORIGINAL]** |
| Identificação | `sih_procedimentos_hospitalares_sus_2024_csv.zip` |
| Data de acesso | 03/11/2026 |
| Arquivos utilizados | 12 CSVs: `sih_procedimentos_hospitalares_sus_<mês>_2024.csv` (jan a dez) |
| Registros / variáveis | 5.557.555 registros × 16 variáveis (Brasil, 2024) |
| Tamanho | 1.752 MB em CSV (ZIP de 254 MB); 113 MB em Parquet |
| Volume processado | 100% da base no perfil de qualidade; recorte analítico de Salvador, jan–jun/2024: 51.775 registros brutos, 51.772 após limpeza |

Os dados **não estão** no repositório (1,75 GB). Para reproduzir, baixe o ZIP no link acima e extraia os 12 CSVs em `data/raw/`.

## Organização dos arquivos

```
.
├── README.md
├── requirements.txt
├── relatorio_AV3.pdf
├── ROTEIRO_VIDEO.md
├── src/
│   ├── 01_importacao.py             # CSV -> Parquet (streaming) + inventário de volume
│   ├── 02_qualidade_preparacao.py   # perfil de qualidade (Brasil), recorte, limpeza, normalização
│   ├── 03_analises.py               # estatísticas, modelos, tabelas e figuras
│   └── 04_relatorio.py              # gera o PDF a partir dos resultados
├── data/
│   ├── raw/                         # CSVs originais (não versionados)
│   ├── parquet/                     # Parquet por mês (gerado pelo script 01; não versionado)
│   └── processed/salvador_jan_jun_2024_limpo.parquet   # base analítica limpa
└── results/
    ├── tables/                      # CSV/JSON com todos os números do relatório
    └── figures/                     # fig01 a fig06 (PNG)
```

## Ambiente

Python 3.12. Bibliotecas e versões em `requirements.txt` (pandas, numpy, pyarrow, DuckDB, SciPy, statsmodels, Matplotlib, ReportLab). Memória: o script 01 lê os CSVs em blocos de 64 MB; 3 GB de RAM são suficientes.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Como executar (ordem)

```bash
# 0) colocar os 12 CSVs em data/raw/
python src/01_importacao.py          # ~15 s
python src/02_qualidade_preparacao.py
python src/03_analises.py
python src/04_relatorio.py           # edite o bloco CONFIGURAÇÃO (nomes e links) antes
```

## Resultados e relação com o código

| Saída | Gerada por | Relatório |
|---|---|---|
| `01_inventario_volume.csv` | script 01 | Seção 2 |
| `02_qualidade_*.csv`, `02_normalizacao_assimetria.csv`, `fig01` | script 02 | Seções 3 e 4 |
| `03_E1_*.csv`, `fig02`, `fig05`, `fig06` | script 03 | Seção 5.1 |
| `03_E2_*.csv` | script 03 | Seção 5.2 |
| `03_E3_*.csv`, `fig03`, `fig04` | script 03 | Seção 5.3 |
| `03_regressao.csv`, `03_numeros_chave.json` | script 03 | Seção 6 |

## Principais decisões

- Complexidade padronizada pelo **código** (02/03): 81% dos registros do Brasil trazem “M dia” (acento corrompido).
- “Conveniado/contratado” = sem fins lucrativos + privado (decisão do grupo; não é coluna da base).
- Custo unitário = valor / quantidade; análise inferencial em **ln(custo unitário)** (assimetria 6,72 para 0,32).
- Erros-padrão agrupados por hospital (44 clusters); testes não paramétricos como análise principal.
- Procedimentos genéricos (cirurgias múltiplas e sequenciais em oncologia) são tratados à parte na robustez.
