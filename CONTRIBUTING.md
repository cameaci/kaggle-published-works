# Publication workflow and standard

This repository holds finished public work. Each publication follows the same sequence. Do not skip a step or reorder them.

1. **Check the source and the rights.** Confirm that the source data can be accessed reliably and that its licence allows redistribution in a derived dataset. Record the licence and the attribution wording before writing any code. Public availability is not permission to redistribute. If the rights are unclear, say so and plan an official-source access route instead.
2. **Build and validate.** Write a script that downloads the sources, reshapes them and runs validation checks. Record the source snapshot dates and hashes. Do not change source values silently, and document every transformation.
3. **Review independently.** Have the dataset, its Data Card and any notebook checked by a reviewer who did not build them. Resolve findings before publication and record the outcome.
4. **Publish.** Put the reviewed work on GitHub as described below. Publishing on Kaggle is optional and uses the same reviewed files.
5. **Verify the published result.** Download the published files and compare their SHA-256 hashes with the reviewed originals. Check the title, description, licence, source credits and file list on each live page. Check that notebooks run on the published data.
6. **Update the catalogue.** Add the publication to the root `README.md` and its licence terms to `LICENSING.md`.

## Independent access through GitHub

Every publication must be usable from GitHub alone, without a Kaggle account, unless licensing prevents it.

- **Project page.** Each project folder has a `README.md` that works as a self-contained page: overview and motivation, coverage and dimensions, the questions asked, selected findings, charts, method, data and notebook access, reproduction steps, limitations, licence and attribution. Kaggle links are optional references, never the only way in.
- **Notebooks.** Commit notebooks with their executed outputs so they can be read on GitHub. A notebook must find its data outside Kaggle, through a relative path or a documented environment variable. If a copy has to change for portability, change only paths, keep the approved original, and say which lines were adapted.
- **Charts.** Use figures extracted unchanged from the notebooks' saved outputs, and show them through relative image paths. Do not add new results or redraw charts.
- **Data.** Small files go in the repository. Files too large to commit are attached to a versioned GitHub Release, not Git LFS or an oversized commit. Verify every released file against its approved SHA-256 hash after upload and record the hash on the project page.
- **Data without redistribution rights.** If redistribution rights are not established, do not host the data. Provide the build code or the official source route, document the limitation plainly and explain how to obtain the data.
- **Dependencies.** Give a short `requirements.txt` and the versions the notebooks were checked with.
- **Local check.** Run each notebook from a clean copy outside the Kaggle environment and compare its printed outputs and tables with the saved ones. Report what matched and what differed. A run does not change analytical logic.

## Review status

State review status on each project page and use only what the evidence supports.

- **Independent review passed.** Name the scope the reviewer covered and the version reviewed.
- **Pending approval.** Work that has been revised since its last review, or whose recheck is not on file, is described as such. Do not describe it as reviewed.
- Do not make blanket claims that all publications were audited or approved. Do not claim a licence that the source or the owner has not stated.

## Usability and metadata changes

Improving a Kaggle usability score or descriptive metadata must not trigger a rebuild, a repeat of the review or a change to reviewed data files.

## Setting Kaggle column descriptions and the cover image

Verified on 4 December 2026 for the baby names dataset. Do not rely on the Kaggle API for column descriptions. With Kaggle CLI 2.2.5, `kaggle datasets create` and `kaggle datasets metadata --update` accepted the update frequency, sources, tags and file descriptions, but ignored the `schema` block in `resources`. The live metadata came back with no column descriptions or types. Do not retry the API route. Use the web editor instead, once, after the dataset has been created.

**Authentication.** Sign in to Kaggle in a browser as the dataset owner. The web editor uses that browser session. Credentials, API tokens and cookies are never written to files, scripts or this repository. If a browser-automation tool drives the owner's own signed-in Chrome, the owner approves Chrome's remote-debugging prompt first.

**Steps.**

1. Open the dataset's Data tab and select the CSV in the Data Explorer.
2. In the Detail view, click the pencil beside "About this file". Not the filter control above the table, which only selects columns.
3. The editor shows only the columns currently selected, and the default selection is 10. Before editing, use "Change displayed columns", choose Select all and click Apply, so that every column has an input box. Type a description in each "Please enter a description" box, in column order, using the wording in `dataset-metadata.json`. Click Save.
4. For provenance, scroll to the Metadata section and click Edit beside Provenance. Fill in Collection Methodology and click Save.
5. For the cover image, open the Settings tab and click Edit Image. Upload a PNG, JPG or WebP (the header is 564 by 284 pixels). Check the header and thumbnail crops, click Save in the dialog, then click Save Changes on the Settings page.

These edits do not create a new dataset version, change the data files or change the Kaggle file hashes.

**Check.** Re-read the Data tab for the usability score and the list of pending actions. `kaggle datasets list --mine -s <slug>` shows the score as a fraction. Confirm that the dataset and notebook pages open without signing in. Then record in the project README that the column descriptions were entered in the web editor.

## Rules for the repository

- Frozen files are not edited after approval. A change to approved data means a new build, a new review and a new version.
- Never commit credentials, API tokens, `.env` files or personal information.
- Do not import development history, raw caches, internal review reports, private prompts or unpublished work.
- Write in plain British English, without exaggerated claims.
