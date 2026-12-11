"""OrbitPulse: local website health monitoring application, Python stdlib only."""
from __future__ import annotations

import csv
import io
import json
import math
import socket
import sqlite3
import ssl
import statistics
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / 'orbitpulse.sqlite3'
HOST = '127.0.0.1'
PORT = 8772
RUNNING = threading.Lock()
WAKE = threading.Event()
STOP = threading.Event()
SEED = [
    ('Python', 'https://www.python.org'),
    ('GitHub', 'https://github.com'),
    ('Wikipedia', 'https://www.wikipedia.org'),
    ('Mozilla', 'https://www.mozilla.org'),
    ('Apache', 'https://www.apache.org'),
    ('Debian', 'https://www.debian.org'),
    ('W3C', 'https://www.w3.org'),
    ('IANA', 'https://www.iana.org'),
    ('NumPy', 'https://numpy.org'),
    ('Pandas', 'https://pandas.pydata.org'),
    ('Stack Overflow', 'https://stackoverflow.com'),
    ('Example', 'https://example.com'),
]


def conn():
    c = sqlite3.connect(DB_PATH, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA busy_timeout=20000')
    return c


def setup():
    with conn() as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript('''
            CREATE TABLE IF NOT EXISTS sites(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS checks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                site_id INTEGER NOT NULL,
                checked_at INTEGER NOT NULL,
                http_code INTEGER,
                latency_ms REAL,
                healthy INTEGER NOT NULL,
                ip TEXT,
                tls_days INTEGER,
                error TEXT,
                unusual INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(site_id) REFERENCES sites(id)
            );
            CREATE INDEX IF NOT EXISTS ix_checks_site_time ON checks(site_id, checked_at);
            CREATE TABLE IF NOT EXISTS preferences(key TEXT PRIMARY KEY, value INTEGER NOT NULL);
        ''')
        if db.execute('SELECT COUNT(*) FROM sites').fetchone()[0] == 0:
            db.executemany('INSERT INTO sites(name,url,created_at) VALUES(?,?,?)',
                           [(name, url, int(time.time())) for name, url in SEED])
        db.execute('INSERT OR IGNORE INTO preferences VALUES (?,?)', ('interval', 300))
        db.execute('INSERT OR IGNORE INTO preferences VALUES (?,?)', ('slow_ms', 1600))


def prefs():
    with conn() as db:
        return {r['key']: r['value'] for r in db.execute('SELECT key,value FROM preferences')}


def public_url(value: str):
    """Local dashboard must not be usable as an internal-network scanner."""
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError('Enter a shorter HTTPS website URL')
    p = urlsplit(value.strip())
    if p.scheme not in ('https', 'http') or not p.hostname or p.username or p.password:
        raise ValueError('Enter a valid http:// or https:// website address')
    if p.port not in (None, 80, 443):
        raise ValueError('Only regular HTTP and HTTPS ports are supported')
    host = p.hostname
    if host.lower() == 'localhost' or host.endswith('.local'):
        raise ValueError('Only publicly accessible websites are allowed')
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        if not addresses or any(not ip_address(a[4][0]).is_global for a in addresses):
            raise ValueError('Only publicly accessible websites are allowed')
    except socket.gaierror as exc:
        raise ValueError('Cannot resolve website domain') from exc
    return value.strip(), host


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Redirects can be used to access internal networks; do not follow them.
        return None


def check_site(site):
    site_id, url = site['id'], site['url']
    start = time.perf_counter()
    code = 0
    error = ''
    ip = ''
    tls_days = None
    host = urlsplit(url).hostname
    try:
        _, host = public_url(url)
        ip = socket.gethostbyname(host)
        req = urllib.request.Request(url, headers={'User-Agent': 'OrbitPulse-Monitor/1.0'})
        opener = urllib.request.build_opener(NoRedirect())
        try:
            with opener.open(req, timeout=7) as response:
                code = response.getcode()
        except urllib.error.HTTPError as exc:
            code = exc.code
            error = f'HTTP {code}'
    except Exception as exc:
        error = str(exc)[:240]
    latency = round((time.perf_counter() - start) * 1000, 1)
    # HTTP 3xx proves that an endpoint responds, even when redirects are not followed.
    healthy = int(200 <= code < 400)
    if urlsplit(url).scheme == 'https' and host:
        try:
            with socket.create_connection((host, 443), timeout=4) as raw:
                with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as secure:
                    expiry = ssl.cert_time_to_seconds(secure.getpeercert()['notAfter'])
                    tls_days = math.floor((expiry - time.time()) / 86400)
        except Exception:
            pass
    with conn() as db:
        history = [r['latency_ms'] for r in db.execute('''
            SELECT latency_ms FROM checks WHERE site_id=? AND healthy=1
            ORDER BY id DESC LIMIT 30''', (site_id,))]
        unusual = int(healthy and len(history) >= 5 and latency > (
            statistics.mean(history) + max(150, 3 * statistics.pstdev(history))))
        db.execute('''INSERT INTO checks(site_id,checked_at,http_code,latency_ms,healthy,ip,tls_days,error,unusual)
                      VALUES(?,?,?,?,?,?,?,?,?)''',
                   (site_id, int(time.time()), code, latency, healthy, ip, tls_days, error, unusual))


def scan():
    if not RUNNING.acquire(blocking=False):
        return False
    try:
        with conn() as db:
            sites = [dict(r) for r in db.execute('SELECT id,url FROM sites WHERE enabled=1')]
        with ThreadPoolExecutor(max_workers=6) as executor:
            list(executor.map(check_site, sites))
    finally:
        RUNNING.release()
    return True


def schedule():
    while not STOP.is_set():
        scan()
        WAKE.wait(timeout=prefs()['interval'])
        WAKE.clear()


def p95(vals):
    if not vals:
        return None
    ordered = sorted(vals)
    return round(ordered[math.ceil(len(ordered)*0.95)-1], 1)


def state():
    after = int(time.time()) - 7 * 86400
    with conn() as db:
        sites = [dict(r) for r in db.execute('SELECT * FROM sites ORDER BY name')]
        history = [dict(r) for r in db.execute('SELECT * FROM checks WHERE checked_at>=? ORDER BY checked_at,id', (after,))]
    groups = {}
    for r in history:
        groups.setdefault(r['site_id'], []).append(r)
    outputs, incidents = [], []
    settings = prefs()
    for site in sites:
        checks = groups.get(site['id'], [])
        successful = [c['latency_ms'] for c in checks if c['healthy']]
        last = checks[-1] if checks else None
        uptime = round(100*len(successful)/len(checks), 2) if checks else None
        avg = round(statistics.mean(successful), 1) if successful else None
        score = round(uptime * .85 + 15 * min(1, settings['slow_ms'] / max(1, avg or settings['slow_ms']))) if uptime is not None else None
        fail_start = None
        for record in checks:
            if not record['healthy'] and fail_start is None:
                fail_start = record['checked_at']
            if record['healthy'] and fail_start is not None:
                incidents.append({'name': site['name'], 'started': fail_start, 'ended': record['checked_at'], 'site_id': site['id']})
                fail_start = None
        if fail_start is not None:
            incidents.append({'name': site['name'], 'started': fail_start, 'ended': None, 'site_id': site['id']})
        outputs.append({**site, 'samples': len(checks), 'uptime': uptime,
                        'avg_ms': avg, 'p95_ms': p95(successful), 'score': score, 'last': last})
    return {'sites': outputs, 'checks': history, 'incidents': sorted(incidents, key=lambda e:e['started'], reverse=True),
            'preferences': settings, 'scanning': RUNNING.locked(), 'generated_at': int(time.time())}


class Handler(BaseHTTPRequestHandler):
    def respond(self, payload, status=200, mime='application/json; charset=utf-8', filename=None):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if filename:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        from urllib.parse import urlparse
        path = urlparse(self.path).path
        if path == '/api/overview':
            return self.respond(state())
        if path == '/api/export.csv':
            s = io.StringIO()
            columns = ['site_id', 'checked_at', 'http_code', 'latency_ms', 'healthy', 'ip', 'tls_days', 'error', 'unusual']
            writer = csv.DictWriter(s, fieldnames=columns, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(state()['checks'])
            return self.respond(s.getvalue().encode('utf-8'), mime='text/csv; charset=utf-8', filename='orbitpulse-history.csv')
        if path == '/api/export.json':
            return self.respond(json.dumps(state(), indent=2).encode('utf-8'), mime='application/json', filename='orbitpulse-report.json')
        static = {'/': ('index.html', 'text/html; charset=utf-8'),
                  '/styles.css': ('styles.css', 'text/css; charset=utf-8'),
                  '/script.js': ('script.js', 'text/javascript; charset=utf-8')}
        if path in static:
            filename, mime = static[path]
            return self.respond((ROOT / filename).read_bytes(), mime=mime)
        return self.respond({'error': 'Not found'}, status=404)

    def do_POST(self):
        try:
            # Only local browser clients should be able to modify local monitoring settings.
            origin = self.headers.get('Origin')
            if origin and origin not in (f'http://{HOST}:{PORT}', f'http://localhost:{PORT}'):
                return self.respond({'error': 'Forbidden origin'}, status=403)
            length = int(self.headers.get('Content-Length', '0'))
            if length > 32768:
                return self.respond({'error': 'Request too large'}, status=413)
            data = json.loads(self.rfile.read(length) or b'{}')
            path = self.path.split('?')[0]
            if path == '/api/scan':
                WAKE.set()
                return self.respond({'ok': True, 'message': 'Scan queued'})
            if path == '/api/site':
                url, _ = public_url(data['url'])
                name = str(data['name']).strip()[:70]
                if not name:
                    raise ValueError('Enter a site name')
                with conn() as db:
                    db.execute('INSERT INTO sites(name,url,created_at) VALUES(?,?,?)', (name, url, int(time.time())))
                WAKE.set()
            elif path == '/api/site/delete':
                with conn() as db:
                    db.execute('DELETE FROM sites WHERE id=?', (int(data['id']),))
            elif path == '/api/site/toggle':
                with conn() as db:
                    db.execute('UPDATE sites SET enabled=1-enabled WHERE id=?', (int(data['id']),))
                WAKE.set()
            elif path == '/api/settings':
                interval = max(30, min(3600, int(data['interval'])))
                slow = max(100, min(30000, int(data['slow_ms'])))
                with conn() as db:
                    db.executemany('UPDATE preferences SET value=? WHERE key=?',
                                   [(interval, 'interval'), (slow, 'slow_ms')])
                WAKE.set()
            else:
                return self.respond({'error': 'No such endpoint'}, status=404)
            return self.respond({'ok': True})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, sqlite3.IntegrityError) as exc:
            return self.respond({'error': str(exc)}, status=400)


def main():
    setup()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    threading.Thread(target=schedule, daemon=True).start()
    print(f'OrbitPulse running: http://{HOST}:{PORT}/', flush=True)
    threading.Timer(1, lambda: webbrowser.open(f'http://{HOST}:{PORT}/')).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nMonitor stopped.')
    finally:
        STOP.set()
        server.server_close()


if __name__ == '__main__':
    main()