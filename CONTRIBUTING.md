# Publication workflow

This repository holds finished public work only. Each publication follows the same sequence. Do not skip a step or reorder them.

1. **Check the source and the rights.** Confirm that the source data can be accessed reliably and that its licence allows redistribution in a derived dataset. Record the licence and the attribution wording before writing any code.
2. **Build and validate.** Write a script that downloads the sources, reshapes them and runs validation checks. Record the source snapshot dates. Do not change source values silently, and document every transformation.
3. **Review independently.** Have the dataset, its Data Card and any notebook checked by a reviewer who did not build them. Resolve findings before publication and record the outcome in the Data Card.
4. **Publish on Kaggle.** Upload the reviewed files with the title, description, licence, attribution and tags agreed at review.
5. **Verify the published result.** Download the files from Kaggle and compare their SHA-256 hashes with the reviewed originals. Check the title, description, licence, source credits and file list on the live page. Check that any public notebook runs on the published dataset.
6. **Sync the approved publication here.** Copy only the final approved public files into a new folder under `datasets/`, `notebooks/` or `research/`. Keep the file hashes and the licence files unchanged. Do not import development history, private material, raw caches or internal review reports.
7. **Update the catalogue.** Add the publication to the root `README.md` and its licence terms to `LICENSING.md`, with links to the Kaggle pages.

## Usability and metadata changes

Improving a Kaggle usability score or its descriptive metadata must not trigger a rebuild, a repeat of the review or a change to reviewed data files. Metadata changes are made on Kaggle and, where they affect the public record, copied into the publication's documentation without touching the data.

## Rules for the repository

- Frozen files are not edited after approval. A change to approved data means a new build, a new review and a new version.
- Never commit credentials, API tokens, `.env` files or personal information.
- Write in plain British English, without exaggerated claims.
