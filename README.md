# OrbitPulse — Web Observability Studio

A **standalone local** Python monitoring application with an original navy/teal/white operations dashboard. Project 2: Website Uptime and Performance Monitor.

## Windows quick start

1. Install Python 3.9 or later (tested with Python 3.x), and make it available from the command line.
2. Extract the ZIP so that `server.py`, `index.html`, `styles.css`, and `script.js` are in the same folder.
3. Double-click `START_WINDOWS.bat` **or** run `python server.py` in that folder.
4. In a browser, manually enter **http://127.0.0.1:8772/**. **Do not add a trailing `?`**.
5. Keep the command window open while monitoring. Stop with Ctrl+C.

There is no external package to install; Python's standard library is sufficient. The database `orbitpulse.sqlite3` is created on first run. Don't upload database files to public repositories.

## Features

- 12 default monitored websites; add, pause, resume or remove sites.
- Concurrent automatic HTTP health checks every 5 minutes by default; manual scan button.
- HTTP status, average response time, P95 latency, observed uptime, website score.
- Domain IPv4 lookup, HTTPS certificate remaining days, unusual-latency detection.
- Latest 7-day hourly latency heatmap, performance ranking, incident journal, signal feed.
- Configurable check interval (30–3600 seconds) and slow threshold (100–30000ms).
- Persistent SQLite database, downloadable seven-day CSV and JSON reports.
- Responsive sidebar dashboard, search and status filters, HTTP API.

## Monitoring interpretation

HTTP 200–399 means reachable. Redirects are **not followed** (to avoid internal-network scans); redirects count as reachable. Network/server failures are recorded. Some public websites block automated requests, so 403 doesn't necessarily indicate a website outage. A sample indicates what this laptop observed, not global availability. Uptime is the percentage of healthy checks within seven days; incident start/end are observed check times, not exact outage durations. Mean response time includes the time until response headers, not full web-page download. Certificate checks are separate from the website request, and certificate errors or missing values don't imply expiry.

The reliability score is 85% uptime plus up to 15 points based on average latency vs. configured threshold. P95 uses the nearest-rank method. Unusual latency is flagged after at least five earlier successful checks, if the response exceeds the preceding 30 successful responses' mean + max(150ms, 3 standard deviations). No trained ML model is used. The heatmap uses the viewer's local browser timezone.

Data are only collected while the app runs, and a full 7-day dataset requires continuous operation. A local SQLite database is excluded from Git by `.gitignore`. **Do not use monitoring of sites without appropriate permission**, and do not make this local server publicly accessible without security review.

## Files

- `server.py`: Python backend, monitoring worker, SQLite, API.
- `index.html`: dashboard markup.
- `styles.css`: original responsive styling.
- `script.js`: frontend logic, graphs and API integration.
- `START_WINDOWS.bat`: launcher for Windows.
- `tests/test_app.py`: offline unit/API tests (run `python -m unittest discover -s tests -v`).
- `.gitignore`: excludes local databases and caches.

## Endpoints

- `GET /api/overview` — current snapshot and seven-day recorded checks.
- `POST /api/scan` — request a new scan (queued).
- `POST /api/site` — add `{name,url}`.
- `POST /api/site/delete` and `POST /api/site/toggle` — `{id}`.
- `POST /api/settings` — `{interval,slow_ms}`.
- `GET /api/export.csv` and `/api/export.json` — downloads.

Default port: **8772**, distinct from NexusGuard (8768), SiteScope (8766), and other earlier projects.