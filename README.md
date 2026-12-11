# OrbitPulse — Web Observability Studio

**Website Uptime and Performance Monitor | Micro-Project**

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JavaScript-00897B)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open%20OrbitPulse-00897B?style=for-the-badge&logo=render)](https://orbitpulse-demo.onrender.com)

OrbitPulse is a lightweight website monitoring application that records availability, HTTP status codes, response times and certificate information. It transforms real monitoring observations into a responsive navy-and-teal dashboard with historical analysis, performance comparisons and downloadable reports.

## Live demo

**[Open OrbitPulse — Website Uptime and Performance Monitor](https://orbitpulse-demo.onrender.com)**

[![Open Live Demo](https://img.shields.io/badge/Open-Live%20Demo-00897B?style=for-the-badge&logo=render)](https://orbitpulse-demo.onrender.com)

- **Hosted demo:** [https://orbitpulse-demo.onrender.com](https://orbitpulse-demo.onrender.com) — open directly in your browser; no Python installation required. The hosted service is designed to be read-only, with automatic monitoring, analytics, filters and report exports. Its availability depends on Render; the first request may take longer if the service is asleep.
- **Health check:** [Service status](https://orbitpulse-demo.onrender.com/healthz).
- **Full local version:** `http://127.0.0.1:8772/` after starting `python server.py`. Use this version to add, pause or remove targets, run manual scans and change preferences.
- **Source code:** [GitHub repository](https://github.com/Dwarakanathan12/OrbitPulse).

The hosted URL was supplied by the project owner; independent runtime verification is pending. Monitoring results are collected while the service runs and are not a guaranteed continuous seven-day dataset.

### Run the full application locally

Requires Python 3.9 or newer and an internet connection. No third-party Python packages are required.

1. Download this repository using **Code → Download ZIP** and extract it, or clone:

   ```bash
   git clone https://github.com/Dwarakanathan12/OrbitPulse.git
   cd OrbitPulse
   ```

2. From the folder containing `server.py`, run:

   ```bash
   python server.py
   ```

   Windows users can also double-click `START_WINDOWS.bat`.
3. Open `http://127.0.0.1:8772/` in a browser.
4. Click **Run check** and allow the initial checks to complete. Keep the terminal open to collect observations. Press Ctrl+C to stop.

### Deploy the read-only public demo on Render

To create your own separate instance, use the included Blueprint:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Dwarakanathan12/OrbitPulse)

If you prefer manual setup, follow these steps:

1. Sign in at [Render Dashboard](https://dashboard.render.com/) and create a **Web Service**.
2. Connect the `Dwarakanathan12/OrbitPulse` repository, branch `main`.
3. Use the following configuration:

   | Setting | Value |
   | --- | --- |
   | Runtime | Python |
   | Build command | `python -m compileall -q server.py demo_server.py` |
   | Start command | `python demo_server.py` |
   | Environment variable | `DEMO_HOST=0.0.0.0` |
   | Port | Render supplies `PORT` automatically |
   | Health check path | `/healthz` |

4. Select a suitable instance plan (Free if available), deploy, and open the assigned HTTPS address.
5. Verify that the dashboard and `/healthz` load at your own service's assigned URL.

Do not deploy `server.py` directly to the public internet. It is the local interactive application, not a production-hardened multi-user service.

**Hosting limitations:** The demo uses an isolated temporary SQLite database; history resets on restart or redeploy. Free Render services can sleep after 15 minutes without incoming traffic, so they cannot guarantee continuous monitoring or a complete seven-day dataset. Keep the original local application running for genuine assignment data, or use a suitable always-on service with persistent storage after security review. See [Render free service limits](https://render.com/docs/free). Monitor only websites you have appropriate permission to check.

## Key features

| Feature | Description |
| --- | --- |
| Live monitoring | Concurrent HTTP/HTTPS checks of 12 default websites |
| Availability | Observed uptime and latest HTTP status |
| Performance | Average response time, P95 latency and ranking |
| Network information | IPv4 lookup and HTTPS certificate expiry |
| Anomaly detection | Statistical identification of unusually slow responses |
| Incident journal | Detected failures and recovery observations |
| Analytics | Seven-day hourly response-time heatmap |
| Site management | Add, pause, resume and remove targets (local version) |
| Settings | Check interval and slow-response threshold (local version) |
| Exports | Seven-day CSV and JSON reports |

## System architecture

```mermaid
flowchart LR
    A[Public websites] <-->|HTTP / HTTPS| B[Python monitoring worker]
    B --> C[(SQLite database)]
    C --> D[Analytics and HTTP API]
    D --> E[HTML / CSS / JavaScript dashboard]
    D --> F[CSV and JSON reports]
```

The monitoring worker checks enabled websites every five minutes by default. The dashboard periodically retrieves the latest data through an HTTP API and calculates visual summaries. The public demonstration uses the same worker and analytics, but disallows visitor mutations.

## Dataset

OrbitPulse uses a **self-generated real-time website performance monitoring dataset**, not a downloaded Kaggle dataset.

| Field | Meaning |
| --- | --- |
| site_id | Monitored website identifier |
| checked_at | Observation time (Unix timestamp) |
| http_code | HTTP response code |
| latency_ms | Time until response headers, in milliseconds |
| healthy | Successful check indicator |
| ip | Resolved IPv4 address |
| tls_days | Remaining certificate validity in days, if available |
| error | Request failure information |
| unusual | Unusual latency flag |

The local database `orbitpulse.sqlite3` is created automatically and excluded from Git. Data collection happens only while the monitor runs. At 12 sites and five-minute intervals, approximately 24,192 observations are possible over seven uninterrupted days, excluding scan overhead and interruptions.

## How to demonstrate to faculty

1. Open the dashboard and explain the total, healthy and failing website counters.
2. Show monitored websites, HTTP status, uptime, average and P95 response time.
3. Explain the hourly heatmap, performance leaders, incident journal and signal feed.
4. Download CSV or JSON to demonstrate the collected dataset.
5. In the local version, demonstrate adding an authorized website, pausing/resuming a target and adjusting the monitoring interval.

## Technology stack

- **Backend:** Python standard library (`http.server`, `urllib.request`, `concurrent.futures`, `socket`, `ssl`)
- **Frontend:** HTML5, CSS3, JavaScript
- **Database:** SQLite
- **Analytics:** Python statistics, P95 percentile and custom reliability scoring
- **Deployment:** local Windows launcher; separate read-only hosted demo entry point

## Project structure

```text
OrbitPulse/
├── server.py          # Full local monitoring application
├── demo_server.py     # Read-only hosted demo
├── render.yaml        # Render deployment Blueprint
├── index.html         # Dashboard layout
├── styles.css         # Responsive styling
├── script.js          # Dashboard API and visualizations
├── START_WINDOWS.bat  # Windows launcher
├── tests/test_app.py  # Offline tests
├── README.md
└── .gitignore
```

## Testing

```bash
python -m unittest discover -s tests -v
```

To smoke-test the demo locally, stop the full application first, run `python demo_server.py`, open `http://127.0.0.1:8772/`, and check `/healthz`. The public demo should reject all POST requests with HTTP 403.

## Monitoring interpretation and limitations

- HTTP 200–399 counts as reachable. Redirects are not followed; HTTP 403 may indicate automated-request blocking rather than a global outage.
- Observed uptime is successful checks divided by total checks over the latest seven days, not guaranteed global availability.
- Latency measures time to response headers, not full page rendering. Incident times are observed check times.
- Missing certificate information does not imply expiry. TLS checks are separate.
- P95 uses the nearest-rank method. Reliability score combines 85% uptime and up to 15 points for latency.
- An anomaly requires five prior successful samples and latency above the preceding 30-successful-check mean plus the greater of 150 ms or three standard deviations. This is statistical detection, not trained AI.
- The public demo is educational and read-only, not a production monitoring service.

## Future scope

Persistent cloud storage, authenticated multi-user access, email alerts, regional monitoring and advanced predictive analytics.

## Academic project

**Topic:** Website Uptime and Performance Monitor  
**Department:** Information Technology, Alliance School of Advanced Computing  
**Institution:** Alliance University, Bengaluru
