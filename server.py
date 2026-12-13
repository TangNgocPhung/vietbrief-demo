"""Demo server: standard library only; optional PyTorch inference adapter and CORS."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
import os
import socket

from inference import DemoError, ModelService
from model_bootstrap import ModelBootstrap

ROOT = Path(__file__).resolve().parent
service = ModelService()


def parse_allowed_origins(raw: str) -> tuple[str, ...]:
    origins = []
    for item in raw.split(','):
        cleaned = item.strip().rstrip('/')
        if cleaned:
            origins.append(cleaned)
    return tuple(origins)


def resolve_cors_origin(origin: str | None, host: str | None, allowed_origins: tuple[str, ...]) -> tuple[bool, str | None]:
    """Return (request_allowed, access_control_allow_origin_header)."""
    if not origin:
        return True, None
    parsed = urlsplit(origin)
    if host and parsed.netloc == host:
        return True, None
    normalized = origin.rstrip('/')
    if '*' in allowed_origins:
        return True, '*'
    if normalized in allowed_origins:
        return True, normalized
    return False, None


class DemoHTTPServer(ThreadingHTTPServer):
    # Windows otherwise permits stale demo processes to share the same port.
    allow_reuse_address = os.name != 'nt'

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Handler(SimpleHTTPRequestHandler):
    allowed_origins = parse_allowed_origins(os.environ.get('CORS_ALLOW_ORIGINS', ''))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'dist'), **kwargs)

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'same-origin')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def _cors_header(self) -> tuple[bool, str | None]:
        return resolve_cors_origin(self.headers.get('Origin'), self.headers.get('Host'), self.allowed_origins)

    def json_response(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        _, acao = self._cors_header()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        if acao:
            self.send_header('Access-Control-Allow-Origin', acao)
            self.send_header('Vary', 'Origin')
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # "Stop waiting" only closes the browser request; inference still finishes.
            pass

    def do_OPTIONS(self):
        if not urlsplit(self.path).path.startswith('/api/'):
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        allowed, acao = self._cors_header()
        if not allowed:
            self.json_response({'error': 'Yêu cầu khác nguồn không được hỗ trợ.'}, 403)
            return
        self.send_response(204)
        if acao:
            self.send_header('Access-Control-Allow-Origin', acao)
            self.send_header('Vary', 'Origin')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Max-Age', '86400')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        if urlsplit(self.path).path == '/api/status':
            self.json_response(service.status())
        elif urlsplit(self.path).path.startswith('/api/'):
            self.json_response({'error': 'Không tìm thấy API.'}, 404)
        else:
            super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != '/api/summarize':
            return self.json_response({'error': 'Không tìm thấy API.'}, 404)
        allowed, _ = self._cors_header()
        if not allowed:
            return self.json_response({'error': 'Yêu cầu khác nguồn không được hỗ trợ.'}, 403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length <= 0 or length > 2_500_000:
                raise DemoError('Kích thước yêu cầu không hợp lệ.', 413)
            data = json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(data, dict):
                raise DemoError('Nội dung yêu cầu cần là một đối tượng JSON.')
            result = service.summarize(data.get('text'), data.get('model', 'mt5'))
            self.json_response(result)
        except (ValueError, UnicodeDecodeError):
            self.json_response({'error': 'JSON không hợp lệ.'}, 400)
        except DemoError as exc:
            self.json_response({'error': str(exc)}, exc.status)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='VietBrief demo server')
    parser.add_argument('--host', default=os.environ.get('HOST', '127.0.0.1'))
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8765')))
    args = parser.parse_args()
    bootstrap = ModelBootstrap(service)
    service.bootstrap = bootstrap
    bootstrap.start()
    server = DemoHTTPServer((args.host, args.port), Handler)
    print(f'VietBrief: http://{args.host}:{args.port}', flush=True)
    if Handler.allowed_origins:
        print(f'CORS allowed origins: {", ".join(Handler.allowed_origins)}', flush=True)
    if bootstrap.configured_sources():
        print(f'Remote checkpoint sources: {", ".join(kind for kind, _ in bootstrap.configured_sources())}', flush=True)
    else:
        print('Ctrl+C to stop. Configure models.json to connect evaluated best/ checkpoints.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
