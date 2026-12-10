"""Tanıtım sitesini derler: statik dosyaları kopyalar, gizlilik sayfasını PRIVACY.md'den üretir.

Gizlilik politikasının tek kaynağı depo kökündeki PRIVACY.md'dir. Sayfa elle
kopyalansaydı iki metin zamanla ayrışır, Play Console'a verilen adres de
uygulamanın gerçek davranışını anlatmayı bırakırdı. Bu yüzden sayfa her
yayında yeniden üretilir ve depoya üretilmiş hâli girmez.

Kullanım:
    pip install -r site/requirements.txt
    python site/build.py                 # _site/ klasörüne derler
    python -m http.server -d _site 8000  # önizleme: http://localhost:8000
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from string import Template

import markdown

SITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SITE_DIR.parent
PRIVACY_SOURCE = REPO_ROOT / "PRIVACY.md"
PRIVACY_TEMPLATE = SITE_DIR / "templates" / "gizlilik.html"
PRIVACY_PAGE = "gizlilik.html"
DEFAULT_OUTPUT = REPO_ROOT / "_site"

#: Derlemeye yarayan ama yayımlanmaması gereken dosyalar.
BUILD_ONLY = frozenset({"build.py", "test_build.py", "requirements.txt", "templates", "__pycache__"})


def render_privacy(source: Path, template: Path) -> str:
    """PRIVACY.md'yi HTML'e çevirip sayfa şablonuna yerleştirir."""
    body = markdown.markdown(source.read_text(encoding="utf-8"), output_format="html")
    # substitute (safe_substitute değil): şablondaki yer tutucu silinirse
    # sessizce boş sayfa üretmek yerine derleme hata verir.
    return Template(template.read_text(encoding="utf-8")).substitute(content=body)


def _ensure_safe_output(output: Path) -> None:
    """Çıktı klasörü silinip yeniden kurulacağı için depoyu silmeye izin verme."""
    resolved = output.resolve()
    if resolved in (REPO_ROOT, SITE_DIR) or REPO_ROOT.is_relative_to(resolved):
        raise SystemExit(f"güvensiz çıktı klasörü: {resolved}")


def build(output: Path) -> Path:
    """Siteyi `output` klasörüne derler ve klasörü döndürür."""
    _ensure_safe_output(output)
    if output.exists():
        shutil.rmtree(output)
    shutil.copytree(
        SITE_DIR,
        output,
        ignore=lambda _directory, names: [name for name in names if name in BUILD_ONLY],
    )
    page = render_privacy(PRIVACY_SOURCE, PRIVACY_TEMPLATE)
    (output / PRIVACY_PAGE).write_text(page, encoding="utf-8")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Market Rehberim tanıtım sitesini derler.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT, help="çıktı klasörü (varsayılan: _site)")
    output = build(parser.parse_args().out)
    print(f"site derlendi: {output}")


if __name__ == "__main__":
    main()
