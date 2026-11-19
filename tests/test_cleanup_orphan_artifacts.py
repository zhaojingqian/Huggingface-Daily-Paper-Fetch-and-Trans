import json
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from paperhub.publication_lock import (
    PublicationBusyError,
    PublicationLock,
    catalog_lock_path,
    paper_lock_path,
)
from scripts import cleanup_orphan_artifacts as cleanup


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "cleanup_orphan_artifacts.py"


class CleanupOrphanArtifactsTest(unittest.TestCase):
    def test_calendar_month_boundary_and_unknown_day(self):
        self.assertEqual(cleanup.retention_cutoff(dt.date(2026, 5, 31)), dt.date(2026, 2, 28))
        self.assertEqual(cleanup.paper_date_upper_bound('2608.00001', {}), dt.date(2026, 8, 31))
        self.assertEqual(cleanup.paper_date_upper_bound('2512.00001', {'submitted': '20 Dec 2025'}), dt.date(2025, 12, 20))
        self.assertIsNone(cleanup.paper_date_upper_bound('2699.00001', {}))

    def test_pdf_retention_preserves_collections_metadata_and_boundary(self):
        self.now = dt.datetime(2026, 11, 19).timestamp()
        ids = ['2601.00001', '2601.00002', '2601.00003', '2608.00004', '2601.00005']
        index = self._write_index(ids)
        self._write_index([ids[2]], mode='manual')
        (self.root / 'data/bookmarks.json').write_text(json.dumps({'lists': {'a': {'papers': [{'arxiv_id': ids[1]}]}}}))
        (self.root / 'data/manual/jobs.json').write_text(json.dumps({ids[4]: {'status': 'done'}}))
        for aid in ids:
            self._artifact(f'data/papers/{aid}_zh.pdf')
            submitted = '2026-08-19' if aid == ids[3] else '2026-01-01'
            self._artifact(f'data/papers/{aid}.json', content=json.dumps({'submitted': submitted, 'pdf_status': 'ok', 'title': 'kept'}).encode())
        tex = self._artifact(f'data/tex_backup/{ids[0]}_merge_translate_zh.tex')
        preview = cleanup.cleanup_orphan_artifacts(self.root, pdf_retention=True, now=self.now, grace_seconds=0)
        self.assertEqual(preview['would_remove']['pdf'], 1)
        result = cleanup.cleanup_orphan_artifacts(self.root, pdf_retention=True, now=self.now, grace_seconds=0, dry_run=False)
        self.assertEqual(result['removed']['pdf'], 1)
        self.assertFalse((self.root / f'data/papers/{ids[0]}_zh.pdf').exists())
        self.assertTrue(tex.exists())
        store = json.loads((self.root / f'data/papers/{ids[0]}.json').read_text())
        self.assertEqual(store['pdf_status'], 'expired')
        self.assertEqual(store['title'], 'kept')
        self.assertEqual(json.loads(index.read_text())['papers'][0]['pdf_status'], 'expired')
        self.assertEqual(cleanup.cleanup_orphan_artifacts(self.root, pdf_retention=True, now=self.now, grace_seconds=0)['would_remove']['pdf'], 0)

    def test_retention_missing_protection_data_fails_closed(self):
        pdf = self._artifact('data/papers/2601.00001_zh.pdf')
        with self.assertRaises(cleanup.CleanupSafetyError):
            cleanup.cleanup_orphan_artifacts(self.root, pdf_retention=True, now=self.now, dry_run=False)
        self.assertTrue(pdf.exists())

    def test_orphan_cleanup_keeps_bookmarks_and_can_exclude_pdfs(self):
        pdf = self._artifact('data/papers/2601.00001_zh.pdf')
        bookmark_file = self.root / 'data/bookmarks.json'
        bookmark_file.write_text(json.dumps({'lists': {'a': {'papers': [{'arxiv_id': '2601.00001'}]}}}))
        result = cleanup.cleanup_orphan_artifacts(self.root, now=self.now, dry_run=False)
        self.assertEqual(result['removed']['pdf'], 0)
        bookmark_file.write_text('{"lists": {}}')
        result = cleanup.cleanup_orphan_artifacts(self.root, now=self.now, dry_run=False, skip_pdf=True)
        self.assertEqual(result['removed']['pdf'], 0)
        self.assertTrue(pdf.exists())

    def test_malformed_bookmarks_block_deletion(self):
        pdf = self._artifact('data/papers/2601.00001_zh.pdf')
        (self.root / 'data/bookmarks.json').write_text('{"lists": []}')
        with self.assertRaises(cleanup.CleanupSafetyError):
            cleanup.cleanup_orphan_artifacts(self.root, now=self.now, dry_run=False)
        self.assertTrue(pdf.exists())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.now = 10_000_000.0
        self.grace = 3 * 24 * 60 * 60
        for directory in (
            self.root / "data" / "papers",
            self.root / "data" / "tex_backup_failed",
            self.root / "logs" / "pdf_errors",
        ):
            directory.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def _write_index(self, arxiv_ids, mode="daily", key="2026-07-27"):
        path = self.root / "data" / mode / key / "index.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "papers": [
                        {"arxiv_id": arxiv_id, "rank": position}
                        for position, arxiv_id in enumerate(arxiv_ids, 1)
                    ]
                }
            ),
            encoding="utf-8",
        )
        return path

    def _artifact(self, relative_path, *, old=True, content=b"artifact"):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        age = self.grace + 10 if old else 10
        os.utime(path, (self.now - age, self.now - age))
        return path

    def _all_orphan_artifacts(self, arxiv_id="2607.00002", old=True):
        return [
            self._artifact(
                f"data/papers/{arxiv_id}_zh.pdf",
                old=old,
                content=b"%PDF-1.7\n%%EOF\n",
            ),
            self._artifact(
                f"logs/pdf_errors/{arxiv_id}.json",
                old=old,
            ),
            self._artifact(
                f"logs/pdf_errors/{arxiv_id}.log",
                old=old,
            ),
            self._artifact(
                f"data/tex_backup_failed/"
                f"{arxiv_id}_merge_translate_zh.tex",
                old=old,
            ),
        ]

    def test_dry_run_uses_real_paths_without_deleting(self):
        referenced = self._artifact("data/papers/2607.00001_zh.pdf")
        orphan_paths = self._all_orphan_artifacts()
        recent = self._artifact(
            "data/papers/2607.00003_zh.pdf",
            old=False,
        )
        unrelated = self._artifact("data/papers/README.txt")
        self._write_index(["2607.00001"])

        result = cleanup.cleanup_orphan_artifacts(
            self.root,
            grace_seconds=self.grace,
            dry_run=True,
            now=self.now,
            lock_timeout=0,
        )

        self.assertEqual(
            result["would_remove"],
            {"pdf": 1, "sidecar": 2, "failed_tex": 1},
        )
        self.assertEqual(result["removed"], {
            "pdf": 0,
            "sidecar": 0,
            "failed_tex": 0,
        })
        self.assertEqual(result["kept_referenced"]["pdf"], 1)
        self.assertEqual(result["kept_recent"]["pdf"], 1)
        for path in [referenced, recent, unrelated, *orphan_paths]:
            self.assertTrue(path.exists(), path)

    def test_apply_cli_deletes_only_aged_orphan_artifact_paths(self):
        orphan_paths = self._all_orphan_artifacts()
        referenced = self._artifact("data/papers/2607.00001_zh.pdf")
        recent = self._artifact(
            "logs/pdf_errors/2607.00003.json",
            old=False,
        )
        os.utime(recent, None)
        self._write_index(["2607.00001"])

        result = subprocess.run(
            [
                sys.executable,
                str(HELPER),
                "--root",
                str(self.root),
                "--grace-days",
                "3",
                "--apply",
                "--json",
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(
            payload["removed"],
            {"pdf": 1, "sidecar": 2, "failed_tex": 1},
        )
        for path in orphan_paths:
            self.assertFalse(path.exists(), path)
        self.assertTrue(referenced.exists())
        self.assertTrue(recent.exists())

    def test_locked_rescan_preserves_candidate_published_after_discovery(self):
        orphan = self._artifact("data/papers/2607.00004_zh.pdf")
        original_discover = cleanup._discover_artifacts

        def discover_then_publish(root, **kwargs):
            candidates = original_discover(root, **kwargs)
            self._write_index(["2607.00004"])
            return candidates

        with mock.patch.object(
            cleanup,
            "_discover_artifacts",
            side_effect=discover_then_publish,
        ):
            result = cleanup.cleanup_orphan_artifacts(
                self.root,
                grace_seconds=self.grace,
                dry_run=False,
                now=self.now,
                lock_timeout=0,
            )

        self.assertTrue(orphan.exists())
        self.assertEqual(result["kept_referenced"]["pdf"], 1)
        self.assertEqual(result["removed"]["pdf"], 0)

    def test_corrupt_index_fails_closed_before_any_deletion(self):
        orphan_paths = self._all_orphan_artifacts()
        index_path = self.root / "data" / "topic" / "opd" / "2026-07-27" / "index.json"
        index_path.parent.mkdir(parents=True)
        index_path.write_text("{broken", encoding="utf-8")

        with self.assertRaises(cleanup.CleanupSafetyError):
            cleanup.cleanup_orphan_artifacts(
                self.root,
                grace_seconds=self.grace,
                dry_run=False,
                now=self.now,
                lock_timeout=0,
            )

        for path in orphan_paths:
            self.assertTrue(path.exists(), path)

    def test_busy_catalog_or_paper_lock_never_deletes(self):
        arxiv_id = "2607.00005"
        orphan = self._artifact(f"data/papers/{arxiv_id}_zh.pdf")
        lock_dir = self.root / "locks"
        scenarios = (
            catalog_lock_path(str(lock_dir)),
            paper_lock_path(arxiv_id, lock_dir=str(lock_dir)),
        )
        for busy_path in scenarios:
            with self.subTest(lock=Path(busy_path).name):
                with PublicationLock([busy_path], timeout=0):
                    with self.assertRaises(PublicationBusyError):
                        cleanup.cleanup_orphan_artifacts(
                            self.root,
                            grace_seconds=self.grace,
                            dry_run=False,
                            now=self.now,
                            lock_timeout=0,
                        )
                self.assertTrue(orphan.exists())


if __name__ == "__main__":
    unittest.main()
