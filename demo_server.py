"""Read-only hosted demonstration of OrbitPulse.

Run with python demo_server.py. No visitor-controlled monitoring targets or
settings are accepted. Local server.py remains the full interactive version.
"""
import os
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer

import server as monitor


class DemoHandler(monitor.Handler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/healthz':
            return self.respond({'status': 'ok'})
        if path == '/':
            html = (monitor.ROOT / 'index.html').read_text(encoding='utf-8')
            html = html.replace('LOCAL AGENT ONLINE', 'HOSTED DEMO')
            html = html.replace('No cloud account required', 'Read-only public dashboard')
            html = html.replace('WORKSPACE / LIVE OPERATIONS', 'PUBLIC DEMO / LIVE MONITORING')
            html = html.replace('Your websites, one clear picture.', 'Live observations from the demo server. Website controls are available in the local version.')
            html = html.replace('↻ Run check', 'Automatic checks')
            html = html.replace('id="scanBtn"', 'id="scanBtn" disabled')
            html = html.replace('Add, filter, pause or remove individual websites.', 'Search and filter the fixed demonstration website list.')
            html = html.replace('Choose how frequently OrbitPulse checks and when to flag slowness.', 'The hosted demo checks every five minutes while running. These settings are read-only.')
            html = html.replace('id="interval" type=', 'id="interval" disabled type=')
            html = html.replace('id="slow" type=', 'id="slow" disabled type=')
            html = html.replace('<button class="primary">Save preferences</button>', '')
            html = html.replace('A local-first educational monitoring application', 'Read-only hosted educational demonstration')
            html = html.replace('</head>', '<style>#addForm,.tools,th:last-child{display:none!important}button:disabled{opacity:.65;cursor:default}</style></head>')
            return self.respond(html.encode('utf-8'), mime='text/html; charset=utf-8')
        return super().do_GET()

    def do_POST(self):
        return self.respond({'error': 'Public demo is read-only. Run the local version to change settings or targets.'}, status=403)


def main():
    # A fresh isolated database prevents local custom targets and history from
    # being exposed. The public demo never accepts visitor-supplied URLs.
    with tempfile.TemporaryDirectory(prefix='orbitpulse-demo-') as directory:
        monitor.DB_PATH = Path(directory) / 'demo.sqlite3'
        monitor.setup()
        port = int(os.environ.get('PORT', '8772'))
        host = os.environ.get('DEMO_HOST', '127.0.0.1')
        httpd = ThreadingHTTPServer((host, port), DemoHandler)
        worker = threading.Thread(target=monitor.schedule, daemon=True)
        worker.start()
        print(f'OrbitPulse read-only demo listening on {host}:{port}', flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            monitor.STOP.set()
            monitor.WAKE.set()
            httpd.server_close()


if __name__ == '__main__':
    main()
