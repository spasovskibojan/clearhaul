# ClearHaul

Weather-aware truck routing. Enter a lane, a departure time and a load. ClearHaul compares three routes, checks the forecast at the time the truck reaches each checkpoint, and recommends the safest route that does not waste time.

**Live app:** https://clearhaul-routing.onrender.com (free plan, so the first request can take about a minute)

![Three routes with checkpoints, risk levels and the weather heatmap](docs/screenshot.png)

**Stack:** Django REST Framework, React, Leaflet, Bootstrap. No database and no API keys.

## Run it locally

Needs Python 3.12+ and Node 22+.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS and Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env          # macOS and Linux: cp
python manage.py runserver
```

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open http://localhost:5173 and pick one of the example trips.

Tests: `pytest` and `ruff check .` in `backend`, `npm test` and `npm run lint` in `frontend`.

## How it works

```mermaid
flowchart LR
    form[Trip form] --> plan[POST /api/trips/plan/]
    plan --> routes[Three route options<br/>Valhalla or OSRM]
    routes --> eta[Checkpoints and ETAs<br/>10, 25 or 50 miles]
    eta --> weather[Forecast at each ETA<br/>Open-Meteo]
    weather --> risk[Risk rules and load]
    risk --> rank[Ranking]
    rank --> map[Map and route cards]
    map --> heat[POST /api/heatmap/<br/>49 hourly frames]
```

| File in `backend/routing` | Does |
|---|---|
| `services/route_options.py` | Builds three clearly different routes |
| `services/schedule.py` | Turns driving time into clock time, with legal rest breaks |
| `services/weather.py` | Fetches forecasts in batches and reads them at any minute |
| `risk.py` | The risk table and the load rules |
| `services/recommendation.py` | Ranks the routes and explains the choice |
| `services/heatmap.py` | Builds the weather grid around the routes |
| `services/trip_planner.py` | Puts the steps above together |

## Decisions

**Three routes.** Routing APIs often return one or two routes on long lanes. The missing ones are built by sending the truck through highway hubs away from the main route (`data/hubs.json`). A route is dropped if it shares over 80% of its corridor with a better one, takes 50% longer than the fastest, or drives in and out on the same road. If that leaves fewer than three, near-duplicates up to 95% shared are allowed.

**Truck or car routing.** Up to 750 miles, Valhalla routes a truck with the gross weight: the load plus 35,000 lb for the truck and trailer. Its public server rejects longer trips, so those use OSRM, which routes a car. OSRM is also the backup when Valhalla is down. The app says when a route ignores bridge heights and weight limits. Speed is capped at 65 mph in both cases.

**ETAs include rest.** A trip over 11 driving hours needs a 10 hour rest, which changes the weather the truck meets. The 30 minute break after 8 hours is included too. Both can be turned off in the form.

**Weather at the ETA.** Wind is interpolated to the minute. Rain and snow are hourly totals, so the hour that contains the ETA is used. Risk uses sustained wind; gusts are only shown. A missing forecast is an error, never "Low".

**Risk limits.** The worst condition decides the level. Where two bands share a limit, the higher risk wins, so 0.25 in/hr of rain is High. No Travel starts at 55 mph, but only above 1.00 in/hr of rain and 3 in/hr of snow, as the rules say.

**Risk miles.** Each mile takes the risk of its nearest checkpoint.

**Recommendation.** Routes are ranked by fewest Severe miles, fewest High miles, lowest average risk, then shortest time. A route with any No Travel checkpoint ranks below every open route. If all three are closed, the app recommends waiting instead of picking one.

**Average risk uses one common distance.** All three routes are averaged over the length of the longest one. With its own length, a detour would score better just by adding calm miles around the same storm.

**Heatmap without requests.** All 49 hours arrive in one response, and the browser draws each frame on a small canvas. Moving the slider makes no network calls, and a frame takes about 2 ms to draw on my laptop.

**No database.** Nothing needs to be stored. Routes are cached in memory for 6 hours and forecasts for 1 hour, so the API runs as one process with threads.

## Limits

- All data comes from free public servers. Place search covers cities and ZIP codes, not street addresses. Open-Meteo allows about 600 locations a minute, 5,000 an hour and 10,000 a day per IP. On Render that IP is shared with other apps, so when the server is refused, the browser fetches the forecasts from its own IP and the server still calculates the risk. If both are refused, the app says so.
- Departure can be up to 9 days ahead, because of the forecast range.
- Traffic, road closures and hours already driven before the trip are not included.
- With more users I would host Valhalla for truck routing on every trip, move the cache to Redis and use a paid weather plan.

## Deploy

`render.yaml` describes both services for Render. If you deploy a copy, change the service names and the three URLs in it.
