# Global Electricity and Economic Development

This dataset brings Ember’s annual electricity statistics together with six World Bank development indicators. Each row describes one country or economy in one calendar year. The panel contains 5,287 rows and 27 columns across 209 geographical entities from 2000 to 2025.

The electricity measures cover generation by fuel, demand, installed capacity, the generation mix, power-sector emissions and carbon intensity. The economic measures cover GDP, GDP per capita, GDP growth, population, electricity access and industry’s share of GDP.

## Coverage

The combination of `iso3` and `year` identifies each row. Codes follow the sources, including `XKX` for Kosovo. Regional and income-group aggregates are excluded.

A left join preserves Ember’s coverage. In 220 rows across nine entities, `wb_match` is false and all six World Bank fields are empty. A true flag means the key matched, although individual indicators can still be missing.

## Files

| File | Contents |
|---|---|
| `global_electricity_economics.csv` | The release dataset, ready to use |
| `DATA_CARD.md` | Column definitions, units, coverage, source credits and limitations |
| `build_dataset.py` | Source download, reshape, merge and validation |
| `starter_notebook.ipynb` | Worked examples with saved outputs |
| `LICENSE` | Data and code licences and their scope |
| `.gitignore` | Exclusions for local files and rebuilds |

## Reproduce the dataset

From the repository directory, install the builder’s dependencies and write the result to a separate directory.

```sh
pip install pandas requests
python build_dataset.py --out-dir rebuild --cache-dir raw
```

The builder reuses files in `raw` and downloads any missing inputs. Add `--refresh` to download current versions of all inputs. Reproducing this exact release requires the original source snapshots. The raw cache is excluded from the repository, and both publishers can revise historical values.

## Suggested uses

Compare changes in the generation mix within an economy, examine electricity access alongside demand per person, or explore how the relationship between income and grid carbon intensity varies with system size. For comparisons over time, select a consistent set of entities and check the coverage of each measure.

## Important limitations

- Coverage falls from 208 entities in 2023 to 194 in 2024 and 95 in 2025. Europe and Asia account for 70 of the 95. Ukraine’s series ends in 2022. Changes in unbalanced annual totals or averages can therefore reflect which entities are present.
- Some recent Ember figures are estimated. Its demand projections use World Bank GDP projections, which can introduce circularity into demand–GDP comparisons. Check results without 2024–2025. The CSV does not flag individual projected values.
- In 92 rows, generation exceeds what the recorded positive total capacity would produce in 8,760 hours. A further 100 zero-capacity entries fail the rounding check described in the Data Card. Screen capacity-based ratios and allow for differing AC and DC conventions for solar.
- Emissions are modelled lifecycle greenhouse gas emissions. Carbon intensity is measured per unit of electricity generated. GDP is in current US dollars, while GDP per capita is in constant 2015 US dollars.
- Territorial coverage can differ between sources. For France, check the treatment of overseas territories before combining electricity measures with population or GDP.
- The notebook’s income–intensity result is sensitive to the sample. In 2023 the rank correlation is 0.06 across all 189 observations with income data and −0.40 among the 53 systems generating at least 50 TWh. These are descriptive associations.

## Sources, attribution and licence

**Ember.** *Yearly Electricity Data*, global file, 1 December 2026 release, July 2026 format. [Dataset and methodology](https://ember-energy.org/data/yearly-electricity-data/)

**The World Bank.** *World Development Indicators*, 11 November 2026 update. National accounts draw on national statistical offices, central banks, the OECD and World Bank estimates. Population sources include the UN Population Division, UN Statistics Division, national statistical offices and Eurostat. Electricity access comes from the World Bank’s SDG 7.1.1 Electrification Dataset. The Data Card lists the six indicator codes. [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators)

This dataset selects and reshapes Ember measures, removes aggregate areas and joins the selected World Bank indicators by geographical code and year. The CSV is distributed under CC BY 4.0. When sharing it, credit both sources and their providers, retain the licence link and identify any further changes. Neither publisher endorses this compilation. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [World Bank data terms](https://data.worldbank.org/summary-terms-of-use)

The MIT licence covers the original Python in `build_dataset.py` and the original code in the notebook’s code cells. The owner reserves rights in the original prose and figures. Source data and other third-party material retain their existing licences and attribution requirements wherever they appear. [Licence and scope](LICENSE)

## Kaggle

The dataset and starter notebook are published on Kaggle.

- **Dataset:** [Global Electricity and Economic Development](https://www.kaggle.com/datasets/zehrakamaci/global-electricity-economic-development)
- **Starter notebook:** [Electricity and Economic Development Starter](https://www.kaggle.com/code/zehrakamaci/electricity-and-economic-development-starter)
