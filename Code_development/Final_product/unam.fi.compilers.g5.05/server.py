"""
Servidor HTTP local del Intérprete usando únicamente `http.server` nativo.
Atiende archivos estáticos de `web/` por GET y peticiones JSON en POST /api/ejecutar,
devolviendo el diccionario completo de análisis y ejecución en formato JSON UTF-8.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, 'web')
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.interpreter import ejecutar_codigo


TIPOS_MIME = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8',
    '.json': 'application/json; charset=utf-8'
}


class InterpreterRequestHandler(BaseHTTPRequestHandler):
    """Atiende los recursos web estáticos y el endpoint de ejecución."""

    def _enviar_json(self, codigo_http, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode('utf-8')
        self.send_response(codigo_http)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _servir_archivo_estatico(self, ruta_url):
        ruta_relativa = 'index.html' if ruta_url == '/' else ruta_url.lstrip('/')
        ruta_archivo = os.path.abspath(os.path.join(WEB_DIR, ruta_relativa))

        # Evita acceso fuera de la carpeta web/
        if not ruta_archivo.startswith(os.path.abspath(WEB_DIR) + os.sep):
            self.send_error(403, 'Acceso denegado')
            return

        if not os.path.isfile(ruta_archivo):
            self.send_error(404, 'Archivo no encontrado')
            return

        _, extension = os.path.splitext(ruta_archivo)
        tipo_mime = TIPOS_MIME.get(extension.lower(), 'application/octet-stream')

        with open(ruta_archivo, 'rb') as archivo:
            contenido = archivo.read()

        self.send_response(200)
        self.send_header('Content-Type', tipo_mime)
        self.send_header('Content-Length', str(len(contenido)))
        self.end_headers()
        self.wfile.write(contenido)

    def do_GET(self):
        self._servir_archivo_estatico(urlparse(self.path).path)

    def do_POST(self):
        if urlparse(self.path).path != '/api/ejecutar':
            self._enviar_json(404, {'error': 'Ruta API no encontrada.'})
            return

        longitud = int(self.headers.get('Content-Length', 0))
        if longitud <= 0:
            self._enviar_json(400, {'error': 'El cuerpo de la petición está vacío.'})
            return

        try:
            cuerpo_raw = self.rfile.read(longitud).decode('utf-8')
            datos = json.loads(cuerpo_raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._enviar_json(400, {'error': 'JSON inválido en la petición.'})
            return

        codigo = datos.get('codigo', '')
        if not isinstance(codigo, str):
            self._enviar_json(400, {'error': "El campo 'codigo' debe ser una cadena de texto."})
            return

        self._enviar_json(200, ejecutar_codigo(codigo))

    def log_message(self, format, *args):
        print(f"[Server] {self.address_string()} - {format % args}")


def iniciar_servidor(host='localhost', puerto=8000):
    servidor = ThreadingHTTPServer((host, puerto), InterpreterRequestHandler)
    print("Intérprete – Proyecto Final de Compiladores (UNAM FI · Grupo 5 · Equipo 05)")
    print(f"Servidor HTTP activo en http://{host}:{puerto}")
    print("Presiona Ctrl+C para detener el servidor.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido por el usuario.")
    finally:
        servidor.server_close()


if __name__ == '__main__':
    iniciar_servidor()
