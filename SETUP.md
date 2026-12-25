# Setup Notes: The Olympian Pitch

Copy everything in this folder into your `AdrianShah/AdrianShah` repo root
(same structure: `.github/`, `assets/`, `data/`, `config/`, `scripts/`, `README.md`,
`package.json`). **The `.github/` folder must be present on the remote repo**;
without it, none of the auto-updated sections will work.

## 1. Repo settings
- **Settings → Actions → General → Workflow permissions** → set to
  **"Read and write permissions"**. Without this, both Actions will
  fail on the `git push` step. This is the #1 cause of a silently broken
  profile README.

## 2. Secrets
- `fixtures.yml` and `results.yml` use an **`API_SPORTS_KEY`** secret (free plan at
  api-sports.io) for Greek/European basketball. Soccer, NBA, NHL and WNBA come from
  ESPN's public API and need no key. Keys only live in Actions; the phone never holds them.
  1. Register for a free key at https://www.football-data.org/client/register
  2. Repo → Settings → Secrets and variables → Actions → New repository secret
     → name it `FOOTBALL_DATA_TOKEN`.

## 3. First-time setup
1. Push the full repo including `.github/workflows/`.
2. Go to **Actions** and manually run each workflow once:
   - **Import Fixtures**, then **Render Picks README**

> **Note:** The 3D contribution pitch workflow was removed. Picks (fixtures / results / render) are the active automation workflows.

## 4. Manual maintenance
- **Picks** come from the iOS app, which writes `data/picks.json` through the
  GitHub Contents API with a fine-grained PAT (this repo only, Contents read/write).
  Each file has one writer: the app writes `picks.json`; Actions write
  `fixtures.json`, `results.json` and `README.md`.
  - `fixtures.yml` (twice daily): every ESPN soccer league for 7 days (main leagues 14),
    NBA/NHL/WNBA, and API-Sports basketball, per `config/competitions.json`
  - `results.yml` (every 3h): scores picked matches, re-renders the README
  - `readme.yml` (on push to `data/picks.json`): tests + re-renders the README
  - Draw is a valid soccer pick. Picks locked after kickoff don't count.
  - World Cup 2026 YAML and scripts are in `archive/` (migrated by `scripts/migrate_wc.js`).
- **Animated header** (`assets/header.svg`): edit the copy block at the top of
  `scripts/build_header.js`, then run `node scripts/build_header.js`. It is one SVG with CSS
  animation and no external files, so it loops inside the README like a video.
- **Profile views**: uses [komarev.com](https://komarev.com/ghpvc/?username=AdrianShah)
  inside a collapsible **Profile stats** section at the bottom of the README.
