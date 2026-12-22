"""Arma la página para publicar: copia app/ a sitio/ y suma los últimos datos de salida/ en sitio/datos/.

    python src/build_site.py                  # sitio/ para GitHub Pages, Cloudflare Pages, etc.
    python src/build_site.py --vista-previa   # mete los datos dentro de la página (para verla sin servidor)
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP, SALIDA, SITIO = ROOT / "app", ROOT / "salida", ROOT / "sitio"


def main(vista_previa=False):
    if SITIO.exists():
        shutil.rmtree(SITIO)
    shutil.copytree(APP, SITIO)
    # la versión del service worker cambia sólo cuando cambia la app, así se actualiza sola en el teléfono
    h = hashlib.sha1()
    for f in sorted(APP.rglob("*")):
        if f.is_file():
            h.update(f.read_bytes())
    sw = SITIO / "sw.js"
    sw.write_text(sw.read_text().replace("__VERSION__", h.hexdigest()[:10]))
    datos = SITIO / "datos"
    datos.mkdir()
    for nombre in ["pronostico", "lluvia_ahora"]:
        shutil.copy(SALIDA / f"{nombre}.json", datos / f"{nombre}.json")
    if vista_previa:
        emb = {n: json.loads((SALIDA / f"{n}.json").read_text()) for n in ["pronostico", "lluvia_ahora"]}
        (SITIO / "datos-embebidos.js").write_text("window.DATOS_EMBEBIDOS=" + json.dumps(emb, ensure_ascii=False) + ";\n")
        idx = SITIO / "index.html"
        idx.write_text(idx.read_text().replace('<script src="app.js">', '<script src="datos-embebidos.js"></script>\n<script src="app.js">'))
    (SITIO / ".nojekyll").write_text("")
    print(f"Listo: {SITIO}")


if __name__ == "__main__":
    main("--vista-previa" in sys.argv)
