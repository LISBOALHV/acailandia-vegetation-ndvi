# Vegetation seasonality, droughts and trends in Açailândia (MA, Brazil), 2001-2024

![Status](https://img.shields.io/badge/article-accepted%2C%20in%20press-orange)
![Google Earth Engine](https://img.shields.io/badge/Google%20Earth%20Engine-JavaScript-green)
![Python](https://img.shields.io/badge/Python-3.10%2B-yellow)

**English** | [Português](#português)

Code for the article on NDVI and EVI time series of forest, pasture and eucalyptus plantations in Açailândia, eastern Brazilian Amazon.

> LISBOA, L. H. V.; LISBOA, E. A.; PEREIRA, K. S. **Revista Tópicos**, accepted (in press).
>
> The full reference, volume and DOI will be added after publication.

## Research question

How do forest, pasture and eucalyptus differ in seasonal cycle, response to rainfall and drought, and long-term trend of vegetation greenness between 2001 and 2024?

## Workflow

```
Google Earth Engine                                Python
-------------------                                ------
MapBiomas  ->  stable land-cover masks             monthly series per cover
MOD13Q1    ->  NDVI/EVI, QA filter, 250 m    ->    seasonal metrics (amplitude, max/min month)
CHIRPS     ->  monthly rainfall                    anomalies + rainfall correlation (lags 0-3 months)
                                                   seasonal Mann-Kendall + Sen's slope
                                                   BEAST breakpoints
```

| Step | Data / method | Details |
|---|---|---|
| Land cover | MapBiomas (30 m) | Pixels that kept the same class every year: forest (3), pasture (15), forest plantation (9) |
| Vegetation index | MODIS MOD13Q1 v6.1 | NDVI and EVI, 16 days, 250 m, SummaryQA ≤ 1, ≥ 75% of the MODIS pixel in one class |
| Rainfall | CHIRPS daily | Monthly totals over the municipality |
| Seasonality | Monthly climatology | Mean, amplitude, month of maximum and minimum |
| Drought response | Standardized anomalies | Spearman correlation with rainfall anomalies, lag 0 to 3 months |
| Trend | Seasonal Mann-Kendall, Sen's slope | Per land cover and index |
| Breakpoints | BEAST (Bayesian) | Trend change points and their probability |

## Repository structure

```
gee/01-modis-ndvi-evi-by-landcover.js   Builds masks and exports the time series (CSV)
python/analysis.py                      Seasonality, rainfall response, trends and BEAST
data/                                   Place the exported CSVs here
```

## How to run

1. Open the [Google Earth Engine Code Editor](https://code.earthengine.google.com/), paste the script from `gee/` and click **Run**.
2. Optional but recommended: upload the IBGE municipal boundary (CD_MUN 2100055) as an asset and set `MUNICIPALITY_ASSET`.
3. Run both exports in the **Tasks** tab and copy the CSVs into `data/`.
4. `pip install -r requirements.txt`
5. `python python/analysis.py`. Tables and figures go to `results/`.

## License

Code: MIT. Data from MapBiomas, NASA (MODIS) and CHC/UCSB (CHIRPS) keep their own licenses.

## Contact

Luiz Henrique Vieira Lisboa, Federal Institute of Maranhão (IFMA), Açailândia Campus
ORCID: [0009-0004-1861-7989](https://orcid.org/0009-0004-1861-7989) · luiz.l@acad.ifma.edu.br

---

## Português

Código do artigo sobre séries temporais de NDVI e EVI em floresta, pastagem e eucalipto em Açailândia, Amazônia oriental.

> LISBOA, L. H. V.; LISBOA, E. A.; PEREIRA, K. S. **Revista Tópicos**, aceito (no prelo). Título final, volume e DOI serão incluídos após a publicação.

### Pergunta de pesquisa

Como floresta, pastagem e eucalipto diferem no ciclo sazonal, na resposta à chuva e às secas e na tendência de longo prazo do verdor da vegetação entre 2001 e 2024?

### Métodos

- **Cobertura da terra:** MapBiomas, só pixels que mantiveram a mesma classe em todos os anos (floresta, pastagem e silvicultura).
- **Índice de vegetação:** MODIS MOD13Q1, NDVI e EVI de 16 dias e 250 m, com filtro de qualidade.
- **Chuva:** CHIRPS, totais mensais no município.
- **Sazonalidade:** média, amplitude e meses de máximo e mínimo.
- **Resposta à seca:** anomalias padronizadas e correlação de Spearman com a chuva, defasagem de 0 a 3 meses.
- **Tendência:** Mann-Kendall sazonal e inclinação de Sen.
- **Rupturas:** BEAST.

### Como usar

1. Abra o [Code Editor do Google Earth Engine](https://code.earthengine.google.com/), cole o script da pasta `gee/` e clique em **Run**.
2. Recomendado: suba o limite municipal do IBGE (CD_MUN 2100055) como asset e preencha `MUNICIPALITY_ASSET`.
3. Rode as duas exportações na aba **Tasks** e copie os CSV para `data/`.
4. `pip install -r requirements.txt`
5. `python python/analysis.py`. Tabelas e figuras saem em `results/`.

### Licença

Código: MIT. Os dados do MapBiomas, MODIS e CHIRPS mantêm suas próprias licenças.
