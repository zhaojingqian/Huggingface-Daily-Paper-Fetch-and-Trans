import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from paperhub.translation_runtime import _patch_latex_translation_splitter


class DeclaredListingTests(unittest.TestCase):
    def test_document_local_listing_boundary_preserves_data_not_neighboring_prose(self):
        class Node:
            def __init__(self, string, preserve=True):
                self.string, self.preserve = string, preserve

        class Splitter:
            def split(self, text, folder, opts):
                self.nodes = [Node(text)]

        package = types.ModuleType("crazy_functions")
        latex = types.ModuleType("crazy_functions.latex_fns")
        actions = types.ModuleType("crazy_functions.latex_fns.latex_actions")
        toolbox = types.ModuleType("crazy_functions.latex_fns.latex_toolbox")
        actions.LatexPaperSplit = Splitter
        toolbox.LinkedListNode = Node
        latex.latex_actions = actions
        modules = {
            "crazy_functions": package,
            "crazy_functions.latex_fns": latex,
            "crazy_functions.latex_fns.latex_actions": actions,
            "crazy_functions.latex_fns.latex_toolbox": toolbox,
        }
        body = (
            "\\begin{document}\n"
            "We describe the experimental method in detail below.\n"
            "\\begin{replybox}{Recorded command}\n"
            "PROGRESS: Reading the implementation to locate the root cause.\n"
            "cat > /tmp/example.py << 'EOF'\nprint('original code')\nEOF\n"
            "\\end{replybox}\n"
            "The results demonstrate a consistent improvement in accuracy.\n"
            "\\end{document}\n"
        )
        with patch.dict(sys.modules, modules), tempfile.TemporaryDirectory() as folder:
            _patch_latex_translation_splitter()
            splitter = Splitter()
            source = "\\newtcblisting{replybox}[1]{listing only,title={#1}}\n" + body
            translated = "".join(splitter.split(source, folder, {}))
            self.assertIn("experimental method", translated)
            self.assertIn("consistent improvement", translated)
            self.assertNotIn("PROGRESS", translated)
            self.assertNotIn("original code", translated)
            self.assertEqual("".join(node.string for node in splitter.nodes), source)
            # A declaration from another document must not leak into this one.
            translated = "".join(Splitter().split(body, folder, {}))
            self.assertIn("PROGRESS", translated)


if __name__ == "__main__":
    unittest.main()
