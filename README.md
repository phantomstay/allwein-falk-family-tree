# Allwein & Falk Family Tree

An archival family tree for Luke Anthony Allwein. The five views — Tree, Artifacts, Timeline, Places, and Summary — use the verified research record in `public/data`.

Mary E. (Arnold) Allwein is recorded as born on August 17, 1939.

## Run

```bash
npm install
npm run dev
```

The development server listens on `http://127.0.0.1:4173`.

## GitHub Pages

The production build uses relative asset paths, so the same `dist/` works at the site root and under `/allwein-falk-family-tree/`.

A push to `main` builds the app and deploys `dist/` with `.github/workflows/deploy-pages.yml`. In the repository settings, set Pages to deploy from GitHub Actions. The published address is `https://phantomstay.github.io/allwein-falk-family-tree/`.

## Data

- `public/data/dataset.json` — people, sources, artifacts, timeline, places, and open research questions
- `public/data/summary.md` — the family narrative
- `public/artifacts/` — the four historical images

Family notes, added people, and added artifacts stay in the browser. Export JSON to keep a copy.
