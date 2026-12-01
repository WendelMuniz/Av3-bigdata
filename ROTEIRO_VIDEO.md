# Roteiro do vídeo (10–15 min; mínimo 3 de 5 integrantes com câmera ligada)

| Tempo | Quem | Conteúdo |
|---|---|---|
| 0:00–1:30 | Integrante 1 | Apresentação do grupo, pergunta de negócio e os 3 eixos (E1, E2, E3). Por que Salvador. |
| 1:30–3:30 | Integrante 1 | A base: SIH/SUS 2024, 12 CSVs, 5,56 mi de registros, 1,75 GB. Recorte (51.775 linhas). Mostrar `01_importacao.py` e Parquet (113 MB). |
| 3:30–6:30 | Integrante 2 | Qualidade: tabela de problemas (acento corrompido em 81%, CNPJ ausente 23%, valores zero, outliers, classificação duvidosa). Decisões de limpeza. Normalização: log (assimetria 6,72 para 0,32) e por que não z-score/min-max. Mostrar `02_...py`. |
| 6:30–9:30 | Integrante 3 | E1 e E2: público 67,5% do valor; 5 hospitais = 53,7%; alta complexidade = 14,7% dos procedimentos e 46,1% do valor. Testes (qui-quadrado, Kruskal-Wallis) e tamanho de efeito. |
| 9:30–12:30 | Integrante 4 (ou 3) | E3: 50,4% do valor é de não residentes; decomposição (47% mix); regressão M1/M2/M3. **Contar a história da robustez:** o +32% da alta complexidade some sem os procedimentos genéricos (+3,6%, n.s.). |
| 12:30–14:30 | Integrante 5 (ou 1) | Conclusões para gestão, recomendações e limitações (base agregada, valor aprovado, 6 meses, associação não é causa). |
| 14:30–15:00 | Todos | Reprodutibilidade: GitHub, README, ordem de execução. |

Dicas: mostrar o código rodando (ou o terminal com a saída), mostrar a tabela de qualidade e as figuras 2, 3 e 4; evitar ler o relatório.
