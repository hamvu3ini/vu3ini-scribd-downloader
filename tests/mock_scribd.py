"""A small HTTPS server that imitates Scribd's embed viewer, for offline end-to-end tests.

Chrome is pointed at it with --host-resolver-rules, so the real engine code runs
unchanged against https://www.scribd.com/embeds/<id>/content.
  id ending in 404  -> "Document Not Found" page
  any other id      -> (id % 10 or 3) pages of text and an image
"""

import base64
import http.server
import io
import ssl
import struct
import sys
import threading
import zlib


def _png(w=40, h=20, rgb=(31, 104, 170)):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


PNG = _png()
PAGE_TMPL = """<!doctype html><html><head><meta charset="utf-8"><title>Mock Scribd</title>
<style>body{margin:0;background:#eee}.outer_page{position:relative;width:612px;height:792px;
margin:10px auto;background:#fff}.newpage{position:absolute;inset:0}.text_layer{position:absolute;inset:0;z-index:2}
.text_layer span{position:absolute;font-family:Arial;font-size:14px;white-space:pre}
.toolbar_top,.toolbar_bottom{height:30px;background:#333}</style></head><body>
<div class="toolbar_top">toolbar</div><div class="document_scroller">%PAGES%</div><div class="toolbar_bottom"></div>
<script>
const N = %N%;
const pages = {};
for (let i = 1; i <= N; i++) {
  pages[i] = {
    innerPageElem: null, loadHasStarted: false, _imagesTurnedOn: false,
    load() { this.loadHasStarted = true; setTimeout(() => {
      const outer = document.getElementById('outer_page_' + i);
      const inner = document.createElement('div'); inner.className = 'newpage';
      inner.innerHTML = '<div class="text_layer">' +
        '<span style="left:72px;top:72px;font-size:20px;font-weight:bold">Mock document page ' + i + '</span>' +
        '<span style="left:72px;top:120px">This is a test line for VU3INI. অসম গান test.</span>' +
        '<span style="left:72px;top:140px">Second line on page ' + i + ' &amp; symbols.</span></div>' +
        '<div class="image_layer" style="position:absolute;z-index:3"><img src="/img/blue.png" ' +
        'style="position:absolute;left:72px;top:200px;width:120px;height:60px"></div>';
      outer.appendChild(inner); this.innerPageElem = inner; }, 30); },
    display() {}, turnOnImages() { this._imagesTurnedOn = true; },
    remove() { if (this.innerPageElem) { this.innerPageElem.remove(); this.innerPageElem = null; this.loadHasStarted = false; } }
  };
}
window.docManager = { pages };
</script></body></html>"""
NOT_FOUND = "<!doctype html><html><head><title>Document Not Found | Scribd</title></head><body><h1>Document Not Found</h1></body></html>"


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/img/"):
            return self._send(200, PNG, "image/png")
        parts = path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] == "embeds" and parts[1].isdigit():
            doc = parts[1]
            if doc.endswith("404"):
                return self._send(404, NOT_FOUND.encode(), "text/html; charset=utf-8")
            n = int(doc) - 900000 if int(doc) > 900000 else (int(doc) % 10 or 3)
            pages = "".join(f'<div class="outer_page" id="outer_page_{i}"></div>' for i in range(1, n + 1))
            html = PAGE_TMPL.replace("%PAGES%", pages).replace("%N%", str(n))
            return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
        self._send(404, b"not found", "text/plain")


def serve(port, certfile, keyfile):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile, keyfile)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


if __name__ == "__main__":
    s = serve(int(sys.argv[1]), sys.argv[2], sys.argv[3])
    print("serving", flush=True)
    threading.Event().wait()
