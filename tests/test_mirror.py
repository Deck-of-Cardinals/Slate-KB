import io
import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfWriter

from crawler import crawl
from crawler.freshness import check


class Origin(BaseHTTPRequestHandler):
    attempts = 0

    def do_GET(self):
        if self.path == "/retry":
            Origin.attempts += 1
        status = 503 if self.path == "/error" or (self.path == "/retry" and Origin.attempts < 3) else 200
        self.send_response(status)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        body = "<main>" + "Admissions information. " * 30 + "</main>"
        if self.path == "/dynamic":
            body = ("<nav>" + "navigation " * 60 + "</nav><main>Loading</main><script>"
                    "setTimeout(()=>document.querySelector('main').textContent="
                    "'Degree information. '.repeat(30), 700)</script>")
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


class FetchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Origin)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_delayed_content_and_browser_error(self):
        f = crawl.Fetcher({})
        self.addCleanup(f.close)
        self.assertEqual(f.get(self.base + "/dynamic")[-1], "playwright")
        with self.assertRaisesRegex(RuntimeError, "503"):
            f.browser_html(self.base + "/error")

    def test_transient_http_retries(self):
        Origin.attempts = 0
        f = crawl.Fetcher({"browser_fallback": False})
        self.addCleanup(f.close)
        self.assertEqual(f.get(self.base + "/retry")[3], 200)
        self.assertEqual(Origin.attempts, 3)
        with self.assertRaisesRegex(RuntimeError, "503"):
            f.get(self.base + "/error")

    def test_empty_pdf(self):
        pdf = PdfWriter()
        pdf.add_blank_page(width=100, height=100)
        data = io.BytesIO()
        pdf.write(data)
        with self.assertRaisesRegex(ValueError, "no extractable text"):
            crawl.pdf_to_html(data.getvalue(), "https://example.org/file.pdf")


class MirrorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.output = root / "mirror"
        self.config = root / "config.json"
        self.sources = root / "sources.txt"
        self.urls = [f"https://origin.edu/page-{i}" for i in range(12)]
        self.sources.write_text("\n".join(self.urls))
        self.settings = {"rate_limit_seconds": 0, "site_base_url": "https://mirror.edu/"}
        self.clock = "2026-11-17T12:00:00Z"

    def response(self, url):
        return url, "<main>" + "Useful source text. " * 30 + "</main>", "html", 200, "mock"

    def refresh(self, fetch=None):
        self.config.write_text(json.dumps(self.settings))
        args = ["crawl", "--output", str(self.output), "--config", str(self.config),
                "--sources", str(self.sources)]
        with patch.object(sys, "argv", args), patch.object(crawl.Fetcher, "get", side_effect=fetch or self.response), \
                patch.object(crawl, "utc_now", return_value=self.clock):
            return crawl.main()

    def manifest(self):
        return crawl.load_existing_manifest(self.output)

    def test_redirect_recovery_and_unchanged_bytes(self):
        alias = self.urls[0]
        target = "https://origin.edu/New-Page"
        self.assertEqual(self.refresh(lambda u: self.response(target if u == alias else u)), 0)
        path = self.output / crawl.safe_output_path(target)
        initial = path.stat().st_mtime_ns
        original = path.read_bytes()
        self.clock = "2026-11-18T12:00:00Z"
        def failure(u):
            if u == alias:
                raise RuntimeError("timeout")
            return self.response(u)
        other = self.output / crawl.safe_output_path(self.urls[1])
        unchanged = other.stat().st_mtime_ns
        self.assertEqual(self.refresh(failure), 0)
        row = next(r for r in self.manifest()["results"] if r["url"] == target)
        self.assertEqual(row["status"], "stale")
        self.assertNotEqual(row["fetched_at"], row["attempted_at"])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(path.stat().st_mtime_ns, initial)
        self.assertEqual(other.stat().st_mtime_ns, unchanged)

    def test_redirect_refreshes_both_published_paths(self):
        self.assertEqual(self.refresh(), 0)
        alias, target = self.urls[:2]
        def redirect(u):
            final = target if u == alias else u
            return self.response(final)
        self.clock = "2026-11-18T12:00:00Z"
        self.assertEqual(self.refresh(redirect), 0)
        rows = {row["url"]: row for row in self.manifest()["results"]}
        self.assertEqual(rows[alias]["status"], "ok")
        self.assertEqual(rows[alias]["output_path"], crawl.safe_output_path(alias))
        self.assertIn(target, rows[alias]["note"])
        self.assertIn(target, (self.output / rows[alias]["output_path"]).read_text())
        self.assertEqual(rows[target]["status"], "ok")

    def test_limits_and_failed_runs_leave_baseline(self):
        self.assertEqual(self.refresh(), 0)
        before = self.manifest()
        self.settings["max_total_pages"] = 1
        self.assertEqual(self.refresh(), 2)
        self.settings.pop("max_total_pages")
        self.assertEqual(self.refresh(lambda u: (u, "lots " * 100, "html", 500, "playwright")), 2)
        self.assertEqual(self.manifest(), before)

    def test_wildcard_limit(self):
        self.sources.write_text("https://origin.edu/*")
        self.settings["max_pages_per_wildcard"] = 0
        def links(u):
            return u, '<a href="/extra">Read more</a>' + "content " * 50, "html", 200, "test"
        self.assertEqual(self.refresh(links), 2)
        self.assertFalse(self.output.exists())

    def test_undiscovered_page_and_collisions(self):
        self.urls[:2] = ["https://origin.edu/a+b", "https://origin.edu/a-b"]
        self.sources.write_text("\n".join(self.urls))
        self.assertEqual(self.refresh(), 0)
        paths = {r["url"]: r["output_path"] for r in self.manifest()["results"]}
        self.assertEqual(len(set(paths.values())), len(self.urls))
        self.sources.write_text("\n".join(reversed(self.urls[1:])))
        self.assertEqual(self.refresh(), 0)
        self.assertEqual(paths, {r["url"]: r["output_path"] for r in self.manifest()["results"]})
        (self.output / "sitemap.xml").write_text("<urlset/>")
        with self.assertRaisesRegex(ValueError, "Sitemap"):
            crawl.validate_snapshot(self.output, self.manifest(), self.settings["site_base_url"])

    def test_freshness(self):
        with self.assertRaisesRegex(ValueError, "nine-day"):
            check({"generated_at": "2026-01-01T00:00:00Z"}, datetime(2026, 2, 1, tzinfo=timezone.utc))
