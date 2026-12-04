# 30 Years of Baby Names: England & Wales

First names given to live births in England and Wales, 1996–2025, from the Office for National Statistics (ONS). The data are reshaped into one tidy table with one row per name, sex and year.

| | |
|---|---|
| File | `baby_names_1996_2025.csv` (UTF-8, comma-separated) |
| Dimensions | 363,706 rows × 7 columns (girls 200,931; boys 162,775) |
| Key | `name` + `sex` + `year` (unique; validated) |
| Coverage | England and Wales only (Scotland and Northern Ireland publish separately), 1996–2025, 39,478 distinct spellings |
| Source | ONS, *Baby names in England and Wales: 1996 to 2025*, workbook `babynames1996to2025.xlsx`, released 9 July 2026 |

## Source, licence and attribution

- **Dataset page:** <https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/babynamesinenglandandwalesfrom1996>
- **Copyright:** © Crown copyright 2026. The workbook's cover sheet says it may be re-used free of charge under the Open Government Licence, and it contains no conflicting licence notice.
- **Licence:** Open Government Licence v3.0, <https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/>.
- **Kaggle licence field:** `other`, with the OGL v3.0 terms stated in the description.
- **Required attribution:** *Source: Office for National Statistics licensed under the Open Government Licence v3.0.*

This is a reshaped version of the ONS data and is not endorsed by ONS.

**A note on the release date.** The workbook's cover sheet says "Released: 09 July 2025". The ONS page gives 9 July 2026, which matches the 1996–2025 coverage and the 2026 copyright year. The cover-sheet date appears to be a typo.

## Columns

| Column | Type | Description |
|---|---|---|
| `name` | string | First name exactly as spelled at birth registration. Different spellings are counted separately. |
| `sex` | string | `girl` (ONS Table 1) or `boy` (ONS Table 2) |
| `year` | numeric (whole number) | Year of birth, 1996–2025 |
| `count` | numeric (whole number) | Live births given the name that year, as published (always 3 or more) |
| `rank` | numeric (whole number) | Rank published by ONS for that sex and year. Tied counts share a rank. |
| `name_length` | numeric (whole number) | Characters in the name, including any hyphens, apostrophes or spaces (derived) |
| `decade` | string | e.g. `1990s` (derived). The 1990s cover 1996–1999 only, and the 2020s cover 2020–2025. |

## Method

1. Read Tables 1 (girls) and 2 (boys) from the workbook. Title rows, notes and empty trailing rows and columns are dropped.
2. Turn each name's "YYYY Rank" and "YYYY Count" columns into one row per year. Only published cells are kept.
   - Pairs marked `[x]` produce no row. The workbook defines `[x]` only as "not available" and states that counts of 2 or fewer are redacted. An absent name–sex–year therefore has no published count: the name may have had no recorded births or fewer than 3, and the workbook does not distinguish the two. Absence is not treated as zero and nothing is estimated.
   - Names, counts and ranks are kept exactly as published.
3. Handle the one duplicate in the source. Girls' Table 1 lists "True" on two worksheet rows. Both give the same 2025 figures (rank 4,867, count 4), which is kept once. The first row also carries eight earlier numeric pairs (1996, 2005 and 2019–2024), which are retained, because the second row shows `[x]` for those years. A numeric pair on either row is kept.
4. Add `name_length` and `decade`.

## Validation (all 14 checks passed)

- **Source structure:** both tables have the expected header, "Name" followed by a rank and a count column for each year from 2025 back to 1996. All data cells are whole numbers or `[x]`.
- **Ranks and counts:** each rank and count pair holds either two published numbers or two `[x]` markers. There are no partial pairs.
- **Duplicates:** the only duplicate source record is an exact copy.
- **Keys:** name–sex–year keys are unique.
- **Source counts:** rows per sex and year equal the published cells in the workbook for all 60 sex–year groups, less the one exact duplicate. The smallest count is 3, so the redaction threshold is respected.
- **Ranks preserved:** in every sex and year, a higher count never has a worse rank, tied counts share a rank, and rank 1 is the highest count.
- **Source integrity:** `build_dataset.py` checks the workbook's SHA-256 (`bf7b10486ab20d0b32e4bc87385112f4555210f61e34eaac3574a0d8a658c0d4`, retrieved 4 December 2026) before parsing and stops without writing anything if it differs. Every output row is matched against a published rank and count cell in the workbook.
- **File round trip:** the CSV reads back identically, including names that some software reads as missing (such as "Nan", which appears 7 times). Read with `keep_default_na=False` in pandas.

## Limitations

- **Small numbers are hidden.** Counts of 2 or fewer are redacted, and a missing name–sex–year is not necessarily zero. Counts therefore do not add up to total births, and rare names have gaps.
- **Spelling is literal.** Variants (Mohammed, Muhammad, Mohammad) are separate names. Group them yourself if needed, and note that grouping changes the rankings.
- **Uneven decades.** The 1990s and 2020s are incomplete decades.
- **Registration data.** The figures are first names recorded at birth registration for births occurring in each calendar year. Births to mothers living outside England and Wales are included in the England and Wales totals.

## Independent review

An independent audit on 4 December 2026 compared every CSV row with the ONS workbook using a separate parser, reran the build and the notebook cells, and checked the licence, attribution and numerical claims. The data matched in full. It raised two material findings about public wording (the meaning of `[x]` and a notebook claim of annual growth in distinct names) and several minor ones. These were corrected and the corrected package was then audited again.

## Update frequency

This is a fixed historical release for 1996–2025. No updates are scheduled. Kaggle's expected update frequency is set to Never.
