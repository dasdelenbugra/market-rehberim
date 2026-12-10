"""site/build.py testleri.

Çalıştırma (depo kökünden):
    python -m unittest discover -s site
"""

from __future__ import annotations

import html
import re
import tempfile
import unittest
from pathlib import Path

import build

#: Sayfadaki yerel bağlantılar: şema (http:, mailto:) ve yalnız çapa (#...) hariç.
LOCAL_REF = re.compile(r'(?:href|src)="([^"#:]+?)(?:#[^"]*)?"')
#: Stil dosyalarındaki url(...) yolları (yazı tipleri).
CSS_URL = re.compile(r'url\("([^"]+)"\)')
PAGES = ("index.html", build.PRIVACY_PAGE)


class RenderPrivacyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.page = build.render_privacy(build.PRIVACY_SOURCE, build.PRIVACY_TEMPLATE)

    def test_every_heading_of_the_policy_reaches_the_page(self) -> None:
        source = build.PRIVACY_SOURCE.read_text(encoding="utf-8")
        headings = re.findall(r"^#{1,2} (.+)$", source, flags=re.MULTILINE)

        self.assertGreater(len(headings), 3)
        for heading in headings:
            self.assertIn(html.escape(heading, quote=False), self.page)

    def test_markdown_is_fully_rendered(self) -> None:
        self.assertNotIn("**", self.page)
        self.assertNotIn("](", self.page)

    def test_template_placeholder_is_filled(self) -> None:
        self.assertNotIn("$content", self.page)


class BuildTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.output = build.build(Path(self._tmp.name) / "_site")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_publishes_both_pages(self) -> None:
        for page in PAGES:
            self.assertTrue((self.output / page).is_file(), page)

    def test_build_only_files_stay_out_of_the_site(self) -> None:
        for name in build.BUILD_ONLY:
            self.assertFalse((self.output / name).exists(), name)

    def test_every_local_link_points_to_a_published_file(self) -> None:
        # Kırık görsel ya da stil yolu tarayıcıda sessizce kaybolur; burada yakalanır.
        for page in PAGES:
            text = (self.output / page).read_text(encoding="utf-8")
            for ref in LOCAL_REF.findall(text):
                if ref == "./":
                    continue
                with self.subTest(page=page, ref=ref):
                    self.assertTrue((self.output / ref).is_file())

    def test_every_stylesheet_url_points_to_a_published_file(self) -> None:
        # Yanlış font yolu hata vermez; sayfa sessizce yedek yazı tipine düşer.
        for stylesheet in (self.output / "assets" / "css").glob("*.css"):
            for ref in CSS_URL.findall(stylesheet.read_text(encoding="utf-8")):
                with self.subTest(stylesheet=stylesheet.name, ref=ref):
                    self.assertTrue((stylesheet.parent / ref).resolve().is_file())


class OutputGuardTest(unittest.TestCase):
    def test_refuses_to_wipe_the_repository(self) -> None:
        for unsafe in (build.REPO_ROOT, build.SITE_DIR, build.REPO_ROOT.parent):
            with self.subTest(output=unsafe), self.assertRaises(SystemExit):
                build.build(unsafe)


if __name__ == "__main__":
    unittest.main()
