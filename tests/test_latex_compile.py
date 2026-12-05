import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from paperhub.latex_compile import command_sequence, run_sequence


class BibliographyBackendTests(unittest.TestCase):
    def test_missing_graphics_respects_declared_search_directories(self):
        from paperhub.latex_pipeline import patch_missing_graphics
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'figures').mkdir()
            (root / 'figures' / 'plot.pdf').touch()
            source = r'\graphicspath{{figures/}{other/}}\includegraphics{plot.pdf}\includegraphics{plot}'
            path = root / 'merge_translate_zh.tex'
            path.write_text(source + r'\includegraphics{absent.pdf}')
            self.assertEqual(patch_missing_graphics(str(path)), 1)
            self.assertEqual(path.read_text(), source + r'\fbox{\texttt{missing image}}')
            self.assertEqual(patch_missing_graphics(str(path)), 0)

    def test_missing_graphics_preserves_tex_resolved_paths(self):
        from paperhub.latex_pipeline import patch_missing_graphics
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'merge_translate_zh.tex')
            source = r'\includegraphics[height=#1]{#2}\includegraphics{\assetpath/image.pdf}'
            path.write_text(source)
            self.assertEqual(patch_missing_graphics(str(path)), 0)
            self.assertEqual(path.read_text(), source)

    def test_cleanup_removes_stale_backend_control_not_sources(self):
        from paperhub.latex_pipeline import clean_latex_intermediates
        with tempfile.TemporaryDirectory() as folder:
            for suffix in ("bcf", "run.xml", "tex"):
                Path(folder, "merge_translate_zh." + suffix).touch()
            self.assertEqual(clean_latex_intermediates(folder), 2)
            self.assertTrue(Path(folder, "merge_translate_zh.tex").exists())

    def test_backend_follows_first_tex_pass(self):
        for biblatex in (False, True):
            with self.subTest(biblatex=biblatex), tempfile.TemporaryDirectory() as folder:
                calls = []

                def runner(command, **kwargs):
                    calls.append(command)
                    if biblatex and command[0] == "xelatex":
                        Path(folder, "merge_translate_zh.bcf").touch()
                    return SimpleNamespace(returncode=0, stderr=b"")

                self.assertFalse(run_sequence(folder, command_sequence("xelatex", False),
                                              None, lambda _: None, runner=runner))
                self.assertEqual(calls[1], ["biber" if biblatex else "bibtex", "merge_translate_zh"])
                self.assertEqual(calls[-1][0], "xdvipdfmx")
