"""
01_importacao.py
Importa os 12 CSVs mensais do SIH/SUS 2024 (todo o Brasil), converte para
Parquet (leitura em streaming, tudo como texto para não perder informação)
e gera o inventário de volume exigido pelo enunciado.

Entrada : data/raw/sih_procedimentos_hospitalares_sus_<mes>_2024.csv
Saída   : data/parquet/sih_<mes>_2024.parquet
          results/tables/01_inventario_volume.csv
"""
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pc
import pyarrow.parquet as pq

RAIZ = Path(__file__).resolve().parents[1]
RAW, PQ, TAB = RAIZ / "data/raw", RAIZ / "data/parquet", RAIZ / "results/tables"
PQ.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
linhas = []

for m in MESES:
    csv = RAW / f"sih_procedimentos_hospitalares_sus_{m}_2024.csv"
    destino = PQ / f"sih_{m}_2024.parquet"
    ro = pc.ReadOptions(block_size=64 << 20)
    po = pc.ParseOptions(delimiter=";")
    # 1ª passada só para descobrir os nomes das colunas
    nomes = pc.open_csv(csv, read_options=ro, parse_options=po).schema.names
    co = pc.ConvertOptions(strings_can_be_null=True,
                           column_types={n: pa.string() for n in nomes})
    leitor = pc.open_csv(csv, read_options=ro, parse_options=po, convert_options=co)
    w, n = None, 0
    for lote in leitor:
        tb = pa.Table.from_batches([lote])
        if w is None:
            w = pq.ParquetWriter(destino, tb.schema, compression="snappy")
        w.write_table(tb)
        n += tb.num_rows
    w.close()
    linhas.append({"mes": m, "registros": n, "variaveis": len(nomes),
                   "csv_MB": round(csv.stat().st_size / 1e6, 1),
                   "parquet_MB": round(destino.stat().st_size / 1e6, 1)})
    print(m, n)

inv = pd.DataFrame(linhas)
total = {"mes": "TOTAL", "registros": inv.registros.sum(), "variaveis": inv.variaveis.iloc[0],
         "csv_MB": inv.csv_MB.sum().round(1), "parquet_MB": inv.parquet_MB.sum().round(1)}
inv = pd.concat([inv, pd.DataFrame([total])], ignore_index=True)
inv.to_csv(TAB / "01_inventario_volume.csv", index=False)
print(inv.to_string(index=False))
