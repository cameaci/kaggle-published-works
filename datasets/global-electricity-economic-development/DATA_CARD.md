# Global Electricity and Economic Development Dataset

Annual country-level panel combining Ember's yearly electricity statistics with six World Bank World Development Indicators (WDI), one row per country or economy and year, 2000 onwards.

| | |
|---|---|
| File | `global_electricity_economics.csv` (UTF-8, comma-separated, header row) |
| Dimensions | 5,287 rows × 27 columns |
| Unit of observation | Country or economy (ISO 3166-1 alpha-3 code) × calendar year |
| Primary key | `iso3`, `year` (unique; validated) |
| Geographies | 209 countries and economies; no regional or income-group aggregates |
| Years | 2000–2025 (2024 and 2025 are partial; see Coverage) |
| Build script | `build_dataset.py` |
| Source snapshot | Ember global yearly CSV, last modified 1 December 2026; World Bank WDI, last updated 11 November 2026; built 4 December 2026 |

## Sources and attribution

**Ember — Yearly Electricity Data (global).** Downloaded from the "Yearly electricity data – Global (CSV)" link on <https://ember-energy.org/data/yearly-electricity-data/>, which points to `https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv`. Ember's data page names multi-country datasets (EIA, Eurostat, BP, UN) and national statistical sources; its methodology also lists the Energy Institute, ENTSO-E, IRENA and Global Energy Monitor, among others. Licence: Creative Commons Attribution 4.0 International (CC BY 4.0). Attribution: *Ember (2026), Yearly Electricity Data, ember-energy.org, licensed under CC BY 4.0.* Ember's methodology document is linked from the same page (<https://files.ember-energy.org/public-downloads/ember_electricity_data_methodology.pdf>); the limitations below cite it.

**World Bank — World Development Indicators**, retrieved through the World Bank API v2 (<https://api.worldbank.org/v2/>, source 2). The API's series metadata gives each indicator used here the licence type "CC BY-4.0" (<https://datacatalog.worldbank.org/public-licenses#cc-by>). Attribution: *The World Bank, World Development Indicators (indicators NY.GDP.MKTP.CD, NY.GDP.PCAP.KD, NY.GDP.MKTP.KD.ZG, SP.POP.TOTL, EG.ELC.ACCS.ZS, NV.IND.TOTL.ZS), licensed under CC BY 4.0.* The World Bank's metadata credits underlying data to national statistical offices, central banks, the OECD and World Bank staff estimates. Licence terms are set per indicator and can change, so check the metadata again before you redistribute an updated build.

The dataset is a derived work of both sources. If you redistribute it, credit both as above and say that the data were reshaped and merged. Neither Ember nor the World Bank endorses this dataset.

## Columns

| Column | Type | Unit | Source and definition |
|---|---|---|---|
| `country` | string | – | Ember area name (a label only; it is never used for joining) |
| `iso3` | string | – | ISO 3166-1 alpha-3 code from Ember's `ISO 3 code` column |
| `year` | integer | – | Calendar year |
| `continent` | string | – | Ember `Continent` |
| `ember_region` | string | – | Ember `Ember region` |
| `total_generation_twh` | float | TWh | Ember source "Total generation", `Generation (TWh)` |
| `demand_twh` | float | TWh | Ember source "Demand", `Generation (TWh)`. Demand equals generation plus net imports |
| `coal_generation_twh` | float | TWh | Ember source "Coal", `Generation (TWh)` |
| `gas_generation_twh` | float | TWh | Ember source "Gas", `Generation (TWh)` |
| `nuclear_generation_twh` | float | TWh | Ember source "Nuclear", `Generation (TWh)` |
| `hydro_generation_twh` | float | TWh | Ember source "Hydro", `Generation (TWh)` |
| `wind_generation_twh` | float | TWh | Ember source "Wind", `Generation (TWh)` |
| `solar_generation_twh` | float | TWh | Ember source "Solar", `Generation (TWh)` |
| `total_capacity_gw` | float | GW | Ember "Total generation" row, `Capacity (GW)` (Ember's reported total installed capacity) |
| `wind_capacity_gw` | float | GW | Ember source "Wind", `Capacity (GW)` |
| `solar_capacity_gw` | float | GW | Ember source "Solar", `Capacity (GW)` |
| `renewables_share_pct` | float | % of total generation | Ember aggregate "Renewables", `Share of generation (%)` |
| `fossil_share_pct` | float | % of total generation | Ember aggregate "Fossil", `Share of generation (%)` |
| `power_sector_emissions_mtco2e` | float | MtCO2e | Ember "Total generation" row, `Emissions (MtCO2e)` |
| `carbon_intensity_gco2e_per_kwh` | float | gCO2e/kWh | Ember "Total generation" row, `Emissions intensity (gCO2e/kWh)` |
| `gdp_current_usd` | float | current US$ | WDI `NY.GDP.MKTP.CD`, GDP |
| `gdp_per_capita_constant_usd` | float | constant 2015 US$ | WDI `NY.GDP.PCAP.KD`, GDP per capita |
| `gdp_growth_pct` | float | annual % | WDI `NY.GDP.MKTP.KD.ZG`, GDP growth (constant prices) |
| `population` | integer | people | WDI `SP.POP.TOTL`, total population |
| `electricity_access_pct` | float | % of population | WDI `EG.ELC.ACCS.ZS`, access to electricity |
| `industry_value_added_pct_gdp` | float | % of GDP | WDI `NV.IND.TOTL.ZS`, industry (including construction) value added |
| `wb_match` | boolean | – | `True` when the country-year key exists among World Bank economies; `False` means no World Bank match, so all six economic columns are empty |

Values are copied from the sources exactly as published, with no rounding, rescaling or unit conversion. A `0.0` is a reported zero. For example, `coal_generation_twh` has 3,052 zeros and 111 empty cells.

**What an empty cell means depends on the column:**

- **Fuel generation columns** (coal, gas, nuclear, hydro, wind, solar): every empty cell occurs because Ember has *no row* for that fuel, country and year, not because a row has a blank value. These are mostly countries without that technology, such as nuclear in Indonesia, Saudi Arabia and Australia, or hydro in Saudi Arabia and Singapore. Summing the country rows with empty cells skipped reproduces Ember's own World totals for each fuel to at least 99.9% for 2000–2022, so for aggregation they behave like zero. They are left empty here because the source does not state a zero; treat them as zero only if that suits your analysis.
- **Capacity columns:** some empty cells are absent rows (as above), but others are blank values in rows that exist: 74 for wind, 86 for solar and all 19 for total capacity. Those are genuinely unknown.
- **Zero capacity is not always a real zero.** Capacity is published to 0.01 GW, so fleets under 5 MW appear as `0.0`. In most rows where generation is positive but capacity is zero, that rounding explains it. But in 100 rows (48 solar, 11 wind, 41 total capacity), the reported generation could not come from under 5 MW even at a 60% capacity factor. Treat zero capacity in those rows as missing. The build script prints this diagnostic.
- **World Bank columns:** empty means no value was published.

## Methodology

1. **Ember input.** The script reads the global yearly CSV in Ember's July 2026 download format: one row per area, year and electricity source, with metrics held in columns. It checks the file against the expected 24-column schema and stops if the schema differs. Only empty cells are read as missing, so codes such as Namibia's are never turned into missing values.
2. **Aggregates excluded.** Only rows with `Area type` = "Country or economy" are kept. The 15 "Region" areas (World, EU, OECD, G7, G20, ASEAN, the continents and others) are dropped. The script checks that every country row has a valid ISO3 code and that no region row has one.
3. **Reshape.** The script filters to 2000 onwards and takes each measure from exactly one source row and one metric column (see the Columns table). Fuel generation and wind and solar capacity come from the individual fuel rows, marked as non-aggregated. Shares come from Ember's own "Renewables" and "Fossil" aggregate rows. Emissions, intensity and total capacity come from the "Total generation" row, which is where Ember's July 2026 format puts total emissions and overall intensity. Nothing is summed or derived, so overlapping aggregates (such as "Wind and solar", "Clean" or "Renewables") are never added together. The script also checks that Ember's aggregate flag matches the expected value for each source used.
4. **World Bank input.** The six indicators are retrieved for every economy for 2000–2025 (all pages). Aggregates are identified from the API's country list (region = "Aggregates"; 79 codes) and removed, which leaves 217 economies. Each indicator table is checked to have no duplicate (ISO3, year) keys.
5. **Merge.** A left join from the Ember panel to the World Bank table runs on `iso3` and `year` only, never on country names. Pandas enforces `validate="one_to_one"`. Ember country-years without a World Bank match are kept, with empty economic columns and `wb_match = False`. World Bank economies with no Ember data are not added.
6. **Output.** Floats are written in their shortest exact round-trip form, and the file is read back to confirm that every value is unchanged.

## Validation results (latest run)

All 58 automated checks passed. They are **structural and provenance checks**: schema, keys, aggregate exclusion, merge cardinality and cell-by-cell identity with the sources. They do not test whether values are physically plausible; the diagnostics and limitations below cover that. They covered the following:

- **Schema.** The Ember columns match the July 2026 format, and the aggregate flags are as expected for all 15 measures.
- **Keys.** There are no duplicate keys in the Ember (ISO3, year, source) rows, in any World Bank indicator, or in the output (`iso3`, `year`). Ember area names and ISO3 codes correspond one-to-one.
- **Aggregates.** No Ember region rows and no World Bank aggregate codes appear in the output.
- **Merge.** Pandas checks that the merge is one-to-one and the build stops if it is not. The left join keeps the Ember row count (5,287).
- **Source to output.** The output keys equal the set of Ember country-years from 2000 onwards. All 15 Ember columns and all 6 World Bank columns are identical to the source values, cell by cell, including where values are missing.
- **Round trip.** Re-reading the written CSV gives back identical values.

Informational diagnostics, which do not change the data:

- Power-sector emissions divided by total generation reproduces Ember's reported intensity exactly (maximum difference 0.000 g/kWh). Intensity is therefore per unit of *generation*, not demand, and excludes imported electricity.
- Summing `total_generation_twh` over countries gives 99.99% of Ember's World total for 2000–2022. The figure falls to 99.65% in 2023 (Ukraine has no data after 2022) and 96.3% in 2025.
- Demand equals total generation plus Ember's net imports to within 0.001 TWh in every row where net imports are reported.
- `renewables_share_pct + fossil_share_pct` exceeds 100.5% in 10 rows (maximum 104.29%). All of them are very small systems (≤ 0.084 TWh: Comoros, Guinea-Bissau, Kiribati, Montserrat, Nauru, Tonga), where Ember's own generation and share figures do not reconcile (for example, fossil generation is given to only two decimal places). These values are left as published.

## Coverage

**Rows per year.** There are 207–209 rows for each year from 2000 to 2023, 194 for 2024 and 95 for 2025.

**2024–2025 are estimates from a skewed sample.** Ember's methodology says the latest annual figures are projected by applying changes from annualised monthly data to historical annual values, with incomplete months modelled. The 2025 rows are also not a random sample of countries:

| Continent | 2023 rows | 2025 rows |
|---|---|---|
| Africa | 55 | 7 |
| Asia | 49 | 30 |
| Europe | 41 | 40 |
| North America | 33 | 7 |
| South America | 15 | 9 |
| Oceania | 15 | 2 |

Cross-year totals, means or counts are therefore not comparable after 2022: 2023 lacks Ukraine, and 2024–2025 lack many countries. Country sums cover 99.65% of Ember's World generation total in 2023 and 96.3% in 2025.

**Partial series.** Montenegro starts in 2005 and South Sudan in 2012. Ukraine has no Ember data after 2022.

**Missing values (Ember).** Total generation, demand, fossil share, emissions and intensity are complete. The remaining columns have these gaps:

| Column | Missing values |
|---|---|
| Nuclear | 429 (8.1%) |
| Wind | 218 (4.1%) |
| Gas | 183 (3.5%) |
| Coal | 111 (2.1%) |
| Hydro | 96 (1.8%) |
| Solar | 18 (0.3%) |
| Wind capacity | 292 (5.5%) |
| Solar capacity | 104 (2.0%) |
| Total capacity | 19 (0.4%) |
| Renewables share | 2 (Martinique 2000–2001) |

**Missing values (World Bank).** All six economic columns are empty in the 220 rows with no World Bank match. Further gaps are World Bank missing values in matched rows:

| Column | Missing values |
|---|---|
| GDP (current US$) | 331 (6.3%) |
| GDP per capita (constant 2015 US$) | 378 (7.1%) |
| GDP growth | 380 (7.2%) |
| Population | 220 (4.2%) |
| Electricity access | 382 (7.2%) |
| Industry value added | 581 (11.0%) |

Every matched row has at least one World Bank value.

**Ember observations without a World Bank match (220 rows, 9 codes).** The World Bank does not publish these territories as separate economies:

| ISO3 | Area | Rows | Years |
|---|---|---|---|
| COK | Cook Islands | 25 | 2000–2024 |
| FLK | Falkland Islands (Malvinas) | 24 | 2000–2023 |
| GLP | Guadeloupe | 24 | 2000–2023 |
| GUF | French Guiana | 24 | 2000–2023 |
| MSR | Montserrat | 25 | 2000–2024 |
| MTQ | Martinique | 24 | 2000–2023 |
| REU | Reunion | 24 | 2000–2023 |
| SPM | Saint Pierre and Miquelon | 24 | 2000–2023 |
| TWN | Taiwan (China) | 26 | 2000–2025 |

**World Bank economies with data but absent from Ember (not added):** AND, BMU, CHI, CUW, FSM, GIB, IMN, LIE, MAF, MCO, MHL, MNP, PLW, SMR, SXM, TLS, TUV.

## Limitations

- **Moving snapshot.** Both sources revise past values. Ember updates its data twice a month, and the World Bank revises the WDI periodically. Re-running the script with `--refresh` can therefore change past values, not only add new years. Cite the snapshot dates above.
- **Emissions basis.** Ember's methodology states that its emissions aim to cover full lifecycle emissions, including upstream methane, supply chain and manufacturing, for all greenhouse gases as CO2-equivalent over 100 years. They are calculated as generation × emission factors, not measured. They are therefore not comparable with national inventories or combustion-only CO2 statistics. Ember notes that its wind and solar factors may be higher than reality and its bioenergy factor is very likely an underestimate.
- **Shares and generation.** Shares are relative to total *generation*, not demand. "Renewables" includes bioenergy and other renewables, so it is more than hydro, wind and solar combined. Coal, gas, nuclear, hydro, wind and solar do not add up to total generation, because bioenergy, other renewables and other fossil sources are not included as separate columns.
- **Capacity caveats.** Capacity is maximum nameplate capacity, drawn mainly from IRENA and Global Energy Monitor. According to Ember's methodology:
  - Solar PV is reported as AC by some countries and DC by others, so solar capacity is not consistent across countries.
  - GEM coal and gas figures are gross capacity while other sources are net.
  - For some countries no acceptable "other fossil" capacity data exist, so `total_capacity_gw` is understated there.

  The data contain physically impossible combinations as well as zeros:
  - **Total capacity:** in 92 rows (18 countries) with non-zero capacity, generation exceeds capacity × 8,760 hours, which is impossible. In 33 of these, capacity is at least 0.3 GW, so rounding cannot explain them. Examples are Jordan 2000–2009 (0.4 GW against 7.4–9.0 TWh in 2000–2004) and Bangladesh 2006–2010.
  - **Solar:** this happens in 16 rows. For example, Pakistan's 2025 solar capacity is unchanged from 2024 (3.72 GW), while generation rose from 20.2 to 36.2 TWh.
  - **Wind:** this happens in 4 rows.

  Filter such rows before computing capacity factors or capacity-based ratios. The build script prints these counts.

  Ember's methodology does not state whether capacity is measured at year end or as an annual average. Generation divided by capacity is therefore only a rough capacity factor, and implausible values (for example, solar above 30%) may reflect these reporting issues.
- **Recent years are partly modelled by Ember.** Ember's methodology says that where monthly data are lagged or missing, incomplete months are projected with ARIMA models. The demand projection uses World Bank *projected GDP* as an input, and Ember says projected data can play a small role in some country-level annual figures. Missing 2025 net imports are carried forward, and some countries' net imports are assumed to be zero. In 61 rows Ember has no net-imports row at all, so demand equals generation there by construction; this matters for any importer/exporter comparison. For the latest years (especially 2025), electricity demand can therefore partly reflect GDP assumptions. Analyses that relate demand to GDP should test whether results hold without those years, to avoid circular findings.
- **Electricity access years.** `electricity_access_pct` has no values for 2025, and the most recent years (2023–2024) are more likely to be revised.
- **Mixed price bases.** GDP is in current US$ (market exchange rates), while GDP per capita is in constant 2015 US$. The two are not directly comparable, and current-US$ GDP is affected by exchange-rate movements.
- **Territory definitions.** Territory definitions can differ between sources even where ISO3 codes match. Ember's `continent` labels are kept as published; for example, Aruba is classed as South America. Specific cases:
  - **Sudan:** World Bank GDP for Sudan falls sharply in 2012 (current US$ from 55.0 to 37.6 billion; growth −17.0%) after South Sudan's secession, while Ember's Sudan generation rises smoothly. South Sudan starts in 2012 in Ember.
  - **Kosovo:** Kosovo's World Bank GDP starts in 2008.
  - **France:** not checked — Ember lists Guadeloupe, French Guiana, Martinique and Réunion separately, but it was not verified whether each source's France includes them.

  Treat per-capita and per-GDP ratios across these boundaries with care.
- **Codes versus recognition.** ISO3 codes such as XKX (Kosovo, a World Bank code) and PSE are used as the sources supply them. Their inclusion implies no position on political status.
- **No added estimates.** This build applies no imputation, interpolation, forecasting or modelling of its own. Ember's own estimates and projections are passed through as published (see above).

## Reproducing

```
pip install pandas requests
python build_dataset.py --out-dir . --cache-dir raw            # uses cached raw files when present
python build_dataset.py --out-dir . --cache-dir raw --refresh  # downloads current source data
```

The script prints every validation result and coverage statistic, and exits with status 1 if any check fails.
