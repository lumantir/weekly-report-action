<p align="center">
  <a href="https://lumantir.com"><img src="https://raw.githubusercontent.com/lumantir/.github/main/assets/olho.gif" width="88" alt="Lumantir"></a>
</p>

<h1 align="center">L U M A N T I R</h1>
<p align="center"><b>Weekly world risk report</b><br><sub>A GitHub Action that writes WORLD-RISK.md every week</sub></p>

<p align="center">
  A GitHub Action that writes a <code>WORLD-RISK.md</code> in your repository every week, from Lumantir's live data:<br>
  world risk, countries in conflict, ships and aircraft moving, the busiest straits, internet outages and markets.
</p>

<p align="center">
  <a href="https://lumantir.com"><img src="https://lumantir.com/badge/world-risk.svg" alt="World risk"></a>
  <a href="https://lumantir.com"><img src="https://lumantir.com/badge/ships-live.svg" alt="Ships live"></a>
  <a href="https://lumantir.com"><img src="https://lumantir.com/badge/conflicts.svg" alt="Countries in conflict"></a>
</p>

<p align="center"><sub><a href="#quick-start">Quick start</a> &nbsp;·&nbsp; <a href="#what-the-report-looks-like">The report</a> &nbsp;·&nbsp; <a href="#inputs">Inputs</a> &nbsp;·&nbsp; <a href="https://lumantir.com">lumantir.com</a></sub></p>

---

## Quick start

Create `.github/workflows/world-risk.yml`:

```yaml
name: World risk report

on:
  schedule:
    - cron: "0 9 * * 1"   # every Monday, 09:00 UTC
  workflow_dispatch:

permissions:
  contents: write

jobs:
  report:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: lumantir/weekly-report-action@v1
```

That's all. No key is needed: every Monday the action writes `WORLD-RISK.md` and commits it if it changed.
Run it once now from the **Actions** tab with **Run workflow**.

## What the report looks like

```markdown
# World risk report

Week of **2026-12-07** · generated 2026-12-07 09:00 UTC from live data by Lumantir.

## This week

|                         | Now                  |
|-------------------------|----------------------|
| World risk              | **5.5 / 10** (Alert) |
| Alert lights            | 5 red · 2 amber · 4 green |
| Countries in conflict   | 28                   |
| Ships live at sea       | 41,234               |
| Aircraft in the air     | 10,876               |
| Internet outages        | 3 countries          |
| Bitcoin                 | $97,432 ↓ 1.2%       |

## Markets · ## Straits · ## Past weeks (the last 12 weeks, one row per week)
```

The numbers above are an example; yours come live from [lumantir.com](https://lumantir.com).
The "Past weeks" table keeps growing week after week, so the file becomes a small history of the world.

## With a Lumantir key (optional)

A `lum_...` key adds two sections: **Life levels (world)**, where 1 is among the calmest moments on record and 10
among the worst, and **Conflict hot spots**, with deaths in the last month. The entry key from
[lumantir.com/agente](https://lumantir.com/agente/) is enough. The action makes two calls a week.

1. Get a key at [lumantir.com/agente](https://lumantir.com/agente/).
2. In your repository: **Settings → Secrets and variables → Actions → New repository secret**, name `LUMANTIR_API_KEY`.
3. Pass it to the action:

```yaml
      - uses: lumantir/weekly-report-action@v1
        with:
          api-key: ${{ secrets.LUMANTIR_API_KEY }}
```

## Inputs

| Input | Default | |
|---|---|---|
| `api-key` | (none) | Optional `lum_...` key, from a secret |
| `output` | `WORLD-RISK.md` | Path of the report |
| `commit` | `true` | Commit and push the report when it changed |
| `commit-message` | `World risk report (Lumantir)` | Commit message |

## Outputs

| Output | |
|---|---|
| `world-risk` | World risk this week, 0 to 10 |
| `report` | Path of the report |

Use them in later steps, for example to post to a chat when the risk goes above 7:

```yaml
      - uses: lumantir/weekly-report-action@v1
        id: lumantir
      - if: ${{ steps.lumantir.outputs.world-risk >= 7 }}
        run: echo "World risk is high this week"
```

## How it behaves

- **Never a broken report.** If Lumantir cannot be reached, or is still refreshing its numbers, the step fails and the
  previous `WORLD-RISK.md` stays as it was.
- **Commits only on change**, with the `github-actions[bot]` identity. Set `commit: "false"` to only write the file
  (to attach it to a release, open a pull request with another action, and so on).
- **Nothing to install.** Runs on any GitHub-hosted runner.

## More from Lumantir

- [lumantir/badges](https://github.com/lumantir/badges): live badges for your README.
- [lumantir/widget](https://github.com/lumantir/widget): a dark live card for any website.

<br>
<p align="center">
  <a href="https://lumantir.com"><img src="https://raw.githubusercontent.com/lumantir/claude-plugin/main/lumantir/.claude-plugin/icon.png" width="36" alt="Lumantir"></a><br>
  <sub><b>L U M A N T I R</b><br>The whole world, live · <a href="https://lumantir.com">lumantir.com</a></sub>
</p>
