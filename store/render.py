"""Play Store ve site görsellerini kaynaklarından üretir.

store/src altındaki HTML/SVG kaynaklar başsız (headless) bir Chromium
tarayıcısında açılıp ekran görüntüsü alınır. Site için ham ekran
görüntülerinin küçültülmüş WebP kopyaları Pillow ile hazırlanır.

Görseller elle çizilmiş değil, kaynaktan üretilir: bir metin ya da fiyat
değişince kaynak düzenlenir ve bu betik yeniden çalıştırılır.

Kullanım (depo kökünden):
    pip install -r store/requirements.txt
    python store/render.py                        # Edge/Chrome/Chromium'u kendisi bulur
    python store/render.py --browser "C:/yol/chrome.exe"
"""

from __future__ import annotations

import argparse
import functools
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

STORE_DIR = Path(__file__).resolve().parent
REPO_ROOT = STORE_DIR.parent
OUT_DIR = STORE_DIR / "out"
SCREENS_DIR = STORE_DIR / "screens"
SITE_IMG_DIR = REPO_ROOT / "site" / "assets" / "img"

#: Yazı tipleri ve görseller yüklenene kadar tanınan sanal süre.
RENDER_BUDGET_MS = 5000
BROWSER_TIMEOUT_S = 120

#: Site, ekranları kendi CSS çerçevesinde gösterir; 2x ekranda 360px genişliğe yeter.
SITE_SCREEN_WIDTH = 720
APPLE_TOUCH_ICON_SIZE = 180

#: Play Console kuralları: ikon 32 bit (alfa kanallı) PNG; öne çıkan grafik ve
#: ekran görüntüleri 24 bit (alfasız) PNG. Tarayıcı her zaman alfalı yazdığı
#: için çıktı bu modlara çevrilir.
WITH_ALPHA = "RGBA"
NO_ALPHA = "RGB"


@dataclass(frozen=True)
class Capture:
    page: str  # depo köküne göre sayfa yolu, gerekirse sorgu dizesiyle
    width: int
    height: int
    output: Path
    mode: str


CAPTURES = (
    Capture("store/src/icon.svg", 512, 512, OUT_DIR / "icon-512.png", WITH_ALPHA),
    Capture("store/src/feature-graphic.html", 1024, 500, OUT_DIR / "feature-graphic.png", NO_ALPHA),
    Capture("store/src/phone.html?screen=search", 1080, 1920, OUT_DIR / "phone-1-search.png", NO_ALPHA),
    Capture("store/src/phone.html?screen=detail", 1080, 1920, OUT_DIR / "phone-2-detail.png", NO_ALPHA),
    Capture("store/src/phone.html?screen=basket", 1080, 1920, OUT_DIR / "phone-3-basket.png", NO_ALPHA),
    Capture("store/src/phone.html?screen=home", 1080, 1920, OUT_DIR / "phone-4-home.png", NO_ALPHA),
    Capture("store/src/feature-graphic.html", 1200, 630, SITE_IMG_DIR / "og.png", NO_ALPHA),
)

SITE_SCREENS = {
    "01-home.png": "screen-home.webp",
    "02-search-muz.png": "screen-search.webp",
    "03-detail-top.png": "screen-detail.webp",
    "04-basket.png": "screen-basket.webp",
}

BROWSER_CANDIDATES = (
    "msedge",
    "chrome",
    "chromium",
    "chromium-browser",
    "google-chrome",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)


def find_browser(explicit: str | None) -> str:
    """Verilen ya da sistemde bulunan ilk Chromium tabanlı tarayıcının yolu."""
    for candidate in (explicit,) if explicit else BROWSER_CANDIDATES:
        resolved = shutil.which(candidate) or (candidate if Path(candidate).is_file() else None)
        if resolved:
            return resolved
    raise SystemExit("Chromium tabanlı bir tarayıcı bulunamadı; yolunu --browser ile verin.")


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - üst sınıfın imzası
        pass


def serve(root: Path) -> ThreadingHTTPServer:
    """Depo kökünü yerel bir adreste sunar.

    Sayfalar file:// ile açılsaydı tarayıcı yazı tiplerini farklı köken
    sayıp engellerdi; görseller yedek yazı tipiyle çizilirdi.
    """
    handler = functools.partial(_QuietHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def capture(browser: str, base_url: str, shot: Capture, profile: Path) -> None:
    shot.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            browser,
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            # Kullanıcının açık tarayıcı profiline dokunmamak için ayrı profil
            f"--user-data-dir={profile}",
            "--force-device-scale-factor=1",
            f"--window-size={shot.width},{shot.height}",
            f"--virtual-time-budget={RENDER_BUDGET_MS}",
            f"--screenshot={shot.output}",
            f"{base_url}/{shot.page}",
        ],
        check=True,
        capture_output=True,
        timeout=BROWSER_TIMEOUT_S,
    )
    with Image.open(shot.output) as rendered:
        if rendered.size != (shot.width, shot.height):
            raise SystemExit(
                f"{shot.output.name}: {rendered.size} çizildi, {shot.width}x{shot.height} bekleniyordu"
            )
        converted = rendered.convert(shot.mode)
    converted.save(shot.output, optimize=True)
    print(f"  {shot.output.relative_to(REPO_ROOT).as_posix()}")


def export_site_images() -> None:
    for source, target in SITE_SCREENS.items():
        with Image.open(SCREENS_DIR / source) as screen:
            height = round(screen.height * SITE_SCREEN_WIDTH / screen.width)
            small = screen.convert(NO_ALPHA).resize((SITE_SCREEN_WIDTH, height), Image.LANCZOS)
        small.save(SITE_IMG_DIR / target, "WEBP", quality=82, method=6)
        print(f"  site/assets/img/{target}")

    with Image.open(OUT_DIR / "icon-512.png") as icon:
        touch = icon.convert(NO_ALPHA).resize((APPLE_TOUCH_ICON_SIZE,) * 2, Image.LANCZOS)
    touch.save(SITE_IMG_DIR / "apple-touch-icon.png", optimize=True)
    print("  site/assets/img/apple-touch-icon.png")


def main() -> None:
    parser = argparse.ArgumentParser(description="Market Rehberim mağaza ve site görsellerini üretir.")
    parser.add_argument("--browser", help="Chromium tabanlı tarayıcının yolu (varsayılan: kendisi arar)")
    browser = find_browser(parser.parse_args().browser)

    server = serve(REPO_ROOT)
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    print(f"tarayıcı: {browser}")
    try:
        with tempfile.TemporaryDirectory() as profile:
            for shot in CAPTURES:
                capture(browser, base_url, shot, Path(profile))
    finally:
        server.shutdown()
    export_site_images()


if __name__ == "__main__":
    main()
