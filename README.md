# Allwein & Falk Family Tree

A story-driven family chronicle for Luke Anthony Allwein. The Fan Chart remains the default view. Additional dashboard tabs — Tree, Time, Places, Records, Groups, and Search — are derived at runtime from the research record in `public/data`.

Mary E. (Arnold) Allwein is recorded as born on August 17, 1939.

## Run

```bash
npm install
npm run validate
npm run build
npm run dev
```

The development server listens on `http://127.0.0.1:4173`.

## Views

- **Fan** — the original ancestor fan chart, with the four grandparent colors, must-read highlights, confidence badges, shared-ancestor glow, and the person drawer
- **Tree** — radial dendrogram, vertical pedigree, and cascading ancestor web
- **Time** — lifespan bars for every ancestor with a parsed birth year
- **Places** — migration map with year playback
- **Records** — searchable primary-source directory
- **Groups** — cohort filters that keep each matching ancestor’s line connected to Luke
- **Search** — names, maiden names, places, stories, and sources

Geocodes, cohorts, timeline spans, and tree layouts are computed in `src/` from whatever `dataset.json` is loaded. The JSON file itself is not rewritten by the app.

## GitHub Pages

The production build uses relative asset paths, so the same `dist/` works at the site root and under `/allwein-falk-family-tree/`.

A push to `main` builds the app and deploys `dist/` with `.github/workflows/deploy-pages.yml`. In the repository settings, set Pages to deploy from GitHub Actions. The published address is `https://phantomstay.github.io/allwein-falk-family-tree/`.

## Data

- `public/data/dataset.json` — people, sources, artifacts, timeline, places, and open research questions. Shared ancestors keep one ID and list every Ahnentafel number in `ahnenNumbers`. Probable or uncertain links carry `confidenceNote` for the yellow warning labels. Standout biographies can set `mustRead: true` and a short `mustReadReason`; the Fan view paints those ancestors in a darker shade of their family-branch color. Wave 4 adds ship manifests, Pennsylvania death-certificate numbers, the St. Mary's founding story, and further pedigree collapses without duplicating existing people. A later pass verifies Christine Arnold as the daughter of John Arnold and Maria Eva Schmitt, adds Ursula Zip, and replaces the doubtful 1741 *Marlborough* attribution for Jacob Egg with his Solothurn origin.
- `public/data/summary.md` — the family chronicle
- `public/data/ancestor-stories.json` — headlines, narrative stories, sourced facts, and remaining mysteries for every non-living ancestor
- `public/artifacts/` — historical images, maps, period paintings for Peter Philip Hahn’s 1744 *Phoenix* story, and the labeled artistic reconstruction of the 1741 ship *St. Andrew*
- `public/artifacts/primary-sources/` — archival scans, including the 1741 passenger list, 1804 Dauphin County deed and indexes, Pennsylvania death-certificate index pages, the 1850 census page for Philip Allwein, and Mary Carolyn Hartman's family papers (1943 hospital birth certificate, 1961 marriage certificate, and 1996 divorce and name-retake papers)

Family notes, added people, and added artifacts stay in the browser. Export JSON to keep a copy.
