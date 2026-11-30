import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_feed as g  # noqa: E402

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)
SRC = {"id": "deepseek-github", "name": "DeepSeek GitHub (new repos)", "type": "github_org"}


class GithubOrg(unittest.TestCase):
    def test_only_new_non_fork_repos_inside_window(self):
        rows = [
            {"full_name": "deepseek-ai/New", "html_url": "https://github.com/deepseek-ai/New",
             "description": "fresh", "created_at": "2026-11-29T08:00:00Z"},
            {"full_name": "deepseek-ai/Fork", "html_url": "u", "fork": True,
             "created_at": "2026-11-29T08:00:00Z"},
            {"full_name": "deepseek-ai/Old", "html_url": "u", "created_at": "2026-10-01T00:00:00Z"},
        ]
        out = g.blog_items_from_github_org(json.dumps(rows), SRC, NOW - timedelta(hours=48), 5)
        self.assertEqual([a["title"] for a in out], ["New repo deepseek-ai/New: fresh"])
        self.assertEqual(out[0]["source"], "deepseek-github")

    def test_error_payload_raises(self):
        with self.assertRaises(ValueError):
            g.blog_items_from_github_org('{"message": "API rate limit exceeded"}', SRC, NOW, 5)


class SitemapIndexPage(unittest.TestCase):
    def test_section_index_page_is_skipped(self):
        xml = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               '<url><loc>https://x.com/en/news/</loc><lastmod>2026-11-29</lastmod></url>'
               '<url><loc>https://x.com/en/news/v5/</loc><lastmod>2026-11-29</lastmod></url></urlset>')
        src = {"id": "x", "include_prefixes": ["https://x.com/en/news/"]}
        with mock.patch.object(g, "blog_page_meta", return_value=("T", "d", NOW)) as meta:
            out = g.blog_items_from_sitemap(xml, src, NOW - timedelta(hours=48), 5)
        self.assertEqual([a["url"] for a in out], ["https://x.com/en/news/v5/"])
        meta.assert_called_once()


if __name__ == "__main__":
    unittest.main()
