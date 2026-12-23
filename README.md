# The Tell

**Tell me without telling me.** A curated catalog of alternative datasets that indirectly reveal sustainability behavior.

## Why

Self-reported sustainability data is noisy, lagging and easy to game. Other datasets reveal the same behavior indirectly: what was built, bought, permitted, registered or dispatched. The Tell catalogs those datasets and says plainly what each one can and cannot show.

## First edition: the grid, from one town

The catalog starts small: one town (Arlington, Massachusetts), one community electricity program, one grid operator.

### Arlington Community Electricity (ACE)

ACE is the Town of Arlington's municipal aggregation program. It changes the supply portion of an electric bill; Eversource still delivers the power. The ACE site says supply is about half of a typical bill.

Prices as listed on ace.arlingtonma.gov, retrieved 2026-12-20:

| Product | Price | MA Class I renewable content (2026) |
|---|---|---|
| Arlington Basic | 13.380 ¢/kWh | 30% (state minimum) |
| ACE Local Green (default) | 16.230 ¢/kWh | 100% |
| ACE Local Greenest | 17.430 ¢/kWh | 130% |
| Eversource Basic Service (Aug 2026 – Jan 2027) | 17.323 ¢/kWh | 30% (state minimum) |

The ACE contract runs from November 2024 to December 2027. The renewable content is delivered through renewable energy certificates (RECs), which are matched to usage over a year.

### The grid behind it

Arlington sits inside ISO New England (ISO-NE), one of the regional operators that run wholesale power markets without owning plants or lines. Each operator runs three kinds of market:

- **Energy:** day-ahead and real-time prices that vary by location.
- **Capacity:** payments to generators for being available in future years.
- **Ancillary services:** fast-responding resources that hold the grid at 60 Hz.

Background on how these markets came to exist is drawn from the Stepchange Show episode "The Story of the Grid" (stepchange.show/grid).

### The core idea

ACE's claim is contractual and annual. The grid's behavior is physical and hourly. The difference between the two is the first "tell":

1. **Claim vs. physics:** a 100% renewable default on paper, against the actual ISO-NE fuel mix in the hours Arlington uses power.
2. **The other half of the bill:** capacity, transmission and delivery costs that an aggregation program cannot change.
3. **Revealed preference:** how many residents opt down to Basic or up to Greenest as the price gap moves.

## Entry format

Every catalog entry has the same fields:

- **Claim:** what is said or reported.
- **Tell:** the indirect signal.
- **Source:** dataset and publisher.
- **Granularity:** geographic and time resolution.
- **Cadence:** how often it updates.
- **Licence:** terms of use.
- **What it can't tell you:** limits and confounders.

## Candidate entries

Sources below are candidates. Access terms and town-level coverage have not been verified yet.

| Claim | Tell | Candidate source |
|---|---|---|
| "100% renewable" default | Hourly fuel mix when power is actually used | ISO-NE real-time fuel mix; EIA hourly grid monitor |
| REC supply is adequate | Suppliers paying the compliance penalty instead | MA DOER compliance reports; NEPOOL GIS public reports |
| Competitive, stable price | Wholesale and capacity prices for the Boston zone | ISO-NE zonal prices and capacity auction results |
| Residents choose green | Opt-out and opt-down rates | ACE aggregation plan and DPU filings |
| The town is electrifying | Heat pump, solar, EV charger and service-upgrade permits | Arlington building permits; Mass Save town-level data |
| EV adoption is rising | Registrations by fuel type | Massachusetts Vehicle Census |
| Solar is growing | Installed capacity against rooftop potential | MassCEC production tracking; Eversource hosting capacity maps |
| Clean energy is coming | Projects stuck in or withdrawn from the queue | ISO-NE interconnection queue |

## Principles

- **Complement, not exposé.** RECs are a legitimate instrument. The aim is to add an hourly, physical view next to the annual, contractual one.
- **Aggregate only.** Permit and meter data is published at town or neighborhood level, never by address.
- **State the limits.** Every entry says what the data cannot show.

## The site

A [Dash](https://dash.plotly.com/) app with a splash page and a page of cards, one card per tell.

| Path | What it is |
|---|---|
| `app.py` | The app: splash page, tells page and routing. |
| `eia.py` | Fetches hourly ISO-NE generation from the EIA API and works out the shares. |
| `tells/card.py` | The shared card layout: data on top, claim, headline, blurb, click-to-reveal tell, sources. |
| `tells/renewable_default.py` | The first tell. |
| `tells/__init__.py` | The list of live tells and the "coming soon" slots. |
| `assets/style.css` | All styling. |
| `tests/` | Tests for the share calculation and the saved-data fallback. |

### Run it

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Then open http://127.0.0.1:8050/.

The app uses EIA's shared `DEMO_KEY` unless `EIA_API_KEY` is set. The demo key is rate limited, so register a free key at https://www.eia.gov/opendata/ and set it before running:

```powershell
$env:EIA_API_KEY = "your-key"
```

Data is refreshed at most every 30 minutes. If EIA can't be reached, the card shows the last saved copy and says so.

### Run the tests

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest
```

### Add the splash photo

Save a photo as `assets/splash.jpg` (`.jpeg`, `.png` and `.webp` also work). The splash page picks it up and darkens it so the title stays readable. Without a photo it shows a gradient.

### Add a tell

1. Copy `tells/renewable_default.py` to a new module and change its `build()` function. It returns `tell_card(...)`.
2. Add the new `build` to `TELLS` in `tells/__init__.py`.
3. Remove its entry from `UPCOMING` if it had a "coming soon" slot.

### Deploy to PythonAnywhere

Pushes to `main` run `.github/workflows/deploy-pythonanywhere.yml`, which pulls the code on PythonAnywhere and reloads the web app. Until the secrets below exist, the workflow skips itself.

One-time setup on PythonAnywhere:

1. In a Bash console, clone the repo to `~/thetell`, create a virtualenv and run `pip install -r requirements.txt`. Leave that console open; the workflow sends `git pull` to it.
2. On the Web tab, add a web app. If `<username>.pythonanywhere.com` is already used by another site, choose "Your own domain" and enter `thetell-<username>.pythonanywhere.com`; this needs a plan that allows more than one web app. Pick manual configuration, and point the web app at the virtualenv.
3. Edit the web app's WSGI file so it contains:

   ```python
   import os
   import sys

   os.environ["EIA_API_KEY"] = "your-key"
   sys.path.insert(0, "/home/<username>/thetell")

   from app import app
   application = app.server
   ```

One-time setup on GitHub, under Settings → Secrets and variables → Actions:

| Name | Kind | Value |
|---|---|---|
| `PA_USERNAME` | Secret | PythonAnywhere username |
| `PA_API_TOKEN` | Secret | API token from the PythonAnywhere Account page |
| `PA_CONSOLE_ID` | Secret | ID of the open Bash console (the number in its URL) |
| `PA_WEBAPP_DOMAIN` | Variable | The web app's address, e.g. `thetell-<username>.pythonanywhere.com`. Leave unset if the site is at `<username>.pythonanywhere.com`. |

`api.eia.gov` is on PythonAnywhere's allowlist for free accounts, so the live data works there. PythonAnywhere's free and Developer plans include one web app each; the Custom plan allows more.

After changing `requirements.txt`, run `pip install -r requirements.txt` in the PythonAnywhere virtualenv by hand; the workflow only pulls code.

## Roadmap

1. More tells, starting with the two "coming soon" slots.
2. Verify access, licence and coverage for each remaining candidate source.
3. A written catalog of all entries in the format above.

## Status

The site runs locally with one live tell: the 100% renewable default against the New England grid's hourly fuel mix. It is not deployed yet.

## Disclaimer

Independent project. Not affiliated with the Town of Arlington, ACE, Eversource, ISO-NE or Stepchange.
