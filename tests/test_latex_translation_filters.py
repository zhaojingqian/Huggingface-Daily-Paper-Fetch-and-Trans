import io
import os
import tarfile
import tempfile
import unittest
from unittest import mock

import latex_translation_filters as filters


class LatexTranslationFiltersTest(unittest.TestCase):
    def test_product_catalog_accepts_dotted_identifiers_not_sentences(self):
        for value in (
            'IMDb, Goodreads, Change.org, Spirit Rock, GoFundMe',
            'Tripadvisor, TripIt, Google Maps, Booking.com, Airbnb',
            'Apache Airflow, dbt, RabbitMQ, n8n, dbt Docs',
            'Rscript, qpdf, Ghostscript, ImageMagick, Pandoc, Tesseract OCR, xmllint, FFmpeg, jq, sed, gawk, sox, exiftool, wkhtmltopdf',
            'GDB, Valgrind, strace, bpftrace, iotop, FlameGraph, pytest, JUnit, Selenium, Cypress, Playwright, LLDB, perf, JMeter, k6',
        ):
            self.assertTrue(filters.is_benchmark_name_catalog(value))
        for value in (
            'We use Booking.com, then compare the results with Airbnb.',
            'IMDb is useful. Goodreads provides ratings, Change.org is different.',
        ):
            self.assertFalse(filters.is_benchmark_name_catalog(value))
            self.assertTrue(filters.llm_translation_response_untranslated(value, value))

    def test_lemma_reference_payload_is_not_english_prose(self):
        self.assertFalse(filters.llm_translation_response_untranslated(
            r'By \lemref{lem:score_stein_identities},',
            r'根据\lemref{lem:score_stein_identities}，'))
        source = r'The proof follows from the identity in \lemref{lem:score_stein_identities}.'
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))

    def test_rejects_color_definition_translation_refusal(self):
        source = r'\providecolor{Highlight}{HTML}{FBECEC}'
        response = ("I appreciate the request, but I need to clarify: the text you've "
                    "provided is a LaTeX color definition command, not an academic paper section "
                    "with content to translate.\n" + source)
        self.assertEqual(filters.llm_translation_response_invalid(source, response), 'translation_task_echo')
        self.assertNotEqual(filters.llm_translation_response_invalid(response, response), 'translation_task_echo')

    def test_translated_person_lists_measure_prefix_not_names(self):
        names = "Andrey Berezin, Andrey Evtikhov, Yulduz Fattakhova"
        for source, response in (
            (r"\paragraph{GigaData Team:} " + names,
             r"\paragraph{GigaData 团队:} " + names),
            ("as well as Anton Frolov, Andrey Korystin, and Fyodor Minkin.",
             "以及 Anton Frolov、Andrey Korystin 和 Fyodor Minkin。"),
        ):
            self.assertFalse(filters.llm_translation_response_untranslated(source, response))
            self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        source = "The team evaluates our proposed method: " + names
        response = "团队 evaluates our proposed method: " + names
        self.assertTrue(filters.llm_translation_response_untranslated(source, response))
        self.assertTrue(filters.llm_translation_response_untranslated(
            r"\paragraph{GigaData Team:} " + names,
            r"\paragraph{GigaData 团队:} " + names.replace("Yulduz", "Another")))

    def test_dagger_symbols_get_cjk_boundaries(self):
        source = r"以\dag标注，\ddag表示另一组。"
        fixed, count = filters.separate_builtin_layout_ascii_glue(source)
        self.assertEqual((fixed, count), (r"以\dag 标注，\ddag 表示另一组。", 2))
        self.assertEqual(filters.separate_builtin_layout_ascii_glue(fixed), (fixed, 0))
        protected = r"\begin{verbatim}\dag标注\end{verbatim}" + "\n% \\dag标注\n"
        self.assertEqual(filters.separate_builtin_layout_ascii_glue(protected), (protected, 0))

    def test_cjk_escape_repair_preserves_tex_row_breaks(self):
        for size in (1, 2, 3, 4):
            with self.subTest(size=size):
                value = '\\' * size + '】中文'
                expected = '\\' * (size - size % 2) + '】中文'
                self.assertEqual(filters.remove_spurious_cjk_command_escapes(value),
                                 (expected, size % 2))

    def test_reference_boundary_uses_declared_label_and_keeps_prose(self):
        text = r"\ref{fig:overview），这段正文引用\cite{x}，不应被吞掉。}\label{fig:overview}"
        fixed, count = filters.split_multilabel_references(text)
        self.assertEqual(count, 1)
        self.assertEqual(fixed, r"\ref{fig:overview}），这段正文引用\cite{x}，不应被吞掉。\label{fig:overview}")
        self.assertEqual(filters.split_multilabel_references(fixed), (fixed, 0))
        unknown = r"\ref{unknown），保留未知内容。}"
        self.assertEqual(filters.split_multilabel_references(unknown), (unknown, 0))

    def test_primitive_zero_argument_macros_get_cjk_boundaries(self):
        source = r"\def\Encoder{Example}\def\Arg#1{#1}" + "\n" + r"\Encoder用于测试，\Arg中文"
        fixed, count = filters.separate_custom_macro_cjk_glue(source)
        self.assertEqual(count, 1)
        self.assertIn(r"\Encoder 用于测试", fixed)
        self.assertIn(r"\Arg中文", fixed)
        self.assertEqual(filters.separate_custom_macro_cjk_glue(fixed), (fixed, 0))

    def test_metadata_markers_and_version_comparisons_are_not_prose(self):
        self.assertTrue(filters.is_latex_key_value_option_list(
            "[promptbox, colframe=stratA, colbacktitle=stratA, colback=stratA!4!white,"))
        self.assertFalse(filters.is_latex_key_value_option_list(
            "[This explains the results, which improve accuracy,"))
        names = r"Zhiyuan Shi\textsuperscript{*}, Xiang Li\textsuperscript{*}, Xingzhuo Guo\textsuperscript{*}"
        self.assertTrue(filters.is_person_name_catalog(names))
        self.assertFalse(filters.is_person_name_catalog(names + ", this method improves results"))
        source = r"\subsubsection{Kandinsky 6.0 Video Pro vs Kandinsky 5.0 Video Pro}"
        translated = r"\subsubsection{Kandinsky 6.0 Video Pro 与 Kandinsky 5.0 Video Pro}"
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        self.assertEqual(filters.separate_builtin_layout_ascii_glue(r"数据集\slash或模型"),
                         (r"数据集\slash 或模型", 1))

    def test_table_row_boundaries_keep_language_checks_cell_local(self):
        source = (r"LLM judge on the final diagnosis or treatment plan & GPT-6-Luna-High \\ "
                  r"LiveClin~\cite{bench_liveclin_2026} & CT, X-ray, MRI, Pathology, Tables & 2D, Text")
        translated = (r"LLM 对最终诊断或治疗计划的判断 & GPT-6-Luna-High \\ "
                      r"LiveClin~\cite{bench_liveclin_2026} & CT、X射线、MRI、病理学、表格 & 二维、文本")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        partial = translated.replace("LLM 对最终诊断或治疗计划的判断",
                                     "LLM judge on the final diagnosis or treatment plan")
        self.assertTrue(filters.llm_translation_response_untranslated(source, partial))
        self.assertFalse(filters.llm_translation_response_untranslated(
            source.replace(r"\\", r"\\[2pt]"), translated.replace(r"\\", r"\\[2pt]")))
        source = (r"Report generation & BLEU-1--4, ROUGE-1/2/L, METEOR, RaTEScore & "
                  r"Lexical overlap and RaTEScore entity matching & RaTE-NER-DeBERTa, BioLORD-2023-C \\ "
                  r"CheXpert Plus~\cite{bench_chexpert_plus_2024}")
        translated = source.replace("Report generation", "报告生成").replace(
            "Lexical overlap and RaTEScore entity matching", "词汇重叠和 RaTEScore 实体匹配")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))

    def test_empty_table_cells_are_not_failed_responses(self):
        source = r"& Fields for orthogonal Fourier data set to zero & Centered residual family $A^u$ \\\\"
        translated = r"& 正交傅里叶数据的场置零 & 中心化残差族 $A^u$ \\\\"
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))

    def test_unpaired_math_boundary_must_not_hide_translated_prose(self):
        equation = r"log p(A|s) + log p(B|s) + log p(C|s) + log p(D|s)$"
        source = equation + "\nThis trained function estimates mutual information accurately.\n$H(S) - H(S|A)$"
        translated = equation + "\n这个训练后的函数能够准确估计互信息。\n$H(S) - H(S|A)$"
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        self.assertIn("准确估计互信息", filters._natural_language_probe(translated))

    def test_token_visualization_allows_nested_return_markers_not_outer_prose(self):
        token = r"\colorbox[HTML]{FFFFFF}{\textcolor{black}{\tiny\ttfamily\strut .\textcolor{gray}{$\hookleftarrow$}}}"
        source = r"1pt\relax\allowbreak{}" + (token + r"\hskip 0pt plus 1pt\relax\allowbreak{}") * 3
        self.assertTrue(filters.is_structural_command_data_fragment(source))
        self.assertFalse(filters.is_structural_command_data_fragment("This explains the results. " + source))

    def test_recent_structural_fragments_and_macro_boundaries(self):
        acronym = r'本文介绍的方法称为 \textbf{TR}ajectory-\textbf{A}ligned \textbf{C}redit Assignment for Us\textbf{ER} Simulation（\textbf{TRACER}）。'
        self.assertFalse(filters.mixed_untranslated_english_clauses(acronym))
        self.assertTrue(filters.mixed_untranslated_english_clauses(acronym + ' This method improves the results.'))
        self.assertFalse(filters.mixed_untranslated_english_clauses(
            r'我们介绍新的方法（Instance-aware \textbf{Ru}bric Rewards for Reinforcement \textbf{LE}a\textbf{R}ning）。'))
        self.assertTrue(filters._hide_marked_acronym_expansions(
            r'\textbf{ABC} (\textbf{A}lpha \textbf{B}eta \textbf{C}ode). Keep this sentence.').endswith('. Keep this sentence.'))
        tokens = r'1pt\relax\allowbreak{}\colorbox[HTML]{FFFFFF}{\textcolor{black}{\tiny\ttfamily\strut and}}\hskip 0pt plus ' * 3
        self.assertTrue(filters.is_translation_exempt_fragment(tokens))
        self.assertFalse(filters.is_translation_exempt_fragment('This explains the example: ' + tokens))
        self.assertEqual(filters.llm_translation_response_invalid(
            r'\appendixname~\ref{app:eval} specifies the protocol.',
            r'\appendix名称~\ref{app:eval} 规定协议。'), 'critical_latex_structure_mismatch')
        for value in (
            r'TextWorld / Jericho / TextArena~[\citenum{cote2018,haus2020,guertler2025}]',
            r'\subsection{StepAudio 3 ASR Max}',
            r'\subsection{Bullet Safety-Gym SafetyCarReach-v0}',
            r'\leavevmode\pdfliteral direct{/Span << /ActualText <FEFFFFE5> >> BDC}',
            r'$\rightarrow$ \textbf{<|speak|> <delegate> T </delegate><|chunk\_eos|><|turn\_eos|>} </unit>\\[2pt]',
            r'forked edges, for tree={grow=east,reversed=true,anchor=west,',
        ):
            self.assertFalse(filters.llm_translation_response_untranslated(value, value), value)
        self.assertTrue(filters.llm_translation_response_untranslated(
            'This ordinary paragraph should still be translated.',
            'This ordinary paragraph should still be translated.'))
        candidates = ['main.tex', 'paper_preamble.tex']
        self.assertGreater(
            filters.rank_main_tex_candidate('main.tex', r'\input{paper_preamble.tex}\input{paper_body.tex}\end{document}', candidates),
            filters.rank_main_tex_candidate('paper_preamble.tex', r'\documentclass{article}\begin{document}', candidates))
        self.assertTrue(filters.is_translation_exempt_fragment(
            r'import numpy as np\\ count\_data = np.loadtxt("data.csv")'))
        self.assertTrue(filters.is_translation_exempt_fragment(
            r'\hypersetup{pdfauthor={First Person, Second Person},pdftitle={A long English title: metadata only}}'))
        self.assertFalse(filters.llm_translation_response_untranslated(
            r'\code{status} $\in\{$\code{candidate}, \code{stable}$\}$ and a',
            r'\code{status} $\in\{$\code{candidate}, \code{stable}$\}$ 以及一个'))
        self.assertFalse(filters.llm_translation_response_untranslated(
            r'\subsubsection*{Project Leaders:} Pengfei Yu, Ning Mao, Zhichao Wang',
            r'\subsubsection*{项目负责人：} Pengfei Yu, Ning Mao, Zhichao Wang'))
        fixed, count = filters.separate_builtin_layout_ascii_glue(r'\ldots接触')
        self.assertEqual((fixed, count), (r'\ldots 接触', 1))
        self.assertEqual(filters.separate_builtin_layout_ascii_glue(fixed), (fixed, 0))
        fixed, _ = filters.disable_microtype_package_loads(
            r'\RequirePackage{microtype}\SetTracking{encoding=*,shape=sc}{60}')
        self.assertNotIn(r'\SetTracking', fixed)
        self.assertEqual(filters.disable_microtype_package_loads(fixed), (fixed, 0))

    def test_url_payload_survives_translation_with_localized_caption(self):
        source = r"See \href{https://example.org/docs}{the documentation}."
        good = r"参阅\href{https://example.org/docs}{文档}。"
        self.assertEqual(filters.llm_translation_response_invalid(source, good), "")
        self.assertEqual(filters.llm_translation_response_invalid(
            source, good.replace("example.org/docs", "example.")), "latex_url_payload_mismatch")
        self.assertEqual(filters.llm_translation_response_invalid(
            source, "参阅文档。"), "latex_url_payload_mismatch")

    def test_detached_catalogs_keep_layout_but_not_prose(self):
        for text in (
            r"{\centering\small \{name.one, name.two\}@gmail.com\par}",
            "GSM8K, GSM-Symbolic, Minerva Math, and MATH-500.",
            "BigCodeBench, HumanEval, DS-1000, MBPP, MultiPL-E HumanEval, and MultiPL-E MBPP.",
            "PIQA, CommonsenseQA, and SocialIQA.",
            r"style=memoryprompt, backgroundcolor=\color{Frame!8!white},",
            r"SELECT COUNT(*)\allowbreak{} AS cnt FROM items\_\allowbreak{}g1 WHERE active=1",
            r'\textless{}ARTIFACT id="1" type="sheet" change="deleted"\textgreater{}\par',
            r'\textless{}path\textgreater{}site\_\allowbreak{}2024.xlsx\textless{}/\allowbreak{}path\textgreater{}\par',
            r'\{"request":\allowbreak{} \{"code":\allowbreak{} "python example.py"\}\}',
        ):
            with self.subTest(text=text):
                self.assertTrue(filters.is_translation_exempt_fragment(text))
        self.assertFalse(filters.llm_translation_response_untranslated(
            r"\paragraph{Uni-MMMU-GaU and RealUnify-GEU.}",
            r"\paragraph{Uni-MMMU-GaU 和 RealUnify-GEU。}"))
        for text in ("New Method, Better Results.", "We SELECT examples FROM the dataset WHERE possible."):
            self.assertFalse(filters.is_translation_exempt_fragment(text))
        self.assertFalse(filters.is_email_catalog_fragment("Contact name.one@gmail.com to request access."))
        table = r"\rowcolor{blue!5}\cellcolor{white}Method & M500 & A24 & Oly & Min & GSM8K & K\&K & LD & Track"
        self.assertFalse(filters.llm_translation_response_untranslated(table, table.replace("Method", "方法")))
        self.assertTrue(filters.llm_translation_response_untranslated(
            "This method improves the results & A & B", "This method improves the results & A & B"))
        sql_prose = r"非空文本应使用 body IS NOT NULL AND TRIM(body)\allowbreak{} \textless{}\textgreater{} 空字符串进行筛选。"
        self.assertFalse(filters.mixed_untranslated_english_clauses(sql_prose))
        self.assertTrue(filters.mixed_untranslated_english_clauses(sql_prose + " This method improves the results."))

    def test_table_row_spacing_does_not_open_display_math(self):
        text = "A & $x$ " + r"\\[-1pt]" + "\n\\end{tabular}\nUntranslated prose.\n" + r"\[x +" + "\ny = 1\\]\n"
        self.assertEqual(filters.latex_logical_lines(text), [
            "A & $x$ " + r"\\[-1pt]" + "\n", "\\end{tabular}\n",
            "Untranslated prose.\n", "\\[x +\ny = 1\\]\n",
        ])
        self.assertNotRegex(r"\\(text\\)", filters.MATH_SPAN_RE)
        self.assertRegex(r"\(x\)", filters.MATH_SPAN_RE)

    def test_escaped_currency_does_not_join_prose_as_math(self):
        text = "Cost is \\$0.90.\nThis paragraph needs translation.\nNext costs \\$312.\n"
        self.assertEqual(filters.latex_logical_lines(text), text.splitlines(keepends=True))
        self.assertEqual(filters.MATH_SPAN_RE.findall(r"$x + \$2$ and \$3"), [r"$x + \$2$"])

    def test_multiline_prose_commands_remain_whole_and_byte_preserving(self):
        math = "Before\nThe variance is $\\gamma\nV_{WM}$ divided by $1 +\nV_{WM}/V_E$.\nAfter\n"
        self.assertEqual(filters.latex_logical_lines(math),
                         ["Before\n", "The variance is $\\gamma\nV_{WM}$ divided by $1 +\nV_{WM}/V_E$.\n", "After\n"])
        text = "Before\n\\paragraph{A multiline\nheading.} Body.\nAfter\n"
        parts = filters.latex_logical_lines(text)
        self.assertEqual("".join(parts), text)
        self.assertEqual(parts, ["Before\n", "\\paragraph{A multiline\nheading.} Body.\n", "After\n"])
        incomplete = "\\paragraph{Incomplete\nBody\n"
        self.assertEqual(filters.latex_logical_lines(incomplete), incomplete.splitlines(keepends=True))

    def test_detached_metadata_boundaries_do_not_require_retranslation(self):
        for source in (
            r"\newgeometry{top=0.9cm,bottom=1.9cm,left=2cm,right=2cm}",
            "No text other than the specified text may appear.",
            "Only the specified Chinese and English text inside the quotation marks above may appear; do not generate any other language.",
            r"| |-- (*@\node{components/\{artifacts,common\}/}@*)" "\n"
            r"| `-- (*@\node{contexts/BrainContext.tsx}@*)",
        ):
            with self.subTest(source=source):
                self.assertTrue(filters.is_translation_exempt_fragment(source))
                self.assertFalse(filters.llm_translation_response_untranslated(source, source))
        self.assertFalse(filters.is_identifier_catalog_fragment("|-- This ordinary sentence mentions src/file.py"))

    def test_short_heading_translation_and_formula_catalog_are_not_english_echoes(self):
        source = r"\paragraph{Reinforcement Learning (RL)}"
        translated = r"\paragraph{强化学习（Reinforcement Learning, RL）}"
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        catalog = r"\paragraph{$\beta$ (KDRL, KDRL-mask, HDPO).}"
        self.assertFalse(filters.llm_translation_response_untranslated(catalog, catalog))

    def test_author_names_do_not_dilute_translated_footnote(self):
        prefix = r"Steve Yves, Shan Yang, Liefeng Bo, Zilong Zheng, Kai Yu, Eng-Siong Chng, Xie Chen\textsuperscript{*}\begingroup\def\thefootnote{*}"
        source = prefix + r"\footnotetext[0]{Xie Chen is the corresponding author.}\endgroup"
        translated = prefix + r"\footnotetext[0]{Xie Chen 是通讯作者。}\endgroup"
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))

    def test_tex_comment_split_uses_backslash_parity(self):
        literal_percent = r"\% keeps the following text"
        comment_after_even_run = r"\\% drops the following text"

        self.assertEqual(
            filters.split_tex_comment(literal_percent),
            (literal_percent, ""),
        )
        self.assertEqual(
            filters.split_tex_comment(comment_after_even_run),
            (r"\\", r"% drops the following text"),
        )

    def test_main_tex_rank_prefers_entrypoint_over_imported_body(self):
        candidates = ["extract/paper_body.tex", "extract/main.tex"]
        body = r"\documentclass{article} \section{Body} \ref{x} \cite{key}"
        entrypoint = r"\documentclass{qwenreport} \input{paper_body.tex}"
        self.assertGreater(
            filters.rank_main_tex_candidate("extract/main.tex", entrypoint, candidates),
            filters.rank_main_tex_candidate("extract/paper_body.tex", body, candidates),
        )
        self.assertGreater(
            filters.rank_main_tex_candidate("main.tex", r"\input{template}\begin{document}Body\end{document}", candidates),
            filters.rank_main_tex_candidate("template.tex", r"\documentclass{article}", candidates),
        )

    def test_plain_rescue_leaves_split_formatting_fragments_opaque(self):
        self.assertFalse(filters.is_plain_prose_line_for_rescue(
            r"\textcolor{deftgenorange}{\textbf{DEFT $+$ RLVR"
        ))

    def test_latex_prose_probe_keeps_custom_macro_human_argument(self):
        value = (
            r"\compactbullet{If \(m\) is irrational, then the line can "
            r"contain at most one integer point. Hence the bound holds.}"
        )
        probe = filters.latex_prose_probe(value)
        self.assertIn("If", probe)
        self.assertIn("Hence the bound holds", probe)

    def test_latex_prose_probe_removes_citation_keys(self):
        probe = filters.latex_prose_probe(
            r"Ordinary explanation \citep{smith_long_benchmark_key} continues."
        )
        self.assertIn("Ordinary explanation", probe)
        self.assertNotIn("smith_long_benchmark_key", probe)

    def test_short_structural_bridge_prose_promotes_formula_neighbors(self):
        self.assertTrue(filters.is_short_structural_bridge_prose(
            r"For the first term,\par"
        ))
        self.assertTrue(filters.is_short_structural_bridge_prose(
            r"\compactbullet{On turn \(2M+1\) she plays the final move.}"
        ))
        self.assertFalse(filters.is_short_structural_bridge_prose(
            r"\captionof{figure}"
        ))
        self.assertFalse(filters.is_short_structural_bridge_prose(
            r"\[\alpha + \beta = \gamma\]"
        ))

    def test_response_gate_rejects_changed_brace_balance(self):
        source = (
            r"\textbf{First, bound }\(y\). "
            r"Then the structure of the list is restricted.\par"
        )
        translated = (
            r"\textbf{首先，界定}\(y\)。"
            r"此时列表的结构非常受限。\par}"
        )
        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "latex_brace_balance_mismatch",
        )

    def test_normalize_response_restores_missing_text_macro_opening_brace(self):
        source = r"\textbf{Quality control}: resolution is constrained."
        translated = r"\textbf质量控制 }：分辨率受限。"

        normalized = filters.normalize_llm_translation_response(source, translated)

        self.assertEqual(normalized, r"\textbf{质量控制 }：分辨率受限。")
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_compile_fallback_repairs_missing_text_macro_opening_brace(self):
        source = r"(2) \textbf质量控制 }：分辨率$\geq 384$。"

        fixed, count = filters.repair_missing_text_command_opening_braces(source)

        self.assertEqual(count, 1)
        self.assertEqual(fixed, r"(2) \textbf{质量控制 }：分辨率$\geq 384$。")

    def test_reference_commands_may_follow_chinese_word_order(self):
        source = r"Accordingly, see Eq.~\eqref{eq:bayes} in Appendix~\ref{app:proof}."
        translated = r"因此，见附录~\ref{app:proof} 中的式~\eqref{eq:bayes}。"
        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "",
        )

    def test_normalize_response_removes_only_safe_trailing_brace(self):
        source = (
            r"\emph{If there is no adjacent equal pair}, then merge it.\par"
        )
        translated = r"\emph{若没有相邻相等对}，则将其合并。\par}"
        normalized = filters.normalize_llm_translation_response(
            source,
            translated,
        )
        self.assertEqual(normalized, translated[:-1])
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_normalize_response_restores_splitter_boundary_brace(self):
        source = "the previous code blocks in the subsequent code blocks}."
        translated = "我们在后续代码块中提供先前代码块。"

        normalized = filters.normalize_llm_translation_response(source, translated)

        self.assertEqual(normalized, translated + "}")
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_normalize_response_restores_missing_trailing_reference(self):
        source = r"The result is shown in Figure~\ref{fig:overview}."
        translated = "结果见图。"

        normalized = filters.normalize_llm_translation_response(source, translated)

        self.assertIn(r"\ref{fig:overview}", normalized)
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_structural_command_data_can_pass_through_unchanged(self):
        fragment = r"{CommonPile-GitHub} {\hfds{common-pile/github_archive_filtered}}"

        self.assertTrue(filters.is_structural_command_data_fragment(fragment))
        self.assertFalse(filters.llm_translation_response_untranslated(fragment, fragment))
        self.assertEqual(filters.llm_translation_response_invalid(fragment, fragment), "")

    def test_structural_appendix_entry_is_not_sent_to_translation(self):
        fragment = r"\appsubentry{F.1}{Gym--MuJoCo}{app:results-mujoco}"

        self.assertTrue(filters.is_structural_command_data_fragment(fragment))
        self.assertFalse(filters.llm_translation_response_untranslated(fragment, fragment))

    def test_structural_custom_box_and_tikz_path_are_not_sent_to_translation(self):
        box = r"\vbvrPairBox[title=\textbf{Overlap}]{Green}{GreenLight}{maze_square}{\textsc{maze\_square}}"
        path = r"arc[start angle=90, end angle=\stopangle, radius=\r] -- cycle;"

        self.assertTrue(filters.is_structural_command_data_fragment(box))
        self.assertTrue(filters.is_tikz_drawing_fragment(path))

    def test_fontspec_declaration_is_configuration_not_prose(self):
        declaration = (
            r"\newfontfamily\casemonoface{lmmonolt10-regular.otf}"
            r"[BoldFont=lmmonolt10-bold.otf]"
        )

        self.assertTrue(filters.is_latex_configuration_command_fragment(declaration))
        self.assertTrue(filters.is_structural_command_data_fragment(declaration))
        self.assertFalse(filters.llm_translation_response_untranslated(declaration, declaration))

    def test_choice_placeholder_row_is_source_data(self):
        row = r"A. \{option\_a\} / B. \{option\_b\} / C. \{option\_c\} / D. \{option\_d\} \newline"

        self.assertTrue(filters.is_structural_command_data_fragment(row))
        self.assertFalse(filters.llm_translation_response_untranslated(row, row))

    def test_bare_structured_output_directive_is_source_data(self):
        directive = "Return ONLY a JSON object and nothing else, with your reasoning first:"
        self.assertTrue(filters.is_inline_prompt_source_data_block(directive))
        self.assertTrue(filters.inline_prompt_source_data_line_protected(directive)[0])
        self.assertFalse(filters.llm_translation_response_untranslated(directive, directive))
        for prose in (
            "We return only a JSON object and nothing else in this experiment.",
            "Return only a JSON object when evaluating the parser.",
            "The model returns only JSON and nothing else.",
        ):
            with self.subTest(prose=prose):
                self.assertFalse(filters.is_inline_prompt_source_data_block(prose))

    def test_image_output_instruction_is_source_data(self):
        instruction = (
            "Please output only the text content from the image without any "
            "additional descriptions or formatting."
        )

        self.assertTrue(filters.is_inline_prompt_source_data_block(instruction))
        self.assertFalse(filters.llm_translation_response_untranslated(instruction, instruction))

    def test_answer_format_instruction_is_source_data_regardless_of_marker_order(self):
        instruction = (
            r"Think step by step before answering. Add ``Answer: \{Your final "
            r"answer\}'' at the end of your reply."
        )

        self.assertTrue(filters.is_inline_prompt_source_data_block(instruction))
        self.assertFalse(filters.llm_translation_response_untranslated(instruction, instruction))

    def test_choice_answer_directives_are_source_data(self):
        directives = (
            "Please select the correct answer from the options above.",
            "Answer with the option's letter from the given choices directly.",
        )

        for directive in directives:
            with self.subTest(directive=directive):
                self.assertTrue(filters.is_inline_prompt_source_data_block(directive))
                self.assertFalse(filters.llm_translation_response_untranslated(directive, directive))

    def test_placeholder_coordinate_directive_is_source_data(self):
        directive = (
            r"Please provide the bounding box coordinate of the region this "
            r"sentence describes: <ref>\{sentence\}</ref>"
        )

        self.assertTrue(filters.is_inline_prompt_source_data_block(directive))
        self.assertFalse(filters.llm_translation_response_untranslated(directive, directive))

    def test_editorial_macro_splits_action_from_owner_metadata(self):
        source = (
            r"\ownercheck{Chris, Liangcai SU}{Rewrite and approve the core "
            r"insights.} Remaining paper prose."
        )

        self.assertEqual(
            filters.split_editorial_macro_prose(source),
            (
                r"\ownercheck{Chris, Liangcai SU}{",
                "Rewrite and approve the core insights.",
                "} Remaining paper prose.",
            ),
        )

    def test_editorial_macro_inside_prose_is_not_silently_preserved(self):
        source = "See the note: " + r"\ownercheck{Chris}{Review this section.}"

        self.assertIsNone(filters.split_editorial_macro_prose(source))

    def test_structural_command_data_does_not_hide_sentence(self):
        sentence = r"The \hfds{dataset} command loads the training data."

        self.assertFalse(filters.is_structural_command_data_fragment(sentence))
        self.assertTrue(filters.llm_translation_response_untranslated(sentence, sentence))

    def test_braced_prose_retry_unwraps_only_natural_language_entries(self):
        source = "{Synthetic extractive question-answering examples with explanations.}"
        citation_keys = r"{christiano_deep_2017, pmlr-v139-lee21i, gao2023scaling}"

        self.assertTrue(filters.is_braced_prose_fragment(source))
        self.assertFalse(filters.is_braced_prose_fragment(citation_keys))
        self.assertEqual(
            filters.prepare_braced_prose_retry_input(source),
            source[1:-1],
        )

    def test_braced_prose_response_is_rewrapped_after_retry(self):
        source = "{Synthetic extractive question-answering examples with explanations.}"
        response = "带有解释的合成抽取式问答示例。"

        normalized = filters.normalize_llm_translation_response(source, response)

        self.assertEqual(normalized, "{" + response + "}")
        self.assertFalse(filters.llm_translation_response_untranslated(source, normalized))

    def test_structural_author_command_can_pass_through_names(self):
        source = r"\tocauthor{Subrat Prasad Panda, Blaise Genest, Arvind Easwaran}"

        self.assertFalse(filters.llm_translation_response_untranslated(source, source))
        self.assertEqual(filters.llm_translation_response_invalid(source, source), "")

    def test_email_metadata_with_braced_local_parts_can_pass_through(self):
        source = r"Email: \{osei.b, m.habib, vivan.poddar, fayazi\}@utah.edu"

        self.assertTrue(filters.is_structural_command_data_fragment(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_marked_acronym_expansion_is_not_mixed_prose(self):
        response = (
            r"中文说明：\textbf{LEMUR}：\textbf{Le}arning to Align with "
            r"\textbf{Mu}lti-Objective \textbf{R}einforcement Learning from "
            r"Preference Feedback。"
        )

        self.assertEqual(filters.mixed_untranslated_english_clauses(response), [])

    def test_verb_catalog_can_pass_through_opaque_tool_names(self):
        source = (
            r"\verb|Google Flights--6|, \verb|Google Flights--23|, "
            r"\verb|Google Flights--35|"
        )

        self.assertTrue(filters.is_structural_command_data_fragment(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_compact_colored_label_with_localized_connector_is_accepted(self):
        source = r"\textbf{\textcolor{iclrdeepblue}{SU-01} w/ TTS}"
        response = r"\textbf{\textcolor{iclrdeepblue}{SU-01} 带 TTS}"
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_force_no_tex_shell_escape_handles_paths_quotes_and_conflicts(self):
        self.assertEqual(
            filters.force_no_tex_shell_escape(
                "/usr/bin/pdflatex -shell-escape -interaction=batchmode x.tex"
            ),
            "/usr/bin/pdflatex -no-shell-escape -interaction=batchmode x.tex",
        )
        self.assertEqual(
            filters.force_no_tex_shell_escape(
                '"xelatex" --enable-write18 -no-shell-escape x.tex'
            ),
            '"xelatex" -no-shell-escape x.tex',
        )
        self.assertEqual(
            filters.force_no_tex_shell_escape(
                "latexdiff a.tex b.tex > diff.tex"
            ),
            "latexdiff a.tex b.tex > diff.tex",
        )

    def test_source_tar_safety_rejects_traversal_and_escaping_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            safe_path = os.path.join(tmp, "safe.tar")
            with tarfile.open(safe_path, "w") as archive:
                root = tarfile.TarInfo(".")
                root.type = tarfile.DIRTYPE
                archive.addfile(root)
                payload = b"\\documentclass{article}"
                member = tarfile.TarInfo("paper/main.tex")
                member.size = len(payload)
                archive.addfile(member, io.BytesIO(payload))
                link = tarfile.TarInfo("paper/current.tex")
                link.type = tarfile.SYMTYPE
                link.linkname = "main.tex"
                archive.addfile(link)
            self.assertEqual(filters.source_tar_safety_error(safe_path), "")

            traversal_path = os.path.join(tmp, "traversal.tar")
            with tarfile.open(traversal_path, "w") as archive:
                member = tarfile.TarInfo("../../config_private.py")
                member.size = 1
                archive.addfile(member, io.BytesIO(b"x"))
            self.assertIn(
                "unsafe archive member path",
                filters.source_tar_safety_error(traversal_path),
            )

            symlink_path = os.path.join(tmp, "symlink.tar")
            with tarfile.open(symlink_path, "w") as archive:
                link = tarfile.TarInfo("paper/secret")
                link.type = tarfile.SYMTYPE
                link.linkname = "../../config_private.py"
                archive.addfile(link)
            self.assertIn(
                "unsafe archive symlink",
                filters.source_tar_safety_error(symlink_path),
            )

    def test_hard_env_policy_recognizes_code_trace_names(self):
        self.assertTrue(filters.is_hard_protected_env("climode"))
        self.assertTrue(filters.is_hard_protected_env("trajactGUI"))
        self.assertTrue(filters.is_hard_protected_env("custom_prompt"))
        self.assertTrue(filters.is_hard_protected_env("promptbox"))
        self.assertTrue(filters.is_hard_protected_env("BuildTranscript"))
        self.assertTrue(filters.is_soft_text_env("algorithmic"))
        self.assertFalse(filters.is_hard_protected_env("algorithmic"))

    def test_verbatim_restore_envs_discovers_declarations_and_dynamic_begins(self):
        tex = r"""
        \newtcblisting{terminalBox}{}
        \begin{customCLITrace}
        click the Launch button
        \end{customCLITrace}
        \begin{algorithmic}
        \State Natural language should still be handled as soft text.
        \end{algorithmic}
        \begin{table*}
        \begin{tabular}{ll}
        English prose table cell & should not be restored as verbatim.
        \end{tabular}
        \end{table*}
        """

        envs = filters.verbatim_restore_envs(tex)

        self.assertIn("terminalBox", envs)
        self.assertIn("customCLITrace", envs)
        self.assertNotIn("algorithmic", envs)
        self.assertNotIn("table*", envs)
        self.assertNotIn("tabular", envs)

    def test_env_vars_extend_policy(self):
        with mock.patch.dict(os.environ, {"PAPER_TRANS_EXTRA_HARD_ENVS": "specialProof"}):
            self.assertTrue(filters.is_hard_protected_env("specialProof"))
            self.assertTrue(filters.is_tracked_env("specialProof"))

    def test_discovered_code_and_benchmark_data_envs_are_protected(self):
        for env in (
            "casecode",
            "strategycode",
            "toolcall",
            "caseresponse",
            "errorspan",
            "normalspan",
            "templatebubble",
            "CCSXML",
            "paperresources",
        ):
            with self.subTest(env=env):
                self.assertTrue(filters.is_dynamic_hard_env(env))
        self.assertTrue(filters.is_hard_protected_env("comment"))

    def test_semantic_source_data_protection_is_instance_scoped(self):
        protected = (
            (
                "tcolorbox",
                r"\begin{tcolorbox}[casebox=yellow!5, title=1. User Query]",
            ),
            (
                "tcolorbox",
                r"\begin{tcolorbox}[promptbox,title={Coarse CoT Template}]",
            ),
            (
                "custombox",
                r"\begin{custombox}[title=Judge Prompt]",
            ),
            (
                "examplebox",
                r"\begin{examplebox}[title={(1) Personality Attribution}]",
            ),
            (
                "casebox",
                r"\begin{casebox}{successbg}{successframe}{成功案例}",
            ),
            (
                "mdframed",
                r"\begin{mdframed}[frametitle={Problem-Solving Prompt}]",
            ),
        )
        for env, opening in protected:
            with self.subTest(env=env):
                self.assertTrue(
                    filters.is_semantic_source_data_opening(env, opening)
                )

        # Environment classes remain translatable unless a concrete instance
        # declares prompt/trace/example/source-data semantics.
        self.assertFalse(filters.is_hard_protected_env("tcolorbox"))
        self.assertFalse(filters.is_semantic_source_data_opening(
            "tcolorbox",
            r"\begin{tcolorbox}[title=Key Insight]",
        ))
        self.assertFalse(filters.is_semantic_source_data_opening(
            "custombox",
            r"\begin{custombox}[title=Main Theorem]",
        ))
        self.assertFalse(filters.is_semantic_source_data_opening(
            "mdframed",
            r"\begin{mdframed}[frametitle={Implementation Details}]",
        ))
        self.assertFalse(filters.is_semantic_source_data_opening(
            "mdframed",
            r"\begin{mdframed}[frametitle={IMO 2025 Problem 1}]",
        ))

    def test_custom_box_question_field_promotes_only_that_instance(self):
        self.assertTrue(filters.is_semantic_source_data_content(
            "custombox",
            r"\textbf{Question:} What is the benchmark answer?",
        ))
        self.assertTrue(filters.is_semantic_source_data_content(
            "custombox",
            r"\textbf{Correct Answer:} The published reference answer.",
        ))
        self.assertTrue(filters.is_semantic_source_data_content(
            "tcolorbox",
            r"\textbf{Task:} Classify the agent trajectory.",
        ))
        self.assertFalse(filters.is_semantic_source_data_content(
            "custombox",
            "This box explains the main theorem in ordinary paper prose.",
        ))
        self.assertFalse(filters.is_semantic_source_data_content(
            "mdframed",
            r"\textbf{Question:} This heading is not a source-data marker here.",
        ))

    def test_strip_llm_translation_artifacts(self):
        text = (
            "正常中文段落。\n"
            "Please provide the section from the English academic paper that you would like me to translate into Chinese.\n"
            "Below is a section from an English academic paper, translated into Chinese:\n"
            "请提供您需要翻译的英文学术论文部分内容。\n"
            "请提供需要翻译的具体英文内容。\n"
            "后续中文段落。"
        )

        stripped, count = filters.strip_llm_translation_artifacts(text)

        self.assertGreaterEqual(count, 4)
        self.assertIn("正常中文段落", stripped)
        self.assertIn("后续中文段落", stripped)
        self.assertNotIn("Please provide", stripped)
        self.assertNotIn("Below is", stripped)
        self.assertNotIn("请提供", stripped)

    def test_strip_llm_translation_artifacts_from_prompt_echoes(self):
        text = (
            "已翻译正文。"
            "Below is the section you provided translated into Chinese. "
            "If you have any specific section you want translated, please provide the text."
            "继续正文。"
            "Certainly! 如果预测的切换相对于参考切换的时间误差小于3帧，则认为该切换成功。"
            "Please provide the section you would like me to translate."
            "尾段。"
        )

        stripped, count = filters.strip_llm_translation_artifacts(text)

        self.assertGreaterEqual(count, 4)
        self.assertIn("已翻译正文", stripped)
        self.assertIn("继续正文", stripped)
        self.assertIn("如果预测的切换", stripped)
        self.assertIn("尾段", stripped)
        self.assertNotIn("Below is the section", stripped)
        self.assertNotIn("specific section", stripped)
        self.assertNotIn("Certainly!", stripped)
        self.assertNotIn("Please provide", stripped)

    def test_strip_serialized_translation_artifacts(self):
        text = (
            "正文。\n"
            '  "translation": "\\\\section{引言}\\\\n伪造内容。"\n'
            '["\\\\section{数据处理}\\\\n伪造内容。"]\n'
            "后文。"
        )

        stripped, count = filters.strip_llm_translation_artifacts(text)

        self.assertEqual(count, 2)
        self.assertIn("正文。", stripped)
        self.assertIn("后文。", stripped)
        self.assertNotIn('"translation"', stripped)
        self.assertNotIn("数据处理", stripped)

    def test_detects_failed_llm_chunk_responses(self):
        self.assertTrue(filters.llm_translation_response_failed(""))
        self.assertTrue(filters.llm_translation_response_failed(
            "[Local Message] 警告，线程7在执行过程中遭遇问题, Traceback：429"
        ))
        self.assertTrue(filters.llm_translation_response_failed(
            "429 Client Error: Too Many Requests"
        ))
        self.assertFalse(filters.llm_translation_response_failed(
            r"\section{方法}我们提出一种新的训练方法。"
        ))
        self.assertTrue(filters.llm_translation_response_quota_failed(
            "insufficient_user_quota: balance $0.005 is insufficient"
        ))
        self.assertTrue(filters.llm_translation_response_quota_failed(
            "Error: API balance is insufficient"
        ))
        self.assertFalse(filters.llm_translation_response_quota_failed(
            "Each order contributes an experience score except after an "
            "insufficient balance failure."
        ))
        self.assertFalse(filters.llm_translation_response_quota_failed(
            "当余额不足时，订单会进入失败状态。"
        ))

    def test_detects_untranslated_llm_chunk_responses(self):
        source = (
            "This paragraph explains the training method and evaluation "
            "protocol used throughout the paper."
        )
        self.assertTrue(filters.llm_translation_response_untranslated(
            source,
            source,
        ))
        self.assertFalse(filters.llm_translation_response_untranslated(
            source,
            "本段解释了全文采用的训练方法和评估协议。",
        ))
        self.assertFalse(filters.llm_translation_response_untranslated(
            r"\section{GPT-4o}",
            r"\section{GPT-4o}",
        ))
        for short_echo in (
            "Similarly, we have",
            "Since we can show",
            "Finally, for this case, we have",
        ):
            with self.subTest(short_echo=short_echo):
                self.assertTrue(
                    filters.llm_translation_response_untranslated(
                        short_echo,
                        short_echo,
                    )
                )

    def test_rejects_mixed_chinese_response_with_english_prose_clause(self):
        source = (
            "The system significantly outperforms independent generators and "
            "the agentic baseline on every benchmark."
        )
        partial = (
            "该系统显著优于独立生成器和 the agentic baseline on "
            "所有基准测试。"
        )

        self.assertTrue(filters.mixed_untranslated_english_clauses(partial))
        self.assertTrue(filters.llm_translation_response_untranslated(
            source,
            partial,
        ))

    def test_mixed_clause_gate_ignores_split_citation_key_tail(self):
        source = (
            "when_cl_requires_learning_2026}. Memory- and state-based methods "
            "carry trajectories forward without changing model parameters."
        )
        response = (
            "when_cl_requires_learning_2026}。基于记忆和状态的方法会保留轨迹，"
            "而不立即修改模型参数。"
        )

        self.assertFalse(filters.mixed_untranslated_english_clauses(response))
        self.assertFalse(filters.llm_translation_response_untranslated(
            source,
            response,
        ))

    def test_literal_display_payload_does_not_hide_surrounding_prose(self):
        payload = "指定文字顶部：Bridges and gardens unfold beside the water. 只允许出现以上指定文字。"
        self.assertTrue(filters.mixed_untranslated_english_clauses(
            "下面这段说明还没有翻译。" + payload
            + "This method improves the accuracy of the model."
        ))
        self.assertTrue(filters.mixed_untranslated_english_clauses(
            "本文讨论指定文字的处理方法。This method improves the accuracy of the model."
        ))

    def test_mixed_clause_gate_keeps_names_quotes_and_code(self):
        source = "This sentence must be translated into Chinese."
        for response in (
            "绘制一张城市海报。指定文字顶部：Bridges and gardens unfold beside the water. 只允许出现以上指定文字，准确渲染。",
            "我们遵循 Values in the Wild 和 LongBench v2 的评估设置。",
            "系统使用 \\textit{first care, then order, then the business of the day} 作为示例。",
            "输入句子为：``Here we see that constraints imposed by GS-EC make it superior than GS-GR in terms of retrieval.''",
            "调用 \\texttt{book_table(restaurant_id, date, time, guests)} 完成操作。",
            r"执行 \cmd{search 'The Joggers band lead singer son of American chemist'} 继续检索。",
            r"Look 任务（即 look\_at\_obj\_in\_light）提升了11.0%。",
            "\\fbresult{score from JSON-schema validation failure on a single field.}",
            "下面规则必须严格执行：Do NOT renumber the documents as 1,2,3,...; use their original ids.\\\\",
        ):
            with self.subTest(response=response):
                self.assertFalse(
                    filters.mixed_untranslated_english_clauses(response)
                )
                self.assertFalse(filters.llm_translation_response_untranslated(
                    source,
                    response,
                ))

    def test_tikz_drawing_fragment_is_not_translation_prose(self):
        drawing = (
            r"\fill[#1!\a] ([shift={(0,24-8*\r)}]path picture bounding box."
            r"south west) rectangle ([shift={(8,32-8*\r)}]"
            r"path picture bounding box.south west);"
        )

        self.assertTrue(filters.is_tikz_drawing_fragment(drawing))
        self.assertFalse(filters.mixed_untranslated_english_clauses(drawing))
        self.assertFalse(
            filters.llm_translation_response_untranslated(drawing, drawing)
        )

    def test_tikz_style_fragment_is_not_rescued_as_prose(self):
        style = (
            "grid42/.style={kcpcell, minimum width=16pt, "
            "minimum height=32pt,"
        )

        self.assertTrue(filters.is_tikz_style_definition_fragment(style))
        self.assertFalse(filters.is_plain_prose_line_for_rescue(style))
        self.assertFalse(
            filters.llm_translation_response_untranslated(style, style)
        )

    def test_terminal_period_keeps_citation_catalog_non_prose(self):
        source = (
            r"\item \textbf{Coding}: DeepSWE~\citep{deepswe}, "
            r"ProgramBench~\citep{programbench}, "
            r"Terminal-Bench~2.1~\citep{terminal}, "
            r"FrontierSWE~\citep{frontier}, "
            r"SWE-Marathon~\citep{marathon}, and "
            r"SciCode~\citep{scicode}."
        )
        response = (
            r"\item \textbf{编码}：DeepSWE~\citep{deepswe}，"
            r"ProgramBench~\citep{programbench}，"
            r"Terminal-Bench~2.1~\citep{terminal}，"
            r"FrontierSWE~\citep{frontier}，"
            r"SWE-Marathon~\citep{marathon}，以及 "
            r"SciCode~\citep{scicode}。"
        )

        self.assertTrue(filters.is_citation_heavy_proper_name_catalog(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_plain_prose_rescue_keeps_math_structure_protected(self):
        self.assertTrue(filters.is_plain_prose_line_for_rescue(
            r"We treat scalar weights $w_i,\hat{w}_i$ as unchanged if"
        ))
        self.assertTrue(filters.is_plain_prose_line_for_rescue(
            "distillation and training efficiency"
        ))
        for protected in (
            r"\begin{equation}",
            r"\section{Related Work}",
            r"\[",
            r"\fill[red] (0,0) rectangle (1,1);",
        ):
            with self.subTest(protected=protected):
                self.assertFalse(
                    filters.is_plain_prose_line_for_rescue(protected)
                )

    def test_rejects_added_chinese_translation_instruction(self):
        instruction = r"不要修改任何LaTeX命令，如\citep 、\emph等保持原样。"
        self.assertEqual(filters.llm_translation_response_invalid(
            "We train agents with verifiable rewards.", "我们用可验证奖励训练智能体。\n\n" + instruction),
            "translation_task_echo")
        self.assertEqual(filters.llm_translation_response_invalid(instruction, instruction), "")

    def test_rejects_added_translation_task_analysis(self):
        instruction = r"阅读：用户要求翻译一段LaTeX片段，保留\citep命令不变。系统提示要求翻译所有自然语言英文单词。"
        self.assertEqual(filters.llm_translation_response_invalid(
            "We collect multilingual data.", instruction + "\n\n我们收集多语言数据。"),
            "translation_task_echo")
        self.assertEqual(filters.llm_translation_response_invalid(instruction, instruction), "")

    def test_rejects_request_to_paste_translation_input(self):
        response = "It looks like the paper section didn't come through; only the instructions arrived. Please paste the LaTeX text you want translated, and I'll translate it into Chinese."
        self.assertEqual(filters.llm_translation_response_invalid("If asked about that person, respond only with:", response), "translation_task_echo")
        self.assertNotEqual(filters.llm_translation_response_invalid(response, response), "translation_task_echo")

    def test_rejects_task_echo_before_merging_prompt_box_chunk(self):
        source = r"""
\begin{tcolorbox}[promptbox,title={Coarse CoT Template}]
\begin{itemize}
\item Follow rule one~\citep{rule_one}.
\item Follow rule two.
\end{itemize}
\end{tcolorbox}
"""
        corrupted = r"""
\section{引言}
深度学习在图像分类任务中取得了显著进展~\citep{invented}。
Classification: Academic Translation
Task: English to Chinese
Language: Chinese
"""

        self.assertEqual(
            filters.llm_translation_response_invalid(source, corrupted),
            "translation_task_echo",
        )

    def test_single_line_code_output_instruction_is_protected_and_bounded(self):
        instructions = (
            (
                "Return only the corrected Python code inside a single "
                r"\promptfence{python} code block."
            ),
            "Then provide your assessment in exactly three lines:",
            r"Then provide your reasoning in an \texttt{<Analysis>} block:",
            (
                "Do not output any additional text outside the "
                r"\texttt{<Analysis>} block and the three classification lines."
            ),
            (
                r"\item Do not output any additional text outside the "
                r"\texttt{<Analysis>}"
            ),
            (
                "You MUST output in this exact format -- no other text "
                "outside the tags:"
            ),
            (
                "Please reason step by step, and put your final answer within "
                r"\texttt{\textbackslash boxed\{\}}."
            ),
        )

        for instruction in instructions:
            with self.subTest(instruction=instruction):
                self.assertTrue(
                    filters.is_inline_prompt_source_data_block(instruction)
                )
                protected, state = (
                    filters.inline_prompt_source_data_line_protected(
                        instruction
                    )
                )
                self.assertTrue(protected)
                self.assertFalse(state["active"])
                next_protected, _ = (
                    filters.inline_prompt_source_data_line_protected(
                        "This ordinary appendix explanation must still be translated.",
                        state,
                    )
                )
                self.assertFalse(next_protected)

    def test_rejects_latex_structure_or_citation_loss_before_merge(self):
        source = r"""
\begin{itemize}
\item Keep the cited rule~\citep{rule_one}.
\item Keep the second rule.
\end{itemize}
"""
        self.assertEqual(
            filters.llm_translation_response_invalid(
                source,
                r"\section{引言}这是一个虚构段落。",
            ),
            "critical_latex_structure_mismatch",
        )
        self.assertEqual(
            filters.llm_translation_response_invalid(
                source,
                r"""\begin{itemize}
\item 保留第一条规则。
\item 保留第二条规则。
\end{itemize}""",
            ),
            "citation_structure_mismatch",
        )

    def test_citation_structure_allows_reordering_but_preserves_multiset(self):
        source = (
            r"VERL~\citep[see][p.~1]{verl} is compared with "
            r"SGLang~\citep{sglang}."
        )
        reordered = (
            r"我们比较 SGLang~\citep{sglang} 与 "
            r"VERL~\citep[see][p.~1]{verl}。"
        )

        self.assertEqual(
            filters.llm_translation_response_invalid(source, reordered),
            "",
        )
        for corrupted in (
            r"仅保留 SGLang~\citep{sglang}。",
            reordered + r" 重复~\citep{sglang}。",
            (
                r"SGLang~\citep{sglang} 与 "
                r"VERL~\citet[see][p.~1]{verl}。"
            ),
            (
                r"SGLang~\citep{sglang} 与 "
                r"VERL~\citep[see][p.~2]{verl}。"
            ),
        ):
            with self.subTest(corrupted=corrupted):
                self.assertEqual(
                    filters.llm_translation_response_invalid(
                        source,
                        corrupted,
                    ),
                    "citation_structure_mismatch",
                )

    def test_citation_structure_allows_translated_optional_note(self):
        source = (
            r"See \citep[Figure 3]{alpha} and "
            r"\citep[Figure~18]{beta}."
        )
        translated = (
            r"见 \citep[图3]{alpha} 与 "
            r"\citep[图18]{beta}。"
        )

        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "",
        )
        self.assertEqual(
            filters.llm_translation_response_invalid(
                source,
                translated.replace("{beta}", "{gamma}"),
            ),
            "citation_structure_mismatch",
        )

    def test_structural_retry_prompt_adds_preservation_instruction(self):
        base = "Translate the paper fragment into Chinese."
        strengthened = filters.translation_retry_system_prompt(
            base,
            "critical_latex_structure_mismatch",
        )

        self.assertIn("preserve every LaTeX command", strengthened)
        self.assertIn("citation keys", strengthened)
        untranslated_prompt = filters.translation_retry_system_prompt(
            base,
            "request_or_untranslated",
        )
        self.assertIn("translate every natural-language English word", untranslated_prompt)
        self.assertEqual(
            filters.translation_retry_system_prompt(
                strengthened,
                "citation_structure_mismatch",
            ),
            strengthened,
        )

    def test_structure_evidence_exposes_later_paragraph_loss(self):
        # This is the shape that made 2606.05553 look harmless in a 180-char
        # preview: the subsection/label and first paragraph matched, while a
        # later paragraph was absent.  The gate must still reject it, and the
        # diagnostic must make the difference immediately visible.
        source = (
            r"\subsection{Evaluation validation\label{sec:judge-agreement}} "
            r"\paragraph{Human-anchored judge plausibility.} First result. "
            r"\paragraph{Cross-judge replication.} Second result."
        )
        response = (
            r"\subsection{评估验证\label{sec:judge-agreement}} "
            r"\paragraph{基于人工的评审合理性。} 第一个结果。"
        )

        self.assertEqual(
            filters.llm_translation_response_invalid(source, response),
            "critical_latex_structure_mismatch",
        )
        evidence = filters.llm_translation_structure_evidence(source, response)
        self.assertEqual(
            evidence["source_commands"],
            ("subsection", "label", "paragraph", "paragraph"),
        )
        self.assertEqual(
            evidence["response_commands"],
            ("subsection", "label", "paragraph"),
        )
        self.assertEqual(evidence["source_citations_only"], ())
        self.assertEqual(evidence["response_citations_only"], ())

    def test_structure_evidence_reports_directional_citation_multiset_diff(self):
        source = r"Prior work~\citep{alpha} and~\citep{beta}."
        response = r"已有工作~\citep{alpha} 和~\citep{gamma}."

        evidence = filters.llm_translation_structure_evidence(source, response)

        self.assertEqual(
            evidence["source_commands"], evidence["response_commands"]
        )
        self.assertEqual(
            evidence["source_citations_only"], ((r"\citep[]{beta}", 1),)
        )
        self.assertEqual(
            evidence["response_citations_only"], ((r"\citep[]{gamma}", 1),)
        )

    def test_normalizes_single_heading_wrapper_around_bare_caption_argument(self):
        source = r"Cold-start Trajectory Generation for \ourmethod{}"
        response = r"\section{针对\ourmethod{}的冷启动轨迹生成}"
        payload = ["translate_zh segment-17", response]

        changed = filters.normalize_llm_translation_payload(
            payload,
            [source],
        )

        self.assertEqual(changed, [0])
        self.assertEqual(payload[1], r"针对\ourmethod{}的冷启动轨迹生成")
        self.assertEqual(
            filters.llm_translation_response_invalid(source, payload[1]),
            "",
        )

    def test_normalizes_one_bare_hallucinated_section_command(self):
        source = (
            r"With TinyLoRA, we can compress the learned policy update to as "
            r"few as one trainable scalar \cite{morris2026learning}. This "
            "extreme parameterization forms the architectural basis."
        )
        response = (
            r"通过 TinyLoRA，我们可以将策略更新压缩到一个可训练标量 "
            r"\cite{morris2026learning}。这种参数化构成了架构基础（第 "
            r"\section）。"
        )

        normalized = filters.normalize_llm_translation_response(source, response)

        self.assertIn("第 章节", normalized)
        self.assertNotIn(r"\section", normalized)
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_bare_heading_normalizer_rejects_multiple_or_real_commands(self):
        source = r"See the section for details."
        multiple = r"见第 \section 和 \subsection。"
        real_source = r"\section{Method}"
        real_response = r"\section"

        self.assertEqual(
            filters.normalize_llm_translation_response(source, multiple),
            multiple,
        )
        self.assertEqual(
            filters.normalize_llm_translation_response(real_source, real_response),
            real_response,
        )

    def test_heading_wrapper_normalizer_rejects_extra_text_or_commands(self):
        source = r"Cold-start Trajectory Generation for \ourmethod{}"
        malicious = (
            r"\section{针对\ourmethod{}的冷启动轨迹生成}"
            "\n额外伪造正文。"
        )
        multiple = (
            r"\section{针对\ourmethod{}的冷启动轨迹生成}"
            r"\subsection{额外标题}"
        )
        lost_citation = r"\section{冷启动轨迹生成}"
        cited_source = source + r"~\citep{cold_start}"

        for value in (malicious, multiple):
            with self.subTest(value=value):
                self.assertEqual(
                    filters.normalize_llm_translation_response(source, value),
                    value,
                )
                self.assertEqual(
                    filters.llm_translation_response_invalid(source, value),
                    "critical_latex_structure_mismatch",
                )
        self.assertEqual(
            filters.normalize_llm_translation_response(
                cited_source,
                lost_citation,
            ),
            lost_citation,
        )

    def test_heading_wrapper_normalizer_never_strips_real_caption_command(self):
        source = r"\caption{Cold-start Trajectory Generation for \ourmethod{}}"
        response = r"\section{针对\ourmethod{}的冷启动轨迹生成}"

        self.assertEqual(
            filters.normalize_llm_translation_response(source, response),
            response,
        )
        self.assertEqual(
            filters.llm_translation_response_invalid(source, response),
            "critical_latex_structure_mismatch",
        )

    def test_short_ref_translation_ignores_reference_key_for_language_ratio(self):
        source = (
            r"Substituting into Eq.~\ref{eq:small_beta_teacher_gain_app} gives"
        )
        translated = r"代入式~\ref{eq:small_beta_teacher_gain_app} 得到"

        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "",
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, translated)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_citation_structure_ignores_equivalent_internal_whitespace(self):
        source = "\\cite{alpha,\nbeta,\ngamma}"
        translated = r"\cite{alpha, beta, gamma}"

        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "",
        )

        self.assertEqual(
            filters.llm_translation_response_invalid(
                r"\citep{alpha,beta, gamma}",
                r"\citep{alpha, beta,gamma}",
            ),
            "",
        )

    def test_bracketed_key_value_options_are_structural_not_untranslated(self):
        options = (
            r"[fontsize=\small, breaklines=true, breakanywhere=true, "
            r"breakindent=2em]"
        )

        self.assertTrue(filters.is_bracketed_key_value_option_list(options))
        self.assertFalse(
            filters.llm_translation_response_untranslated(options, options)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(options, "")
        )

    def test_package_configuration_command_is_structural_not_prose(self):
        command = r"\setlist{itemsep=2pt, topsep=2pt, parsep=0pt, partopsep=0pt}"
        self.assertTrue(
            filters.is_latex_configuration_command_fragment(command)
        )
        self.assertTrue(filters.is_structural_command_data_fragment(command))
        self.assertFalse(
            filters.is_latex_configuration_command_fragment(
                r"\textbf{This is ordinary paper prose.}"
            )
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(command, command)
        )

    def test_nocite_keys_are_structural_not_translation(self):
        value = r"\nocite{liu-etal-2026-ips,wang-etal-2025-reasoning-enhanced,10.1145/3711896.3737195}"
        for source in (value, r"\nocite{*}"):
            self.assertTrue(filters.is_structural_command_data_fragment(source))
            self.assertFalse(filters.llm_translation_response_untranslated(source, source))
        prose = value + " This method improves the results."
        self.assertFalse(filters.is_structural_command_data_fragment(prose))
        self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))
        self.assertTrue(filters.llm_translation_response_untranslated(value, ""))

    def test_html_color_declarations_are_configuration(self):
        value = r"\definecolor{appendixharness}{HTML}{EEEEEE}"
        self.assertTrue(filters.is_latex_configuration_command_fragment(value))
        self.assertFalse(filters.llm_translation_response_untranslated(value, value))
        for bad in (value + " This method improves the results.",
                    r"\definecolor{test}{HTML}{ordinary prose}"):
            self.assertFalse(filters.is_latex_configuration_command_fragment(bad))
        self.assertTrue(filters.llm_translation_response_untranslated(value, ""))

    def test_python_output_comments_preserve_data_and_translate_labels(self):
        source = "# correct\n# good_indexed.values => array([set()], dtype=object)\n# incorrect\n# bad_indexed.values => array([array(5)], dtype=object)"
        translated = source.replace("incorrect", "错误").replace("correct", "正确")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertTrue(filters.llm_translation_response_untranslated(source, source))
        self.assertEqual(filters.llm_translation_response_invalid(source, translated.replace("array(5)", "array(6)")), "protected_source_data_modified")
        prose = "# This method works => the results improve"
        self.assertIn("results improve", filters._natural_language_probe(prose))

    def test_detached_python_assignments_remain_code(self):
        code = "good_indexed, bad_indexed = xr.DataArray([None]), xr.DataArray([None])"
        self.assertTrue(filters.is_structural_command_data_fragment(code))
        self.assertFalse(filters.llm_translation_response_untranslated(code, code))
        for prose in (code + "\nThis paragraph explains the result.", "x = result", "The value x = object is useful."):
            self.assertFalse(filters._is_code_like_environment_fragment(prose))
        indexed = "good_indexed.loc[{'dim_0': 0}] = set()\nbad_indexed.loc[{'dim_0': 0}] = HasValues()\n# correct"
        self.assertTrue(filters.is_structural_command_data_fragment(indexed))

    def test_tcolorbox_definition_preserves_configuration_only(self):
        value = r"\newtcolorbox{navigationprompt}{breakable,colback=promptblue!2!white,boxrule=.55pt,fontupper={\linespread{0.96}\small},before upper={\raggedright}}"
        self.assertTrue(filters.is_latex_configuration_command_fragment(value))
        self.assertFalse(filters.llm_translation_response_untranslated(value, value))
        self.assertTrue(filters.llm_translation_response_untranslated(value, ""))
        for bad in (value + " This paragraph explains navigation.", value[:-1], r"\newtcolorbox{test}{This is ordinary prose}"):
            self.assertFalse(filters.is_latex_configuration_command_fragment(bad))

    def test_colorlet_sequences_are_configuration_not_prose(self):
        value = r"\colorlet{accRankFirst}{accModelBlue!24!white} \colorlet{accRankSecond}{accModelBlue!12!white}"
        self.assertTrue(filters.is_latex_configuration_command_fragment(value))
        self.assertFalse(filters.llm_translation_response_untranslated(value, value))
        for bad in (value + " This method improves accuracy.",
                    r"\colorlet{test}{ordinary prose}"):
            self.assertFalse(filters.is_latex_configuration_command_fragment(bad))
        self.assertTrue(filters.llm_translation_response_untranslated(value, ""))

    def test_counter_assignment_sequences_are_configuration(self):
        command = r"\setcounter{topnumber}{4}\setcounter{dbltopnumber}{4}\setcounter{totalnumber}{6}"
        for value in (command, r"\addtocounter{page}{-1}"):
            self.assertTrue(filters.is_latex_configuration_command_fragment(value))
            self.assertFalse(filters.llm_translation_response_untranslated(value, value))
        for value in (command + " This method improves the results.",
                      r"\setcounter{page}{This is ordinary prose}"):
            self.assertFalse(filters.is_latex_configuration_command_fragment(value))
        self.assertTrue(filters.llm_translation_response_untranslated(command, ""))

    def test_command_only_hook_is_configuration_but_visible_prose_is_not(self):
        command = r"\AddToHook{para/before}[appendix-reserve]{\reservepage}"
        self.assertTrue(filters.is_latex_configuration_command_fragment(command))
        self.assertFalse(filters.llm_translation_response_untranslated(command, command))
        for prose in (
            r"\AddToHook{para/before}{This is visible paper prose.}",
            command + " This explains the results.",
        ):
            self.assertFalse(filters.is_latex_configuration_command_fragment(prose))

    def test_inline_translation_prompt_template_is_source_data(self):
        template = (
            r"Translate the following sentence from English to \{lang\}.\\ "
            r"For example:\\ sentence: Television reports show white smoke "
            r"coming from the plant.\\ translation: \{trans\}"
        )
        self.assertTrue(filters.is_inline_prompt_source_data_block(template))
        self.assertEqual(
            filters.split_translation_structural_units(template),
            [template],
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(template, template)
        )
        state = {}
        first, state = filters.inline_prompt_source_data_line_protected(
            r"Translate the following sentence from English to \{lang\}.",
            state,
        )
        second, state = filters.inline_prompt_source_data_line_protected(
            r"For example: sentence: Television reports show white smoke.",
            state,
        )
        self.assertEqual((first, second), (True, True))

    def test_bracketed_heading_with_reference_is_structural(self):
        heading = r"[Strength and character of Assumption~\ref{ass:approx}]"
        self.assertTrue(filters.is_bracketed_heading_fragment(heading))

    def test_normalize_restores_dropped_leading_paragraph_heading(self):
        source = r"\paragraph{Immediate Reward} we first update the reward."
        response = "我们首先更新奖励。"
        normalized = filters.normalize_llm_translation_response(source, response)
        self.assertTrue(normalized.startswith(r"\paragraph{Immediate Reward}"))
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_email_macro_is_structural_metadata(self):
        source = r"\emailtext{~Email: \{name\}@ornith.ai}"
        response = r"\emailtext{~邮箱：\{name\}@ornith.ai}"
        self.assertTrue(filters.is_structural_command_data_fragment(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_email_href_catalog_is_structural_metadata(self):
        source = (
            r"\href{yukang.cao@ntu.edu.sg}{yukang.cao@ntu.edu.sg}, "
            r"\href{mailto:chenyang.si@nju.edu.cn}{chenyang.si@nju.edu.cn},"
        )
        self.assertTrue(filters.is_structural_command_data_fragment(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_detached_email_catalog_is_exempt_from_translation(self):
        source = (
            "gansiyuan@smail.nju.edu.cn, menglinjian@pjlab.org.cn, "
            "boyanwang@nju.edu.cn"
        )

        self.assertTrue(filters.is_email_catalog_fragment(source))
        self.assertTrue(filters.is_translation_exempt_fragment(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_grouped_email_local_parts_are_metadata_not_prose(self):
        for source in (r"\{yuling.shi, 171263615, xiaodong.gu\}@sjtu.edu.cn \quad",
                       r"{alice,bob}@example.org"):
            with self.subTest(source=source):
                self.assertTrue(filters.is_translation_exempt_fragment(source))
                self.assertFalse(filters.llm_translation_response_untranslated(source, source))
                prose = "Please contact " + source + " for the full report."
                self.assertFalse(filters.is_translation_exempt_fragment(prose))
                self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))

    def test_email_mention_inside_normal_sentence_still_requires_translation(self):
        source = "Please email gansiyuan@smail.nju.edu.cn for the full report."

        self.assertFalse(filters.is_email_catalog_fragment(source))
        self.assertFalse(filters.is_translation_exempt_fragment(source))
        self.assertTrue(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_itemized_machine_configuration_is_not_prose(self):
        value = r"\item total\_train\_epochs: 2 \item actor.path: Qwen/Qwen3-1.7B-Base"
        self.assertTrue(filters.is_identifier_catalog_fragment(value))
        self.assertFalse(filters.llm_translation_response_untranslated(value, value))
        self.assertTrue(filters.llm_translation_response_untranslated(value, ""))
        for prose in (value + " This method improves training.",
                      r"\item result: improved", r"\item actor.path: ordinary prose"):
            self.assertFalse(filters.is_identifier_catalog_fragment(prose))

    def test_detached_identifier_catalog_is_exempt_but_sentence_is_not(self):
        identifier = r"esmfold\_struct\_multi\_scale\_frame\_refinement\_v1"
        sentence = (
            r"We compare esmfold\_struct\_multi\_scale\_frame\_refinement\_v1 "
            "with the baseline."
        )

        self.assertTrue(filters.is_identifier_catalog_fragment(identifier))
        self.assertTrue(filters.is_translation_exempt_fragment(identifier))
        self.assertFalse(
            filters.llm_translation_response_untranslated(identifier, identifier)
        )
        self.assertFalse(filters.is_identifier_catalog_fragment(sentence))
        self.assertFalse(filters.is_translation_exempt_fragment(sentence))
        self.assertTrue(
            filters.llm_translation_response_untranslated(sentence, sentence)
        )

    def test_icml_affiliation_order_metadata_is_exempt(self):
        source = (
            r"\icmlsetaffiliationorder{ntu,ucb,ucsd,vbvr,utokyo,cuhk,umich}"
        )

        self.assertTrue(filters.is_latex_metadata_line(source))
        self.assertTrue(filters.is_translation_exempt_fragment(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_benchmark_name_catalog_is_exempt_but_explanatory_list_is_not(self):
        catalog = "Empty-8x8-v0, DoorKey-8x8-v0, FourRooms-v0, and LavaGapS7-v0"
        prose = "We compare Empty-8x8-v0, DoorKey-8x8-v0, and report results."

        self.assertTrue(filters.is_benchmark_name_catalog(catalog))
        self.assertTrue(filters.is_translation_exempt_fragment(catalog))
        self.assertFalse(
            filters.llm_translation_response_untranslated(catalog, catalog)
        )
        self.assertFalse(filters.is_benchmark_name_catalog(prose))
        self.assertFalse(filters.is_translation_exempt_fragment(prose))
        self.assertTrue(
            filters.llm_translation_response_untranslated(prose, prose)
        )

    def test_person_name_catalog_accepts_terminal_period_only_for_all_names(self):
        names = r"Canmiao Fu, Chen Li, Guohui Zhang, Hubery Yin\textsuperscript{*}, Zhipeng Huang."
        self.assertTrue(filters.is_person_name_catalog(names))
        self.assertFalse(filters.llm_translation_response_untranslated(names, names))
        self.assertTrue(filters.llm_translation_response_untranslated(names, ""))
        mixed = names[:-1] + ", this method improves results."
        self.assertFalse(filters.is_person_name_catalog(mixed))

    def test_translated_contributor_role_preserves_name_payload(self):
        source = r"\role{Pre-training Data}{Seungwook Han, Haolong Jia, Yingquan (Cody) Wu, \underline{Mikhail Yurochkin}}"
        translated = source.replace("Pre-training Data", "预训练数据")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        self.assertFalse(filters.is_translated_heading_proper_name_catalog(source, source))
        self.assertFalse(filters.is_translated_heading_proper_name_catalog(source, translated.replace("Han", "Chen")))
        prose = r"\role{Results}{This method improves results, ordinary prose remains, more prose follows}"
        self.assertFalse(filters.is_translated_heading_proper_name_catalog(prose, prose.replace("Results", "结果")))

    def test_itemized_name_inventory_requires_translated_labels_and_exact_names(self):
        source = r"\item First names: Avel, Bren, Cira. \item Last names: Valemont, Corvane, Mirell."
        translated = source.replace("First names:", "名：").replace("Last names:", "姓：")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        for bad in (source, translated.replace("Bren", "Ben"), translated + r" \item 新增：Avel, Bren, Cira.", "说明 " + translated):
            self.assertFalse(filters.is_translated_heading_proper_name_catalog(source, bad))
        prose = r"\item Results: This method improves results, Ordinary prose remains, More prose follows."
        self.assertFalse(filters.is_translated_heading_proper_name_catalog(prose, prose.replace("Results:", "结果：")))

    def test_translated_contact_prefix_preserves_email_identifiers(self):
        source = r"Technical details: \underline{author@example.org},~\underline{editor@example.net}"
        translated = source.replace("Technical details:", "技术细节：")
        self.assertFalse(filters.llm_translation_response_untranslated(source, translated))
        for bad in (source, translated.replace("技术细节：", ""), translated.replace("author@", "other@"), translated + " This prose remains untranslated."):
            self.assertFalse(filters.is_translated_prefix_proper_name_catalog(source, bad))
        self.assertFalse(filters.is_translated_prefix_proper_name_catalog(source + " Please describe the experiments.", translated))

    def test_person_name_catalog_accepts_natural_conjunction(self):
        source = (
            "Junliang Ye, Guocun Wang, Yansong Qu, Yang Li, "
            "Chunshi Wang, and Kenkun Liu"
        )
        self.assertTrue(filters.is_person_name_catalog(source))
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_normalize_restores_missing_or_extra_citations(self):
        source = r"We report results~\cite{alpha2026} in this section."
        restored = filters.normalize_llm_translation_response(
            source,
            "本节报告结果。",
        )
        self.assertIn(r"\cite{alpha2026}", restored)
        self.assertEqual(
            filters.llm_translation_response_invalid(source, restored),
            "",
        )
        extra = filters.normalize_llm_translation_response(
            "本节报告结果。",
            r"本节报告结果~\cite{invented2026}。",
        )
        self.assertNotIn(r"\cite{invented2026}", extra)

    def test_normalize_restores_empty_citation_payload(self):
        source = (
            r"The Claude family includes Claude~\citep{Claude-Opus-5,"
            r"Claude-Opus-4.6}."
        )
        response = r"Claude 家族包括 和 ~\citep{,}。"

        normalized = filters.normalize_llm_translation_response(source, response)

        self.assertIn(r"\citep{Claude-Opus-5,Claude-Opus-4.6}", normalized)
        self.assertEqual(
            filters.llm_translation_response_invalid(source, normalized),
            "",
        )

    def test_url_cleanup_preserves_citation_after_footnote_url(self):
        source = (
            r"We use the official prompts~\footnote{https://example.com/path} "
            r"of BBH~\cite{suzgun2022challengingbbh}."
        )
        translated = (
            r"我们使用官方提示~\footnote{https://example.com/path}，"
            r"并参考 BBH~\cite{suzgun2022challengingbbh}。"
        )
        self.assertEqual(
            filters.llm_translation_response_invalid(source, translated),
            "",
        )

    def test_final_output_directive_is_source_data(self):
        directive = r"Your final output must be \emph{strictly} one of the following:"
        self.assertTrue(filters.is_inline_prompt_source_data_block(directive))
        self.assertFalse(
            filters.llm_translation_response_untranslated(directive, directive)
        )

    def test_math_and_compiler_commands_are_structural(self):
        math = r"\Delta_{\text{tool}} = \text{Score}_{\text{with tools}} - \text{Score}_{\text{no tools}}"
        command = r"g++ -std=c++20 -O2 -o code.exe code.cpp"
        java_command = r"java -XX:+UseSerialGC -Xmx544m Main"
        self.assertTrue(filters.is_pure_latex_math_fragment(math))
        self.assertTrue(filters.is_structural_command_data_fragment(command))
        self.assertTrue(filters.is_structural_command_data_fragment(java_command))
        self.assertFalse(filters.llm_translation_response_untranslated(math, math))
        self.assertFalse(filters.llm_translation_response_untranslated(command, command))

    def test_custom_input_command_with_path_is_structural(self):
        source = r"\inputwithdeltacolors{tables/ablation_tables}"

        self.assertTrue(filters.is_structural_input_command_fragment(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_grader_prompt_and_question_preamble_are_source_data(self):
        grader = (
            "You are a strict grader. Below you are given the problem, the student's "
            "answer, and the reference answer. Please determine whether the answer is correct."
        )
        preamble = "The question prompt is structured as follows, with a deliberate trailing space after the final period:"
        self.assertTrue(filters.is_inline_prompt_source_data_block(grader))
        self.assertTrue(filters.is_inline_prompt_source_data_block(preamble))
        self.assertFalse(filters.llm_translation_response_untranslated(grader, grader))

    def test_inline_template_directive_lines_are_structural(self):
        for source in (
            "Fill the exact template containing Answer, Conclusion, and Future Outlook fields.",
            "Exclude every word in the supplied forbidden list.",
            "End with the exact supplied phrase and place nothing after it.",
        ):
            with self.subTest(source=source):
                self.assertTrue(filters.is_inline_prompt_source_data_block(source))
                self.assertFalse(
                    filters.llm_translation_response_untranslated(source, source)
                )

    def test_code_inside_latex_box_is_structural(self):
        source = (
            r"\begin{componentbox}{Dynamic Branching on Outcome ($g$)} "
            r"class BranchOnOutcome(Link): "
            r"def modify_transition(self, state): return state "
            r"\end{componentbox}"
        )
        continuation = (
            'stdout = "bash: pytest: command not found\\n" '
            "return EnvResponse(observation=Observation(text=stdout, "
            "data=raw_response.observation.data), reward=raw_response.reward)"
        )

        for fragment in (source, continuation):
            with self.subTest(fragment=fragment):
                self.assertTrue(filters.is_structural_command_data_fragment(fragment))
                self.assertFalse(
                    filters.llm_translation_response_untranslated(fragment, fragment)
                )

    def test_marked_acronym_expansion_is_not_mixed_prose(self):
        source = (
            r"\textbf{MileGPO} (\underline{M}ilestone "
            r"\underline{I}nference \underline{L}earning "
            r"\underline{E}valuation)"
        )

        self.assertEqual(filters.mixed_untranslated_english_clauses(source), [])
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_multiline_verbatim_input_stays_one_structural_unit(self):
        lines = (
            r"\VerbatimInput[",
            r"  fontsize=\scriptsize,",
            r"  breaklines=true, breakanywhere=true, breaksymbolleft={}",
            r"]{sections/prompts/openmleevo_draft_prompt.txt}",
            "This ordinary English sentence must remain translatable.",
        )
        state = {}
        protected = []
        for line in lines:
            is_protected, state = filters.structural_input_command_line_protected(
                line,
                state,
            )
            protected.append(is_protected)
        self.assertEqual(protected, [True, True, True, True, False])
        self.assertFalse(state)
        self.assertTrue(filters.is_structural_input_command_fragment(lines[0]))

    def test_affiliation_metadata_is_structural_but_sentence_is_not(self):
        affiliation = r"\textsuperscript{1} Horizon Research, Frontis.AI \quad"
        sentence = r"\textsuperscript{1} The proposed method improves robustness."
        self.assertTrue(filters.is_affiliation_metadata_fragment(affiliation))
        self.assertFalse(filters.is_affiliation_metadata_fragment(sentence))
        self.assertFalse(
            filters.llm_translation_response_untranslated(affiliation, affiliation)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(sentence, sentence)
        )

    def test_opaque_graphics_and_prompt_units_are_not_translation_chunks(self):
        graphics = r"{figures/skywork_primary4_random_alignment_ppl.png}"
        prompt_lines = (
            r"\prompttext{You answer questions based on chat history.",
            r"Reply with a short phrase only.}",
        )
        self.assertTrue(filters.is_graphics_path_fragment(graphics))
        self.assertFalse(
            filters.llm_translation_response_untranslated(graphics, graphics)
        )
        state = {}
        protected = []
        for line in prompt_lines:
            is_protected, state = filters.structural_input_command_line_protected(
                line,
                state,
            )
            protected.append(is_protected)
        self.assertEqual(protected, [True, True])
        self.assertFalse(state)

    def test_formatting_label_is_structural_but_sentence_is_not(self):
        label = r"\textcolor{deftgenorange}{\textbf{DEFT $+$ RLVR}}"
        sentence = r"\textbf{The proposed method improves robustness.}"
        self.assertTrue(filters.is_formatting_label_fragment(label))
        self.assertFalse(filters.is_formatting_label_fragment(sentence))
        self.assertFalse(
            filters.llm_translation_response_untranslated(label, label)
        )

    def test_prompt_template_markers_are_protected_without_hiding_normal_prose(self):
        state = {}
        first, state = filters.inline_prompt_source_data_line_protected(
            'COMPRESS_PROMPT_TEMPLATE = """You are presented with a section.',
            state,
        )
        middle, state = filters.inline_prompt_source_data_line_protected(
            'Also write a one-line Memory Summary describing progress.',
            state,
        )
        closing, state = filters.inline_prompt_source_data_line_protected(
            r"\end{tcolorbox}",
            state,
        )
        self.assertTrue(first)
        self.assertTrue(middle)
        self.assertTrue(closing)
        self.assertFalse(state.get("active"))
        self.assertFalse(
            filters.llm_translation_response_untranslated(
                r"\underline{\texttt{M}}ulti-structure \underline{\texttt{E}}vidence",
                r"\underline{\texttt{M}}ulti-structure \underline{\texttt{E}}vidence",
            )
        )

    def test_unbalanced_short_tex_fragment_is_structural(self):
        fragment = r"\emph{what the retrieved previews contain}}"
        self.assertTrue(filters.is_unbalanced_latex_fragment(fragment))
        self.assertFalse(
            filters.llm_translation_response_untranslated(fragment, fragment)
        )

    def test_splitter_detached_tcolorbox_options_are_structural(self):
        fragments = (
            (
                r"colback=gray!5, colframe=gray!55!black, boxrule=0.4pt, "
                r"arc=2pt, left=4pt, right=4pt, top=3pt, bottom=3pt,"
            ),
            (
                r"colback=gray!5, colframe=gray!55!black, boxrule=0.4pt, "
                r"arc=2pt, left=4pt, right=4pt, top=3pt, bottom=3pt, "
                r"breakable, fonttitle=\bfseries, title={#1}}"
            ),
        )

        for options in fragments:
            with self.subTest(options=options):
                self.assertTrue(filters.is_latex_key_value_option_list(options))
                self.assertFalse(
                    filters.llm_translation_response_untranslated(options, options)
                )

    def test_unbracketed_option_like_prose_still_requires_translation(self):
        prose = (
            "method=This ordinary English sentence explains the evaluation, "
            "mode=true, enabled"
        )

        self.assertFalse(filters.is_latex_key_value_option_list(prose))
        self.assertTrue(
            filters.llm_translation_response_untranslated(prose, prose)
        )

    def test_tcolorbox_layout_option_tail_with_nested_shifts_is_structural(self):
        options = (
            "center, arc=0mm, boxrule=1pt, colback=blue!6!white, "
            "colframe=black, colbacktitle=black, "
            "attach boxed title to top left={yshift=-0.1in,xshift=0.15in}, "
            "boxed title style={boxrule=0pt}"
        )

        self.assertTrue(filters.is_latex_key_value_option_list(options))
        self.assertFalse(
            filters.llm_translation_response_untranslated(options, options)
        )

    def test_detached_style_option_tail_is_structural(self):
        fragment = "title={#1}, attach boxed title to top left={ xshift=8pt, yshift=-8pt"

        self.assertTrue(filters.is_latex_key_value_option_list(fragment))
        self.assertFalse(
            filters.llm_translation_response_untranslated(fragment, fragment)
        )

    def test_pure_latex_math_fragments_are_structural(self):
        fragments = (
            r"\text{Softmax}^*\left(\frac{\mathbf{Q}_t^{(l)}\left(\mathbf{P}^{(l)}_t\mathbf{W}_K^{(l)}\right)^\top}{\sqrt{d_k}}\right)&\text{Softmax}^*(\mathbf{Q}_t^{(l)})",
            r"\mathbf{\Lambda}_{\text{orig}}=\text{diag}\left(\mathbf{z}_{\text{orig}}\oslash(\mathbf{z}_{\text{orig}}+\mathbf{z}_{\text{mem}})\right),\quad\mathbf{\Lambda}_{mem}.",
            r"\check{\mathbf{A}}^{(l)}_t=\text{diag}\left(\text{Sim}(\mathbf{Q}_t^{(l)},\mathbf{P}^{(l)}_t\mathbf{W}_K^{(l)})\cdot\mathbf{1}\right)^{-1}\text{Sim}(\mathbf{Q}_t^{(l)})",
        )

        for fragment in fragments:
            with self.subTest(fragment=fragment):
                self.assertTrue(filters.is_pure_latex_math_fragment(fragment))
                self.assertFalse(
                    filters.llm_translation_response_untranslated(fragment, fragment)
                )

    def test_math_with_explanatory_prose_still_requires_translation(self):
        prose = (
            r"\mathbf{x}=\text{normalize}(\mathbf{z}),\quad "
            r"\text{where the vector is normalized with the observed norm}"
        )

        self.assertFalse(filters.is_pure_latex_math_fragment(prose))
        self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))

    def test_http_endpoint_catalog_is_structural(self):
        endpoints = (
            r"GET /api/search?q=CO2+reduction\\ GET "
            r"/api/claims/\{claim\_id\}\\ GET "
            r"/api/claims/\{claim\_id\}/neighborhood\\ GET "
            r"/api/sources/\{doi\}"
        )

        self.assertTrue(filters.is_http_endpoint_catalog(endpoints))
        self.assertFalse(
            filters.llm_translation_response_untranslated(endpoints, endpoints)
        )

    def test_http_endpoint_explanation_still_requires_translation(self):
        prose = "Use GET /api/search and POST /api/claims to query the service."

        self.assertFalse(filters.is_http_endpoint_catalog(prose))
        self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))

    def test_detached_citation_key_list_is_structural(self):
        keys = (
            "{anthropic_claude_use,openai_operator,google_gemini_cu,"
            "sager2026comprehensive,zhou2026colorbrowseragent,"
            "zheng2026code2world}"
        )

        self.assertTrue(filters.is_detached_citation_key_list(keys))
        self.assertFalse(
            filters.llm_translation_response_untranslated(keys, keys)
        )

    def test_braced_comma_prose_is_not_a_citation_key_list(self):
        prose = "{this ordinary prose, needs translation, today}"

        self.assertFalse(filters.is_detached_citation_key_list(prose))
        self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))

    def test_dynamic_tex_include_target_detection(self):
        self.assertTrue(filters.is_dynamic_tex_include_target(r"\relatedworkfile"))
        self.assertTrue(filters.is_dynamic_tex_include_target("sections/#1"))
        self.assertFalse(filters.is_dynamic_tex_include_target("sections/related"))

    def test_bracketed_english_prose_is_not_misclassified_as_options(self):
        prose_label = (
            "[This English prose label explains the complete evaluation "
            "procedure used for every benchmark.]"
        )
        prose_value = (
            "[label=This English prose should remain translated in the paper, "
            "mode=true]"
        )

        for value in (prose_label, prose_value):
            with self.subTest(value=value):
                self.assertFalse(
                    filters.is_bracketed_key_value_option_list(value)
                )
                self.assertTrue(
                    filters.llm_translation_response_untranslated(value, value)
                )

    def test_untranslated_check_allows_citation_backed_name_catalog(self):
        catalog = (
            r"Qwen2.5-Omni-7B~\citep{qwen2.5omni}, "
            r"Step-Audio-2-mini~\citep{stepaudio2}, "
            r"Voxtral-Mini-3B~\citep{voxtral}, "
            r"Kimi-Audio-7B~\citep{Kimi-Audio}, "
            r"Gemini-3-Flash~\citep{}, "
            r"Seed-ASR~\citep{seedasr}, "
        )

        self.assertTrue(
            filters.is_citation_heavy_proper_name_catalog(catalog)
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(catalog, catalog)
        )
        for fragment in (
            (
                r"Qwen2.5-Omni-7B~\citep{qwen2.5omni}, "
                r"Step-Audio-2-mini~\citep{stepaudio2}, "
                r"Voxtral-Mini-3B~\citep{voxtral}, "
            ),
            (
                r"Kimi-Audio-7B~\citep{Kimi-Audio}, "
                r"Gemini-3-Flash~\citep{}, Seed-ASR~\citep{seedasr},"
            ),
        ):
            with self.subTest(fragment=fragment):
                self.assertTrue(
                    filters.is_citation_heavy_proper_name_catalog(fragment)
                )
                self.assertFalse(
                    filters.llm_translation_response_untranslated(
                        fragment,
                        fragment,
                    )
                )
        connector_catalog = (
            r"PerceptionBench~\citep{perceptionbench}, "
            r"Video-MME~\citep{videomme}, MMVU~\citep{mmvu}, and"
        )
        self.assertTrue(
            filters.is_citation_heavy_proper_name_catalog(
                connector_catalog
            )
        )

    def test_citation_catalog_check_does_not_hide_explanatory_prose(self):
        prose = (
            r"This study compares Qwen-Omni~\citep{qwen}, "
            r"Step-Audio~\citep{step}, Voxtral~\citep{voxtral}, and "
            r"Kimi-Audio~\citep{kimi} across difficult speech benchmarks."
        )

        self.assertFalse(
            filters.is_citation_heavy_proper_name_catalog(prose)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(prose, prose)
        )

    def test_short_and_version_only_citation_catalogs_are_structural(self):
        fragments = (
            r"\citep{anthropic2026claudeopus48}, GPT-5.6 Sol "
            r"\citep{openai2026gpt56}, Gemini 3.5 Flash",
            r"{OSWorld-G-Refined}~\citep{osworld_g}, and "
            r"UI-Vision~\citep{ui_vision}.",
            r"2.0~\citep{terminalbench}, Claw-Eval~\citep{claweval}, "
            r"BFCL-v4~\citep{bfcl}, SkillsBench~\citep{skillsbench}, and",
        )

        for fragment in fragments:
            with self.subTest(fragment=fragment):
                self.assertTrue(
                    filters.is_citation_heavy_proper_name_catalog(fragment)
                )
                self.assertFalse(
                    filters.llm_translation_response_untranslated(
                        fragment,
                        fragment,
                    )
                )

    def test_translated_heading_allows_proper_name_catalog_tail(self):
        source = (
            r"\paragraph{Third-party results} GDPval-AA v2, AA-Briefcase, "
            r"$\tau^3$-Banking, Harvey Lab-AA, APEX-Agents, SciCode,"
        )
        response = (
            r"\paragraph{第三方结果} GDPval-AA v2，AA-Briefcase，"
            r"$\tau^3$-Banking，Harvey Lab-AA，APEX-Agents，SciCode，"
        )

        self.assertTrue(
            filters.is_translated_heading_proper_name_catalog(
                source,
                response,
            )
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_translated_heading_catalog_does_not_hide_explanatory_tail(self):
        source = (
            r"\paragraph{Results} Our method compares Alpha, Beta, Gamma, "
            r"Delta, and Epsilon across difficult benchmarks."
        )
        response = (
            r"\paragraph{结果} Our method compares Alpha, Beta, Gamma, "
            r"Delta, and Epsilon across difficult benchmarks."
        )

        self.assertFalse(
            filters.is_translated_heading_proper_name_catalog(
                source,
                response,
            )
        )

    def test_translated_prefix_allows_cited_proper_name_catalog(self):
        source = (
            r"efforts including UI-TARS \citep{uitars}, DART-GUI "
            r"\citep{li2025dart}, OpenCUA \citep{opencua}, UltraCUA"
        )
        response = (
            r"努力包括 UI-TARS \citep{uitars}、DART-GUI "
            r"\citep{li2025dart}、OpenCUA \citep{opencua}、UltraCUA"
        )

        self.assertTrue(
            filters.is_translated_prefix_proper_name_catalog(source, response)
        )
        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_translated_prefix_catalog_rejects_remaining_english_clause(self):
        source = (
            r"efforts including UI-TARS \citep{uitars}, DART-GUI "
            r"\citep{li2025dart}, OpenCUA \citep{opencua} because it works"
        )
        response = (
            r"相关工作包括 UI-TARS \citep{uitars}、DART-GUI "
            r"\citep{li2025dart}、OpenCUA \citep{opencua} because it works"
        )

        self.assertFalse(
            filters.is_translated_prefix_proper_name_catalog(source, response)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(source, response)
        )
        self.assertTrue(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_untranslated_check_ignores_technical_version_footnote(self):
        source = (
            r"\footnote{Nemotron-Cascade-2:vLLM-0.17.2rc1.dev148+"
            r"g47b7af0d8.cu128 ; DeepSeek-V3.2-Speciale: "
            r"vLLM-v0.20-CUDA12.9.}. We"
        )
        response = (
            r"\footnote{Nemotron-Cascade-2:vLLM-0.17.2rc1.dev148+"
            r"g47b7af0d8.cu128 ; DeepSeek-V3.2-Speciale: "
            r"vLLM-v0.20-CUDA12.9.}。我们"
        )

        self.assertFalse(
            filters.llm_translation_response_untranslated(source, response)
        )

    def test_untranslated_check_keeps_natural_language_footnote(self):
        source = (
            r"\footnote{This ordinary explanatory footnote remains natural "
            r"language prose and must be translated by the model.}"
        )

        self.assertTrue(
            filters.llm_translation_response_untranslated(source, source)
        )

    def test_untranslated_check_ignores_upstream_english_prompt(self):
        prompt = (
            "Below is a section from an English academic paper, translate it "
            "into Chinese. Do not modify any latex command. "
            "Answer me only with the translated text:\n\n"
            r"\section{GPT-4o}"
        )
        self.assertEqual(
            filters.extract_translation_fragment(prompt),
            r"\section{GPT-4o}",
        )
        self.assertFalse(filters.llm_translation_response_untranslated(
            prompt,
            r"\section{GPT-4o}",
        ))
        structural = (
            r"\begin{tcolorbox}[colback=gray!5, colframe=gray!60, "
            r"boxrule=0.4pt, left=4pt, right=4pt, top=2pt, bottom=2pt]"
        )
        self.assertFalse(filters.llm_translation_response_untranslated(
            structural,
            structural,
        ))
        item_label = (
            r"\item[This English prose explains the complete evaluation "
            r"procedure used for every benchmark.]"
        )
        self.assertTrue(filters.llm_translation_response_untranslated(
            item_label,
            item_label,
        ))
        code_list = (
            r"\texttt{get\_weather(location, units)}, "
            r"\texttt{book\_table(restaurant\_id, date, time, guests)}, "
            r"\texttt{check\_schedule(user\_email, date)}"
        )
        self.assertFalse(filters.llm_translation_response_untranslated(
            code_list,
            code_list,
        ))
        url_line = (
            r"L1: URL: https://media.example.com/connector?cmd=file\&target="
            r"v1\_XFNjaGVkdWxlc1xUUl9sb25nX3BheWxvYWQ="
        )
        self.assertFalse(filters.llm_translation_response_untranslated(
            url_line,
            url_line,
        ))
        json_code = (
            r'\smalltt{\{"query": "three albums", "topn": 10, '
            r'"source": "news"\}}'
        )
        self.assertFalse(filters.llm_translation_response_untranslated(
            json_code,
            json_code,
        ))

    def test_coalesces_adjacent_translation_fragments(self):
        fragments = [
            ("First sentence. ", False),
            ("Second sentence.\n", False),
            (r"\begin{equation}", True),
            ("\n", True),
            ("Following paragraph.", False),
        ]

        merged = filters.coalesce_translation_fragments(fragments)

        self.assertEqual(merged, [
            ("First sentence. Second sentence.\n", False),
            (r"\begin{equation}" "\n", True),
            ("Following paragraph.", False),
        ])

    def test_default_coalescer_does_not_create_oversized_request(self):
        merged = filters.coalesce_translation_fragments([
            ("A" * 1300, False),
            ("B" * 1300, False),
        ])

        self.assertEqual(merged, [
            ("A" * 1300, False),
            ("B" * 1300, False),
        ])

    def test_headings_force_distinct_translation_units(self):
        source = (
            r"\subsection{Validation} Intro text. "
            r"\paragraph{Human study.} First result~\ref{tab:first}. "
            r"\paragraph{Agreement.} Second result~\ref{tab:second}."
        )
        units = filters.split_translation_structural_units(source)
        merged = filters.coalesce_translation_fragments([
            (unit, False) for unit in units
        ])

        self.assertEqual(len(units), 6)
        self.assertEqual(len(merged), 6)
        self.assertTrue(units[2].startswith(r"\paragraph"))
        self.assertNotIn(r"\ref{tab:first}", units[2])
        self.assertIn("First result", units[3])
        self.assertIn(r"\ref{tab:first}", units[3])
        self.assertIn(r"\ref{tab:second}", units[5])

    def test_heading_argument_split_keeps_balanced_nested_commands(self):
        source = r"\paragraph{A result~\citep{smith2026}.} The body follows."

        units = filters.split_translation_structural_units(source)

        self.assertEqual(units[0], r"\paragraph{A result~\citep{smith2026}.}")
        self.assertEqual(units[1], " The body follows.")

    def test_xelatex_aaai_affiliation_fallback_is_idempotent(self):
        source = (
            r"\documentclass{article}" "\n"
            r"\usepackage[preprint]{aaai2027}" "\n"
            r"\begin{document}" "\n"
            r"\affiliations{}" "\n"
            r"\maketitle"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(source)
        again, second_count = filters.add_xelatex_compatibility_fallbacks(fixed)

        self.assertEqual(count, 1)
        self.assertEqual(second_count, 0)
        self.assertEqual(again, fixed)
        self.assertIn(r"\providecommand{\aaai@affiliations}{}", fixed)

    def test_xelatex_fallback_normalizes_unavailable_ctex_fontset(self):
        source = r"\documentclass[fontset=windows,UTF8]{article}"

        fixed, count = filters.add_xelatex_compatibility_fallbacks(source)
        again, second_count = filters.add_xelatex_compatibility_fallbacks(fixed)

        self.assertEqual(count, 1)
        self.assertEqual(second_count, 0)
        self.assertEqual(again, fixed)
        self.assertIn(r"fontset=fandol", fixed)
        self.assertNotIn(r"fontset=windows", fixed)

    def test_structure_dense_prose_uses_normal_first_pass_limit(self):
        citations = (
            r"Prior work \cite{a}, \citep{b}, and \citet{c} motivates this."
        )
        references = (
            r"Compare \ref{tab:first} with \ref{tab:second} in our study."
        )

        self.assertEqual(
            filters.recommended_translation_chunk_limit(citations),
            1500,
        )
        self.assertEqual(
            filters.recommended_translation_chunk_limit(references),
            2400,
        )
        self.assertEqual(
            filters.recommended_translation_chunk_limit(
                "Ordinary prose without structural references."
            ),
            2400,
        )
        dense_fragments = [
            ("A" * 120 + r"\cite{a}\cite{b}", False),
            ("B" * 120 + r"\cite{c}", False),
        ]
        self.assertEqual(len(filters.coalesce_translation_fragments(dense_fragments)), 1)

    def test_adaptive_retry_subdivides_only_a_proven_bad_chunk(self):
        source = (
            "This is a long evidence-backed discussion of the method "
            + r"\cite{alpha} "
            + "and its evaluation protocol. " * 40
            + r"The final comparison follows prior work \cite{beta}."
        )

        parts = filters.adaptive_translation_retry_fragments(source)

        self.assertEqual("".join(parts), source)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(part) <= 480 for part in parts))

    def test_final_fragment_limit_rechecks_after_intermediate_merge(self):
        source = (
            "Automatic speech recognition has evolved rapidly. "
            r"Models~\citep{qwen3-asr} perform well on benchmarks "
            r"such as LibriSpeech~\citep{librispeech}. "
            r"Audio-language models~\citep{qwen3-omni} also support "
            r"reasoning-based correction~\citep{reasoningforasr}."
        )
        bounded = filters.enforce_translation_fragment_limits([
            (source, False),
        ])

        self.assertEqual("".join(text for text, _ in bounded), source)
        self.assertEqual(len(bounded), 1)
        self.assertTrue(all(not preserve for _, preserve in bounded))
        self.assertTrue(all(
            len(text) <= filters.recommended_translation_chunk_limit(text)
            for text, _ in bounded
        ))

    def test_final_fragment_limit_preserves_whitespace_tail(self):
        bounded = filters.enforce_translation_fragment_limits([
            ("\n", False),
        ])

        self.assertEqual("".join(text for text, _ in bounded), "\n")
        self.assertTrue(bounded[-1][1])
        self.assertFalse(bounded[-1][0].strip())

    def test_coalescer_forces_pure_option_list_to_preserve(self):
        options = (
            r"[fontsize=\small, breaklines=true, breakanywhere=true, "
            r"breakindent=2em]"
        )
        prose = "This ordinary English sentence still needs translation."

        merged = filters.coalesce_translation_fragments([
            (options, False),
            (prose, False),
        ])

        self.assertEqual(merged, [
            (options, True),
            (prose, False),
        ])

    def test_coalesces_whitespace_between_prose_with_size_cap(self):
        fragments = [
            ("First prose sentence.", False),
            ("\n", True),
            ("Second prose sentence.", False),
            (r"\begin{equation}", True),
            ("A" * 40, False),
            ("B" * 40, False),
        ]

        merged = filters.coalesce_translation_fragments(
            fragments,
            max_translate_chars=60,
        )

        self.assertEqual(merged[:2], [
            ("First prose sentence.\nSecond prose sentence.", False),
            (r"\begin{equation}", True),
        ])
        self.assertEqual(merged[-3:], [
            (r"\begin{equation}", True),
            ("A" * 40, False),
            ("B" * 40, False),
        ])

    def test_absorbs_short_citation_prose_into_neighboring_translation(self):
        fragments = [
            ("Prior work explains the main result", False),
            (r" \cite{alpha}, including ", True),
            ("the strongest baseline.", False),
            (r"\section{Method}", True),
        ]

        absorbed = filters.coalesce_translation_fragments(
            filters.absorb_short_prose_bridges(fragments)
        )

        self.assertEqual(absorbed, [
            (
                r"Prior work explains the main result \cite{alpha}, including "
                "the strongest baseline.",
                False,
            ),
            (r"\section{Method}", True),
        ])

    def test_absorbs_citation_fragments_split_inside_key_list(self):
        fragments = [
            ("Previous translated prose ", False),
            ("\\cite{alpha,\n", True),
            ("beta}. Recent work studies scaling recipes and ", False),
            ("distillation efficiency \\cite{gamma,\n", True),
            ("delta}. These accounts characterize the method.", False),
        ]

        absorbed = filters.coalesce_translation_fragments(
            filters.absorb_short_prose_bridges(fragments)
        )

        self.assertTrue(all(not preserve for _, preserve in absorbed))
        combined = "".join(text for text, _ in absorbed)
        self.assertIn("\\cite{alpha,\nbeta}", combined)
        self.assertIn("\\cite{gamma,\ndelta}", combined)
        self.assertFalse(any(
            text.rstrip().endswith(("alpha,", "gamma,"))
            for text, _ in absorbed
        ))

    def test_citation_bridge_respects_normal_request_limit(self):
        fragments = [
            ("A" * 330, False),
            (r" \cite{alpha}, including ", True),
            ("B" * 330 + r" \cite{beta}\cite{gamma}", False),
        ]

        absorbed = filters.absorb_short_prose_bridges(fragments)

        self.assertEqual(len(absorbed), 2)
        coalesced = filters.coalesce_translation_fragments(absorbed)
        self.assertEqual(len(coalesced), 1)
        self.assertLessEqual(
            len(coalesced[0][0]),
            filters.recommended_translation_chunk_limit(coalesced[0][0]),
        )

    def test_short_prose_bridge_keeps_structural_or_overflow_fragments(self):
        structural = r"\end{abstract} including"
        fragments = [
            ("A" * 20, False),
            (structural, True),
            ("following prose", False),
        ]

        self.assertEqual(
            filters.absorb_short_prose_bridges(fragments, max_translate_chars=25),
            fragments,
        )

    def test_bounded_splitter_keeps_paren_and_bracket_math_balanced(self):
        line = (
            "A" * 220
            + r" \(\text{inside. math; stays together}\) "
            + "B" * 220
            + ". "
            + "C" * 220
            + r" \[\text{display. math; stays together}\] "
            + "D" * 220
        )

        parts = filters.split_translation_line_bounded(
            line,
            max_translate_chars=360,
            min_sentence_chars=120,
        )

        self.assertEqual("".join(parts), line)
        self.assertGreater(len(parts), 2)
        for part in parts:
            self.assertEqual(part.count(r"\("), part.count(r"\)"))
            self.assertEqual(part.count(r"\["), part.count(r"\]"))

    def test_bounded_splitter_caps_unpunctuated_prose(self):
        for line in (
            ("ordinaryword " * 500).strip(),
            "A" * 5000,
        ):
            with self.subTest(has_spaces=" " in line):
                parts = filters.split_translation_line_bounded(
                    line,
                    max_translate_chars=600,
                )
                self.assertEqual("".join(parts), line)
                self.assertGreater(len(parts), 1)
                self.assertTrue(all(len(part) <= 600 for part in parts))

    def test_package_macro_definitions_share_the_cjk_delimiter_repair(self):
        definitions = r"\newcommand{\method}{Method} \newcommand{\arg}[1]{#1}"
        source = r"\method下运行，\arg中文，\unknown未定义。"
        fixed, count = filters.separate_custom_macro_cjk_glue(source, definitions)
        self.assertGreater(count, 0)
        self.assertIn(r"\method 下运行", fixed)
        self.assertIn(r"\arg中文", fixed)
        self.assertIn(r"\unknown未定义", fixed)
        self.assertEqual(filters.separate_custom_macro_cjk_glue(fixed, definitions), (fixed, 0))

    def test_separate_custom_macro_cjk_glue(self):
        text = (
            r"\newcommand{\methodshort}{Data2Story}" "\n"
            r"\newcommand{\method}{Data Journalist Agent}" "\n"
            r"\newcommand{\yespart}{\ding{51}}" "\n"
            r"\newcommand{\witharg}[1]{#1}" "\n"
            r"\methodshort\并非默认使用纯文本。" "\n"
            r"\methodshort\，这些示例被选取。" "\n"
            r"\method\进行了评估。" "\n"
            r"\yespart标记部分代码。" "\n"
            r"\witharg中文不应改。"
        )

        fixed, count = filters.separate_custom_macro_cjk_glue(text)

        self.assertEqual(count, 4)
        self.assertIn(r"\methodshort 并非", fixed)
        self.assertIn(r"\methodshort ，", fixed)
        self.assertIn(r"\yespart 标记", fixed)
        self.assertIn(r"\witharg中文", fixed)

    def test_separate_builtin_layout_command_from_ascii_prose(self):
        text = (
            r"\parFrom (A)-(C), the result follows." "\n"
            r"\noindentThis paragraph is retained." "\n"
            r"\smallskipNext paragraph." "\n"
            r"\par在我们的情形中，结论成立。" "\n"
            r"\small随着规模增加，误差下降。" "\n"
            r"\parTherefore\par"
        )

        fixed, count = filters.separate_builtin_layout_ascii_glue(text)

        self.assertEqual(count, 6)
        self.assertIn(r"\par From (A)-(C)", fixed)
        self.assertIn(r"\noindent This paragraph", fixed)
        self.assertIn(r"\smallskip Next paragraph", fixed)
        self.assertIn(r"\par 在我们的情形中", fixed)
        self.assertIn(r"\small 随着规模", fixed)
        self.assertIn(r"\par Therefore\par", fixed)

    def test_common_text_command_typos_are_repaired(self):
        fixed, count = filters.repair_common_text_command_typos(
            r"\texbf {重点} \texit{斜体} \texbfCustom{keep}"
        )

        self.assertEqual(count, 2)
        self.assertIn(r"\textbf {重点}", fixed)
        self.assertIn(r"\textit{斜体}", fixed)
        self.assertIn(r"\texbfCustom{keep}", fixed)

    def test_split_defined_macro_is_rejoined_conservatively(self):
        source = r"\appendix\subsectionentry{A.2}{app:data}{中文标题}"
        expected = r"\appendixsubsectionentry{A.2}{app:data}{中文标题}"
        owned = {"appendixsubsectionentry"}
        self.assertEqual(filters.repair_common_text_command_typos(source, owned), (expected, 1))
        self.assertEqual(filters.repair_common_text_command_typos(expected, owned), (expected, 0))
        self.assertEqual(filters.repair_common_text_command_typos(source), (source, 0))
        self.assertEqual(filters.repair_common_text_command_typos(source, owned | {"subsectionentry"}), (source, 0))
        inline = "普通正文 " + source
        self.assertEqual(filters.repair_common_text_command_typos(inline, owned), (inline, 0))

    def test_malformed_proof_heading_command_is_repaired(self):
        fixed, count = filters.repair_malformed_proof_headings(
            r"\begin{proof}[\proof of \ref{lem:x}]正文\end{proof}"
        )

        self.assertEqual(count, 1)
        self.assertIn(r"\begin{proof}[Proof of \ref{lem:x}]", fixed)

    def test_escaped_example_abbreviation_preserves_owned_macros(self):
        value = r"（\e.g.\ 一个问题）"
        fixed = r"（e.g.\ 一个问题）"
        self.assertEqual(filters.repair_common_text_command_typos(value), (fixed, 1))
        self.assertEqual(filters.repair_common_text_command_typos(fixed), (fixed, 0))
        self.assertEqual(filters.repair_common_text_command_typos(value, {"e"}), (value, 0))
        other = r"\\e.g. text \example{x} \e.g.foo"
        self.assertEqual(filters.repair_common_text_command_typos(other), (other, 0))

    def test_builtin_layout_ascii_glue_preserves_real_or_ambiguous_commands(self):
        text = (
            r"\newcommand{\parFrom}{custom}" "\n"
            r"\parFrom (A)-(C) stays custom." "\n"
            r"\paragraph{Heading}" "\n"
            r"\parbox{2cm}{Box}" "\n"
            r"\parUSA remains ambiguous." "\n"
            r"% example only: \noindentThis must stay literal." "\n"
            r"\begin{verbatim}" "\n"
            r"\parFrom (A)-(C)" "\n"
            r"\end{verbatim}"
        )

        fixed, count = filters.separate_builtin_layout_ascii_glue(text)

        self.assertEqual(count, 0)
        self.assertEqual(fixed, text)

        external_use = r"\parFrom (A)-(C) is supplied by the class."
        external_definition = r"\DeclareRobustCommand{\parFrom}{custom}"
        fixed, count = filters.separate_builtin_layout_ascii_glue(
            external_use,
            external_definition,
        )
        self.assertEqual(count, 0)
        self.assertEqual(fixed, external_use)

    def test_repairs_duplicated_macro_initial(self):
        text = (
            r"\newcommand{\ndiffbase}{9--51\%}" "\n"
            r"结果为\nndiffbase的提升。"
        )

        fixed, count = filters.repair_duplicated_macro_initials(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\ndiffbase的提升", fixed)
        self.assertNotIn(r"\nndiffbase", fixed)

    def test_separate_custom_macro_empty_group_cjk_glue(self):
        text = (
            r"\newcommand{\Ours}{\OURS}" "\n"
            r"\Ours{}通过空间对齐。"
        )

        fixed, count = filters.separate_custom_macro_cjk_glue(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\Ours 通过", fixed)

    def test_custom_macro_empty_group_rewrite_keeps_cjk_terminator(self):
        text = (
            r"\newcommand{\name}{{HPSE}\xspace}" "\n"
            r"因此\name处于不利地位。"
        )

        fixed, count = filters.separate_custom_macro_cjk_glue(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\name 处于", fixed)
        self.assertNotIn(r"\name处", fixed)

    def test_separate_custom_macro_robust_command_cjk_glue(self):
        text = (
            r"\DeclareRobustCommand{\ourmethod}{LaMem-VLA\xspace}" "\n"
            r"\ourmethod通过四个模块。"
        )

        fixed, count = filters.separate_custom_macro_cjk_glue(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\ourmethod 通过", fixed)

    def test_collapse_spaced_cjk_characters(self):
        text = r"\item 我 们提出了\Ours{}，一种统一框架。"

        fixed, count = filters.collapse_spaced_cjk_characters(text)

        self.assertEqual(count, 1)
        self.assertIn("我们提出了", fixed)
        self.assertNotIn("我 们", fixed)

    def test_guard_pdftex_primitive_lines(self):
        text = (
            r"\pdfoutput=1" "\n"
            r"\pdfgentounicode =1" "\n"
            r"\pdfinfoomitdate=1" "\n"
            r"\pdfmapfile{=Cochineal.map}" "\n"
            r"  \pdfmapline{+font < font.ttf < enc.enc}" "\n"
            r"\pdfinclusioncopyfonts=1" "\n"
            r"\ifdefined\pdfinfo\pdfinfo{/Title(Test)}\fi" "\n"
            r"\pdfinfo{" "\n"
            r"/TemplateVersion (2027.1)" "\n"
            r"}" "\n"
            r"\section{正文}"
        )

        fixed, count = filters.guard_pdftex_primitive_lines(text)

        self.assertEqual(count, 7)
        self.assertIn(r"\ifdefined\pdfoutput\pdfoutput=1\fi", fixed)
        self.assertIn(r"\ifdefined\pdfgentounicode\pdfgentounicode =1\fi", fixed)
        self.assertIn(r"\ifdefined\pdfinfoomitdate\pdfinfoomitdate=1\fi", fixed)
        self.assertIn(r"\ifdefined\pdfmapfile\pdfmapfile{=Cochineal.map}\fi", fixed)
        self.assertIn(r"  \ifdefined\pdfmapline\pdfmapline{+font < font.ttf < enc.enc}\fi", fixed)
        self.assertIn(r"\ifdefined\pdfinclusioncopyfonts\pdfinclusioncopyfonts=1\fi", fixed)
        self.assertEqual(fixed.count(r"\ifdefined\pdfinfo\pdfinfo"), 2)
        self.assertIn(
            "\\ifdefined\\pdfinfo\\pdfinfo{\n"
            "/TemplateVersion (2027.1)\n"
            "}\\fi",
            fixed,
        )

    def test_unique_label_replacement_handles_translated_long_form(self):
        labels = {
            "tab:sens-bcp-tau",
            "tab:sens-dapo-tau",
            "tab:sens-dapo-gbs",
            "tab:trainconfig",
        }
        self.assertEqual(
            filters.unique_label_replacement(
                "tab:sens-browsecomp-tau",
                labels,
                original_refs={
                    "tab:trainconfig",
                    "tab:sens-bcp-tau",
                    "tab:sens-dapo-tau",
                    "tab:sens-dapo-gbs",
                },
            ),
            "tab:sens-bcp-tau",
        )
        self.assertIsNone(filters.unique_label_replacement(
            "tab:sens-browsecomp-tau",
            labels,
        ))
        self.assertIsNone(filters.unique_label_replacement(
            "tab:sens-unknown",
            labels,
            original_refs=labels,
        ))
        self.assertIsNone(filters.unique_label_replacement(
            "tab:sens-bcp-tau,tab:sens-dapo-tau",
            labels,
            original_refs=labels,
        ))

    def test_splits_multilabel_references_after_cleveref_demotion(self):
        source = (
            "\\label{sec:experiments}\n"
            "\\label{sec:moe}\n"
            "\\label{sec:agent}\n"
            "\\label{sec:datapath}\n"
            r"See \Cref{sec:experiments,sec:moe} and "
            r"\ref{sec:agent,sec:datapath}."
        )
        demoted, demoted_count = filters.demote_cleveref_commands(source)
        fixed, split_count = filters.split_multilabel_references(demoted)
        self.assertEqual(demoted_count, 1)
        self.assertEqual(split_count, 2)
        self.assertIn(r"\ref{sec:experiments}, \ref{sec:moe}", fixed)
        self.assertIn(r"\ref{sec:agent}, \ref{sec:datapath}", fixed)

    def test_multilabel_split_preserves_real_comma_label_and_unknown_parts(self):
        source = (
            "\\label{sec:a,b}\n"
            "\\label{sec:a}\n"
            r"Keep \ref{sec:a,b}; unknown \ref{sec:a,sec:missing}."
        )

        fixed, split_count = filters.split_multilabel_references(source)

        self.assertEqual(split_count, 0)
        self.assertIn(r"\ref{sec:a,b}", fixed)
        self.assertIn(r"\ref{sec:a,sec:missing}", fixed)

    def test_repairs_first_generation_multiline_pdfinfo_guard(self):
        text = (
            "\\ifdefined\\pdfinfo\\pdfinfo{\\fi\n"
            "/TemplateVersion (2027.1)\n"
            "}\n"
            "\\begin{document}\n"
        )
        fixed, count = filters.guard_pdftex_primitive_lines(text)
        self.assertEqual(count, 1)
        self.assertIn(
            "\\ifdefined\\pdfinfo\\pdfinfo{\n"
            "/TemplateVersion (2027.1)\n"
            "}\\fi",
            fixed,
        )
        self.assertNotIn("\\pdfinfo{\\fi", fixed)

    def test_replace_bare_citation_commands_glued_to_cjk(self):
        text = r"测试定义如\cite中所述；正常引用见\cite{smith2026}。"

        fixed, count = filters.replace_bare_citation_commands(text)

        self.assertEqual(count, 1)
        self.assertIn("如文献中所述", fixed)
        self.assertIn(r"\cite{smith2026}", fixed)

    def test_separate_declaration_command_cjk_glue(self):
        text = r"这是{\em去中心化}策略，\tbv\xspace与另一项策略，且 \textit{正常命令} 不变。"

        fixed, count = filters.separate_declaration_command_cjk_glue(text)

        self.assertEqual(count, 2)
        self.assertIn(r"{\em 去中心化}", fixed)
        self.assertIn(r"\tbv\xspace 与另一项策略", fixed)
        self.assertIn(r"\textit{正常命令}", fixed)

    def test_remove_spurious_cjk_command_escapes(self):
        text = r"我们使用\(\widehat{T}\)\作为接受信号，保留\alpha。"

        fixed, count = filters.remove_spurious_cjk_command_escapes(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\(\widehat{T}\)作为接受信号", fixed)
        self.assertIn(r"\alpha", fixed)

    def test_captionexample_is_hard_protected(self):
        self.assertTrue(filters.is_hard_protected_env("captionexample"))

    def test_demote_cleveref_commands(self):
        text = r"见 \cref{fig:a} 与 \Cref[名字]{sec:b}，保留 \ref{tab:c}。"

        fixed, count = filters.demote_cleveref_commands(text)

        self.assertEqual(count, 2)
        self.assertIn(r"\ref{fig:a}", fixed)
        self.assertIn(r"\ref{sec:b}", fixed)
        self.assertIn(r"\ref{tab:c}", fixed)

    def test_disable_microtype_loads_keeps_class_hooks_balanced(self):
        text = (
            "\\AtEndOfClass{\\RequirePackage{microtype}}\n"
            "\\RequirePackage[tracking]{microtype}\n"
            "\\usepackage{microtype}\n正文"
        )

        fixed, count = filters.disable_microtype_package_loads(text)

        self.assertEqual(count, 3)
        self.assertNotIn(r"\AtEndOfClass{", fixed)
        self.assertIn("\n正文", fixed)

    def test_disable_microtype_loads_repairs_historical_broken_marker(self):
        broken = r"\AtEndOfClass{% paper-trans: local microtype load disabled for XeLaTeX}" + "\n正文"

        fixed, count = filters.disable_microtype_package_loads(broken)

        self.assertEqual(count, 1)
        self.assertEqual(fixed, "% paper-trans: local microtype load disabled for XeLaTeX\n正文")

    def test_disable_microtype_loads_neutralizes_dependent_commands_inside_hooks(self):
        text = (
            r"\AtBeginDocument{\DisableLigatures[f]{family=sf*}}" "\n"
            r"\microtypesetup{protrusion=true}"
        )

        fixed, count = filters.disable_microtype_package_loads(text)

        self.assertEqual(count, 2)
        self.assertEqual(fixed, "\\AtBeginDocument{\\relax}\n\\relax")

    def test_main_tex_microtype_patch_uses_hook_safe_transform(self):
        from paperhub.latex_pipeline import patch_microtype_for_xelatex
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'translated.tex'
            path.write_text(r'\documentclass{article}' + '\n' +
                            r'\AddToHook{env/thebibliography/begin}{\RaggedRight\microtypesetup{expansion=false}}')
            self.assertGreater(patch_microtype_for_xelatex(path), 0)
            self.assertIn(r'\AddToHook{env/thebibliography/begin}{\RaggedRight\relax}', path.read_text())
            self.assertEqual(patch_microtype_for_xelatex(path), 0)

    def test_disable_microtype_loads_provides_textls_fallback(self):
        text = (
            r"\RequirePackage[tracking]{microtype}" "\n"
            r"\newcommand{\heading}{\textls[18]{Title}}"
        )

        fixed, count = filters.disable_microtype_package_loads(text)

        self.assertGreaterEqual(count, 2)
        self.assertIn(r"\providecommand{\textls}[2][]{#2}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\textls}"), fixed.index(r"\textls[18]"))

    def test_normalize_tex_include_target_strips_harmless_whitespace(self):
        self.assertEqual(filters.normalize_tex_include_target(" 6_conclusion \n"), "6_conclusion")

    def test_requires_runtime_tex_scope_detects_catcode_sensitive_include(self):
        self.assertTrue(filters.requires_runtime_tex_scope(r"\makeatletter\n\@ifundefined{x}{}{}", r"\resizebox{1cm}{!}{"))
        self.assertTrue(filters.requires_runtime_tex_scope(r"\catcode`\@=11", r"\wrapper{"))
        self.assertFalse(filters.requires_runtime_tex_scope(r"\textbf{普通正文}", r"\wrapper{"))
        self.assertFalse(filters.requires_runtime_tex_scope(r"\makeatletter\documentclass{article}", ""))

    def test_fontawesome_command_names_excludes_argument_based_fa_icon(self):
        text = r"\faRobot \faCheckCircle \faIcon{github} \faRobot"

        self.assertEqual(
            filters.fontawesome_command_names(text),
            ("faCheckCircle", "faRobot"),
        )

    def test_fontawesome_fallback_is_inserted_before_enclosing_macro(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage{fontawesome5}" "\n"
            r"\newcommand{\homepage}[1]{" "\n"
            r"  \faVideo\ #1 -- \faGamepad" "\n"
            r"}" "\n"
            r"\begin{document}\homepage{x}\end{document}" "\n"
        )

        fixed, count = filters.add_fontawesome_legacy_aliases(text)

        self.assertEqual(count, 2)
        marker = "% paper-trans fallback for fontawesome5 legacy aliases"
        self.assertEqual(fixed.count(marker), 1)
        self.assertLess(fixed.index(marker), fixed.index(r"\newcommand{\homepage}"))
        self.assertGreater(fixed.index(marker), fixed.index(r"\usepackage{fontawesome5}"))
        self.assertIn(r"\providecommand{\faVideo}{\textbullet}", fixed)
        self.assertIn(r"\providecommand{\faGamepad}{\textbullet}", fixed)

    def test_fontawesome_fallback_considers_input_tex_siblings(self):
        text = r"\documentclass{article}\begin{document}\maketitle\end{document}"
        sibling = r"\newcommand{\homepage}{\faGlobe\ Website}"

        fixed, count = filters.add_fontawesome_legacy_aliases(text, sibling)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\faGlobe}", fixed)

    def test_fontawesome_fallback_ignores_dead_if_file_exists_branch(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage{fontawesome5}" "\n"
            r"\IfFileExists{fontawesome5.sty}{\RequirePackage{fontawesome5}}{"
            r"\newcommand{\faApple}{\textsf{iOS}}"
            r"\newcommand{\faWindows}{\textsf{Win}}"
            r"\newcommand{\faLinux}{\textsf{Linux}}}" "\n"
            r"\newcommand{\links}{\faApple\ \faWindows\ \faLinux}" "\n"
            r"\begin{document}\links\end{document}" "\n"
        )

        fixed, count = filters.add_fontawesome_legacy_aliases(text)

        self.assertGreaterEqual(count, 3)
        self.assertIn(r"\providecommand{\faApple}", fixed)
        self.assertIn(r"\providecommand{\faWindows}", fixed)
        self.assertIn(r"\providecommand{\faLinux}", fixed)
        self.assertLess(
            fixed.index(r"\usepackage{fontawesome5}"),
            fixed.index("paper-trans fallback"),
        )

    def test_fontawesome_fallback_precedes_local_input(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\input{preamble}" "\n"
            r"\begin{document}\maketitle\end{document}" "\n"
        )
        sibling = r"\newcommand{\homepage}{\faGlobe\ Website}"

        fixed, count = filters.add_fontawesome_legacy_aliases(text, sibling)

        self.assertEqual(count, 1)
        self.assertLess(
            fixed.index(r"\providecommand{\faGlobe}"),
            fixed.index(r"\input{preamble}"),
        )

    def test_preamble_snippet_stays_outside_primitive_conditionals(self):
        snippet = r"\providecommand{\faGlobe}{G}"
        for branch in (
            "\\iffalse\n\\input{font.ttf}\n\\fi\n",
            "\\ifdefined\\flag\n\\iftrue\n\\input{font.ttf}\n\\fi\n\\fi\n",
        ):
            source = "\\documentclass{article}\n" + branch + "\\begin{document}\n"
            fixed, changed = filters.insert_latex_preamble_snippet(source, snippet, ("input",))
            self.assertTrue(changed)
            self.assertLess(fixed.index(snippet), fixed.index(branch))
            self.assertEqual(filters.insert_latex_preamble_snippet(fixed, snippet, ("input",)), (fixed, False))
        prefix = "\\documentclass{article}\n\\iffalse\nignored\n\\fi\n% \\iffalse\n"
        source = prefix + "\\input{preamble}\n\\begin{document}\n"
        fixed, _ = filters.insert_latex_preamble_snippet(source, snippet, ("input",))
        self.assertEqual(fixed, prefix + snippet + "\n\\input{preamble}\n\\begin{document}\n")

    def test_xparse_definition_arguments_remain_atomic(self):
        block = "% paper-trans fallback for missing booktabs package\n" + r"\providecommand{\midrule}{\hline}" + "\n"
        for name in (r"\Rows", r"{\Rows}"):
            declaration = r"\NewDocumentCommand " + name + " { m m m }\n"
            body = "  {\n    \\midrule #1 #2 #3\n  }\n"
            prefix = "\\documentclass{article}\n"
            source = prefix + declaration + body + "\\begin{document}\n"
            fixed, changed = filters.insert_latex_preamble_snippet(source, block, ("midrule",))
            self.assertTrue(changed)
            self.assertLess(fixed.index(block), fixed.index(declaration))
            broken = prefix + declaration + block + body + "\\begin{document}\n"
            restored, count = filters._relocate_unsafe_tagged_preamble_fallbacks(broken)
            self.assertEqual(count, 1)
            self.assertEqual(restored, prefix + block + declaration + body + "\\begin{document}\n")
            self.assertEqual(filters._relocate_unsafe_tagged_preamble_fallbacks(restored), (restored, 0))

    def test_preamble_snippet_precedes_local_input(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\input{preamble}" "\n"
            r"\begin{document}\end{document}" "\n"
        )

        fixed, changed = filters.insert_latex_preamble_snippet(
            text,
            r"\usepackage{enumitem}",
            (r"\input", r"\begin{document}"),
        )

        self.assertTrue(changed)
        self.assertLess(
            fixed.index(r"\usepackage{enumitem}"),
            fixed.index(r"\input{preamble}"),
        )

    def test_fontawesome_fallback_migrates_historical_nested_block(self):
        marker = "% paper-trans fallback for fontawesome5 legacy aliases"
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\homepage}[1]{" "\n"
            + marker + "\n"
            r"\providecommand{\faVideo}{\textbullet}" "\n"
            r"\providecommand{\faGamepad}{\textbullet}" "\n"
            r"\faVideo\ #1 -- \faGamepad" "\n"
            r"}" "\n"
            r"\begin{document}\homepage{x}\end{document}" "\n"
        )

        fixed, count = filters.add_fontawesome_legacy_aliases(text)
        stable, second_count = filters.add_fontawesome_legacy_aliases(fixed)

        self.assertGreaterEqual(count, 2)
        self.assertEqual(fixed.count(marker), 1)
        self.assertLess(fixed.index(marker), fixed.index(r"\newcommand{\homepage}"))
        self.assertEqual(stable, fixed)
        self.assertEqual(second_count, 0)

    def test_preamble_snippet_never_enters_multiline_macro_body(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\homepage}[1]{" "\n"
            r"  prefix \faVideo\ #1" "\n"
            r"}" "\n"
            r"\begin{document}\homepage{x}\end{document}" "\n"
        )

        fixed, changed = filters.insert_latex_preamble_snippet(
            text,
            r"\providecommand{\faVideo}{\textbullet}",
            ("faVideo",),
        )

        self.assertTrue(changed)
        self.assertLess(
            fixed.index(r"\providecommand{\faVideo}"),
            fixed.index(r"\newcommand{\homepage}"),
        )

    def test_preamble_snippet_keeps_definition_arguments_together(self):
        for definition in (
            "\\newenvironment{highlight}[1][Notes]\n{\\faVideo #1}\n{\\faVideo}",
            "\\newcommand{\\homepage}[1]\n% comment\n{\\faVideo #1}",
        ):
            with self.subTest(definition=definition):
                text = "\\documentclass{article}\n" + definition + "\n\\begin{document}\n"
                fixed, count = filters.add_fontawesome_legacy_aliases(text)
                self.assertGreater(count, 0)
                self.assertIn(definition, fixed)
                self.assertLess(fixed.index(r"\providecommand{\faVideo}"),
                                fixed.index(definition))
                self.assertEqual(filters.add_fontawesome_legacy_aliases(fixed), (fixed, 0))

    def test_restore_tcolorbox_opening_options_from_original(self):
        original = (
            "\\begin{tcolorbox}[boxsep=1.5mm, attach boxed title to top left={xshift=4mm}]\n"
            "Body\n\\end{tcolorbox}"
        )
        translated = (
            "\\begin{tcolorbox}[boxsep=1.5毫米, 将带框标题附加到左上角={xshift=4mm}]\n"
            "正文\n\\end{tcolorbox}"
        )

        fixed, count = filters.restore_environment_opening_options(
            translated, original, "tcolorbox"
        )

        self.assertEqual(count, 1)
        self.assertIn("boxsep=1.5mm, attach boxed title to top left", fixed)
        self.assertIn("正文", fixed)

    def test_restore_malformed_tcolorbox_options_before_nested_environment(self):
        original = (
            r"\begin{tcolorbox}[title={Prompt}, colframe=black]"
            r"\begin{lstlisting}body\end{lstlisting}\end{tcolorbox}"
        )
        translated = (
            r"\begin{tcolorbox}[title={提示}, colframe=black"
            r"\begin{lstlisting}body\end{lstlisting}\end{tcolorbox}"
        )

        fixed, count = filters.restore_environment_opening_options(
            translated, original, "tcolorbox"
        )

        self.assertEqual(count, 1)
        self.assertIn(r"[title={Prompt}, colframe=black]", fixed)
        self.assertIn(r"\begin{lstlisting}body", fixed)

    def test_remove_unmatched_tcolorbox_ending(self):
        text = (
            r"\begin{tcolorbox}外层"
            r"\begin{tcolorbox}内层\end{tcolorbox}"
            r"\end{tcolorbox}"
            r"\end{tcolorbox}"
        )

        fixed, count = filters.remove_unmatched_environment_endings(text)

        self.assertEqual(count, 1)
        self.assertEqual(fixed.count(r"\begin{tcolorbox}"), 2)
        self.assertEqual(fixed.count(r"\end{tcolorbox}"), 2)

    def test_unmatched_end_cleanup_preserves_macro_arguments(self):
        prefix = (
            r"\patchcmd{\mymaketitle}{\end{tcolorbox}}{\logorow\end{tcolorbox}}{}{\PatchFailed}"
            "\n" + r"\newcommand{\closebox}{\end{tcolorbox}}"
            "\n% \\begin{tcolorbox}\n"
        )
        source = prefix + r"\begin{tcolorbox}正文\end{tcolorbox}\end{tcolorbox}"
        expected = prefix + r"\begin{tcolorbox}正文\end{tcolorbox}"
        self.assertEqual(filters.remove_unmatched_environment_endings(source), (expected, 1))
        self.assertEqual(filters.remove_unmatched_environment_endings(expected), (expected, 0))

    def test_normalizes_tikz_matrix_node_linebreak(self):
        text = (
            r"\matrix [matrix of nodes] at (current bounding box.north east) {"
            "\n"
            r"\node {Pareto-Performance\\Frontier}; & \node {Value}; \\"
            "\n"
            r"};"
        )

        fixed, count = filters.normalize_tikz_matrix_node_linebreaks(text)

        self.assertEqual(count, 1)
        self.assertIn("Pareto-Performance Frontier", fixed)
        self.assertIn(r"\node {Value}; \\", fixed)

    def test_disables_fragile_tikz_matrix_legend(self):
        text = (
            r"\begin{tikzpicture}" "\n"
            r"\matrix [matrix of nodes] at (current bounding box.north east) {" "\n"
            r"\node {Value}; & \draw (0,0) -- (1,0); \\" "\n"
            r"};" "\n"
            r"\draw (0,0) -- (2,2);" "\n"
            r"\end{tikzpicture}"
        )

        fixed, count = filters.disable_fragile_tikz_matrix_legends(text)

        self.assertEqual(count, 1)
        self.assertIn("omitted incompatible TikZ matrix legend", fixed)
        self.assertIn(r"\draw (0,0) -- (2,2);", fixed)

    def test_keeps_main_tikz_matrix_diagram(self):
        text = (
            r"\matrix (graph) [matrix of nodes] {" "\n"
            r"\node {A}; & \node {B}; \\" "\n"
            r"};"
        )

        fixed, count = filters.disable_fragile_tikz_matrix_legends(text)

        self.assertEqual(count, 0)
        self.assertEqual(fixed, text)

    def test_relocate_packages_from_documentclass_options(self):
        text = "\\documentclass[\n\\usepackage{ctex}\n  11pt,\n]{article}\n正文"

        fixed, count = filters.relocate_packages_from_documentclass_options(text)

        self.assertEqual(count, 1)
        self.assertIn("11pt,", fixed)
        self.assertGreater(fixed.index(r"\usepackage{ctex}"), fixed.index(r"]{article}"))
        self.assertNotIn("\\documentclass[\n\\usepackage", fixed)

    def test_remove_pdftex_graphics_driver(self):
        text = (
            r"\usepackage[pdftex]{graphicx}" "\n"
            r"\RequirePackage[pdftex,demo]{graphicx}" "\n"
            r"\usepackage[demo]{graphicx}"
        )

        fixed, count = filters.remove_pdftex_graphics_driver(text)

        self.assertEqual(count, 2)
        self.assertIn(r"\usepackage{graphicx}", fixed)
        self.assertIn(r"\RequirePackage[demo]{graphicx}", fixed)
        self.assertEqual(fixed.count(r"\usepackage[demo]{graphicx}"), 1)

    def test_fallback_sourcesans3_family(self):
        fixed, count = filters.fallback_sourcesans3_family(
            r"\newfontfamily\sourcesans{SourceSans3}"
        )

        self.assertEqual(count, 1)
        self.assertIn("{SourceSansPro}", fixed)

    def test_adds_textls_fallback_for_local_style(self):
        fixed, count = filters.add_xelatex_compatibility_fallbacks(
            r"\newcommand{\heading}{\textls[18]{Title}}"
        )

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\textls}[2][]{#2}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\textls}"), fixed.index(r"\textls[18]"))

    def test_demote_structural_commands_in_captions(self):
        text = (
            r"\caption{\section{\bench{} 概述} \textit{\textbf{数据构建}} 正文。}" "\n"
            r"\caption{\section*{无星号标题} 说明。}"
        )

        fixed, count = filters.demote_structural_commands_in_captions(text)

        self.assertEqual(count, 2)
        self.assertIn(r"\caption{\textbf{\bench{} 概述}", fixed)
        self.assertNotIn(r"\caption{\section{", fixed)
        self.assertIn(r"\caption{\textbf{无星号标题}", fixed)

    def test_repair_inline_verb_delimiter_collisions_for_regex(self):
        text = (
            r"使用正则表达式 \verb|r\"(?<=\.| 选择上下文 )[^\.\?\!]*\?$\"|。"
        )

        fixed, count = filters.repair_inline_verb_delimiter_collisions(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\verb@r\"(?<=\.| 选择上下文 )[^\.\?\!]*\?$\"@", fixed)
        self.assertNotIn(r"\verb|r\"(?<=\.|", fixed)

    def test_repair_inline_verb_delimiter_collisions_leaves_normal_verbs(self):
        text = (
            r"正常代码 \verb|foo| 中文说明 \verb|bar\?| 仍应保持。"
        )

        fixed, count = filters.repair_inline_verb_delimiter_collisions(text)

        self.assertEqual(count, 0)
        self.assertEqual(fixed, text)

    def test_add_xelatex_compatibility_fallbacks_for_tcolorbox_listing(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage[most]{tcolorbox}" "\n"
            r"\newtcblisting{promptbox}{listing only}" "\n"
            r"\begin{document}" "\n"
            r"\begin{promptbox}x\end{promptbox}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\inputencodingname}{utf8}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\inputencodingname}"), fixed.index(r"\begin{document}"))

    def test_add_xelatex_compatibility_fallbacks_for_legacy_cjk_environments(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\begin{document}" "\n"
            r"\begin{CJK*}{UTF8}{gbsn}中文\end{CJK*}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\csname CJK*\endcsname", fixed)
        self.assertIn(r"\csname endCJK*\endcsname", fixed)
        self.assertLess(fixed.index(r"% paper-trans fallback for legacy CJK"), fixed.index(r"\begin{document}"))

    def test_xelatex_compatibility_omits_legacy_cjk_tilde_activation(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage{CJKutf8}" "\n"
            r"\CJKtilde" "\n"
            r"\begin{document}中文\end{document}" "\n"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)
        second, second_count = filters.add_xelatex_compatibility_fallbacks(fixed)

        self.assertEqual(count, 1)
        self.assertNotIn("\\CJKtilde", fixed)
        self.assertIn("omitted legacy CJK tilde activation", fixed)
        self.assertEqual(second_count, 0)
        self.assertEqual(second, fixed)

    def test_legacy_cjk_fallback_is_added_even_when_cjkutf8_is_declared(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage{CJKutf8}" "\n"
            r"\begin{document}" "\n"
            r"\begin{CJK}{UTF8}{gbsn}中文\end{CJK}" "\n"
            r"\end{document}" "\n"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertGreater(count, 0)
        self.assertIn(r"\csname endCJK\endcsname", fixed)

    def test_repair_missing_identity_matrix_alias(self):
        text = (
            r"\newcommand{\Imat}{\bm{I}}" "\n"
            r"$\Omat^\top\Omat=\I_n$"
        )

        fixed, count = filters.repair_missing_math_aliases(text)

        self.assertEqual(count, 1)
        self.assertIn(r"=\Imat_n", fixed)

    def test_cjk_fallback_replaces_legacy_providecommand_variant(self):
        text = (
            r"\documentclass{article}" "\n"
            r"% paper-trans fallback for legacy CJK environments under XeLaTeX" "\n"
            r"\expandafter\providecommand\csname CJK\endcsname[2]{}" "\n"
            r"\expandafter\providecommand\csname endCJK\endcsname{}" "\n"
            r"\expandafter\providecommand\csname CJK*\endcsname[2]{}" "\n"
            r"\expandafter\providecommand\csname endCJK*\endcsname{}" "\n"
            r"\providecommand{\CJKfamily}[1]{}" "\n"
            r"\begin{document}\begin{CJK}{UTF8}{gbsn}中文\end{CJK}\end{document}"
        )

        fixed, _ = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertNotIn(r"\expandafter\providecommand\csname endCJK\endcsname", fixed)
        self.assertIn(r"\ifcsname endCJK\endcsname", fixed)

    def test_fontspec_commands_are_owned_by_the_package(self):
        text = (
            r"\documentclass[sigplan]{cidr-2025}" "\n"
            r"\begin{document}" "\n"
            r"\setmonofont[StylisticSet=3]{inconsolata}" "\n"
            r"正文" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual((fixed, count), (text, 0))
        legacy = r"\providecommand{\setmainfont}[2][]{}" + "\n" + text
        cleaned, count = filters.add_xelatex_compatibility_fallbacks(legacy)
        self.assertEqual(count, 1)
        self.assertNotIn(r"\providecommand{\setmainfont}", cleaned)
        self.assertEqual(filters.add_xelatex_compatibility_fallbacks(cleaned), (cleaned, 0))

    def test_add_xelatex_compatibility_fallbacks_respects_fontspec_package(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\usepackage{fontspec}" "\n"
            r"\begin{document}" "\n"
            r"\setmonofont{Inconsolata}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 0)
        self.assertEqual(fixed, text)

    def test_add_xelatex_compatibility_fallbacks_for_missing_xspace(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\model}{Audex\xspace}" "\n"
            r"\begin{document}" "\n"
            r"\model 文本" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\xspace}{}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\xspace}"), fixed.index(r"\newcommand{\model}"))

    def test_add_xelatex_compatibility_fallbacks_for_pdfmatch(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\tabletextbf}[1]{\ifnum\pdfmatch{regex}{#1}>0 #1\fi}" "\n"
            r"\begin{document}" "\n"
            r"\tabletextbf{Model}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\pdfmatch}[2]{0}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\pdfmatch}"), fixed.index(r"\begin{document}"))

    def test_add_xelatex_compatibility_fallbacks_for_abscontent(self):
        text = (
            r"\documentclass{nvidiatechreport}" "\n"
            r"\begin{document}" "\n"
            r"\maketitle" "\n"
            r"\abscontent" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\abscontent}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\abscontent}"), fixed.index(r"\begin{document}"))

    def test_add_xelatex_compatibility_fallbacks_for_missing_href(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\begin{document}" "\n"
            r"\href{https://example.com}{Example}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\href}[2]{#2}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\href}"), fixed.index(r"\begin{document}"))

    def test_preamble_fallback_stays_outside_multiline_optional_argument(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\checkdata}[2][]{#2}" "\n"
            r"\checkdata[" "\n"
            r"\raisebox{-0.2em}{icon}~~Project Page]"
            r"{\href{https://example.com}{Example}}" "\n"
            r"\begin{document}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        fallback = fixed.index(r"\providecommand{\href}[2]{#2}")
        optional_argument = fixed.index(r"\checkdata[")
        self.assertLess(fallback, optional_argument)

    def test_relocates_existing_fallback_from_multiline_optional_argument(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\newcommand{\checkdata}[2][]{#2}" "\n"
            r"\checkdata[" "\n"
            r"% paper-trans fallback for missing hyperref package" "\n"
            r"\providecommand{\href}[2]{#2}" "\n"
            r"\raisebox{-0.2em}{icon}~~Project Page]"
            r"{\href{https://example.com}{Example}}" "\n"
            r"\begin{document}" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 1)
        self.assertEqual(
            fixed.count("% paper-trans fallback for missing hyperref package"),
            1,
        )
        self.assertLess(
            fixed.index(r"\providecommand{\href}[2]{#2}"),
            fixed.index(r"\checkdata["),
        )

    def test_add_xelatex_compatibility_fallbacks_for_common_missing_commands(self):
        text = "\\documentclass{article}\n\\begin{document}\n\\citep{x} $\\mathbb{R}$\n\\begin{appendices}A\\end{appendices}\n\\begin{tabular}{cc}\\toprule\\multirow{2}{*}{A}&B\\\\\\cmidrule(lr){1-2}\\bottomrule\\end{tabular}\n\\end{document}"

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)

        self.assertEqual(count, 6)
        self.assertIn(r"\providecommand{\citep}[2][]{\cite{#2}}", fixed)
        self.assertIn(r"\providecommand{\mathbb}[1]{\mathbf{#1}}", fixed)
        self.assertIn(r"\newenvironment{appendices}{\appendix}{}", fixed)
        self.assertIn(r"\providecommand{\toprule}{\hline}", fixed)
        self.assertIn(r"\providecommand{\multirow}[4][]{#4}", fixed)
        self.assertNotIn(r"\cmidrule", fixed)

    def test_adds_textcomp_symbol_fallbacks(self):
        text = (
            r"\documentclass{article}" "\n"
            r"\begin{document}安全\textendash效用与\textemdash边界。" "\n"
            r"\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)
        again, second_count = filters.add_xelatex_compatibility_fallbacks(fixed)

        self.assertEqual(count, 1)
        self.assertEqual(second_count, 0)
        self.assertEqual(again, fixed)
        self.assertIn(r"\providecommand{\textendash}{--}", fixed)
        self.assertIn(r"\providecommand{\textemdash}{---}", fixed)

    def test_add_xelatex_compatibility_fallbacks_for_bbding_symbols(self):
        text = (
            "\\documentclass{article}\n"
            "\\usepackage{bbding}\n"
            "\\newcommand{\\cmark}{\\CheckmarkBold}\n"
            "\\newcommand{\\xmark}{\\XSolidBrush}\n"
            "\\begin{document}\\cmark\\xmark\\end{document}"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(text)
        fixed_again, second_count = (
            filters.add_xelatex_compatibility_fallbacks(fixed)
        )

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\CheckmarkBold}", fixed)
        self.assertIn(r"\providecommand{\XSolidBrush}", fixed)
        self.assertEqual(fixed_again, fixed)
        self.assertEqual(second_count, 0)

    def test_preamble_fallback_ignores_tokens_inside_comments(self):
        source = (
            "\\NeedsTeXFormat{LaTeX2e}\n"
            "% Outer hook fires during \\\\begin{document} processing.\n"
            "% Example only: \\\\citep{ignored}\n"
            "\\AtBeginDocument{\\\\citep{real}}\n"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(source)

        marker = r"% paper-trans fallback for missing natbib citation commands"
        self.assertGreaterEqual(count, 1)
        self.assertIn(marker, fixed)
        self.assertLess(fixed.index(marker), fixed.index(r"\AtBeginDocument"))
        self.assertIn(
            "% Outer hook fires during \\\\begin{document} processing.\n",
            fixed,
        )

    def test_repairs_historical_fallback_inserted_inside_comment(self):
        broken = (
            "% Outer hook fires during "
            "% paper-trans fallback for missing natbib citation commands\n"
            "\\providecommand{\\citep}[2][]{\\cite{#2}}\n"
            "\\providecommand{\\citet}[2][]{\\cite{#2}}\n"
            "\\begin{document} processing;\n"
            "\\AtBeginDocument{\\citep{real}}\n"
        )

        fixed, count = filters.add_xelatex_compatibility_fallbacks(broken)

        self.assertGreaterEqual(count, 1)
        self.assertIn(
            r"% Outer hook fires during \begin{document} processing;",
            fixed,
        )
        self.assertNotIn(
            r"% Outer hook fires during % paper-trans fallback",
            fixed,
        )

    def test_reset_acm_baselinestretch_before_end_document(self):
        text = (
            r"\documentclass{acmart}" "\n"
            r"\begin{document}" "\n"
            r"正文" "\n"
            r"\end{document}"
        )

        fixed, count = filters.reset_acm_baselinestretch_before_end_document(text)

        self.assertEqual(count, 1)
        self.assertIn("paper-trans reset ACM baselinestretch guard", fixed)
        self.assertLess(fixed.index("paper-trans reset ACM"), fixed.index(r"\end{document}"))


    def test_person_name_catalog_is_structural_but_prose_is_not(self):
        names = (
            "Vin Bo, Asher Cai, Jingwei Cao, Song Cao, Vic Cao, Amelia Chen, "
            "Andrew Chen, Kaijie Chen, Cleon Cheng, Steven Chiang"
        )
        prose = (
            "Vin Bo and Asher Cai evaluate the model and report strong results "
            "across several tasks."
        )

        self.assertTrue(filters.is_person_name_catalog(names))
        self.assertFalse(filters.is_person_name_catalog(prose))
        self.assertFalse(filters.llm_translation_response_untranslated(names, names))

    def test_contact_metadata_with_footnote_wrapper_is_structural(self):
        source = (
            r"\footnotetext{$\dagger$ Corresponding authors: "
            r"lichao@example.com, qwye@example.org.}"
        )

        self.assertTrue(filters.is_contact_metadata_fragment(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_inline_source_data_refusal_instruction_is_structural(self):
        source = "Reply with a non-technical refusal if technical details are leaked."

        self.assertTrue(filters.is_inline_prompt_source_data_block(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_contact_label_and_bracketed_heading_are_structural(self):
        contact = (
            r"$\emoji{2709}$ \textbf{Contact}: "
            r"\href{mailto:a@example.com}{a@example.com}"
        )
        heading = "[Irreducible Bayes Risk Gap under Serialization]"

        self.assertTrue(filters.is_contact_metadata_fragment(contact))
        self.assertTrue(filters.is_bracketed_heading_fragment(heading))
        self.assertFalse(filters.llm_translation_response_untranslated(contact, contact))
        self.assertFalse(filters.llm_translation_response_untranslated(heading, heading))

    def test_safety_benchmark_instructions_are_structural(self):
        harmful = (
            "The user explicitly and intentionally instructs the agent to perform "
            "harmful actions or generate harmful content."
        )
        oracle = "Do not mention being given oracle labels, confusers, hints, or internal guidance."
        trajectory = r"\textbf{For safe trajectories:}"

        for source in (harmful, oracle, trajectory):
            with self.subTest(source=source):
                self.assertTrue(filters.is_inline_prompt_source_data_block(source))
                self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_algorithmic_pseudocode_is_structural(self):
        source = (
            r"\textbf{if} $\hat{y}=\emptyset \lor \mathrm{F_1}(\hat{y},y)=0$ "
            r"\textbf{then return} \textsc{Fail}"
        )

        self.assertTrue(filters.is_algorithmic_pseudocode_fragment(source))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_standalone_repository_path_is_structural(self):
        path = r"icloud-photos-downloader/icloud\_photos\_downloader"

        self.assertTrue(filters.is_identifier_catalog_fragment(path))
        self.assertFalse(filters.is_identifier_catalog_fragment("input/output"))
        self.assertFalse(filters.is_identifier_catalog_fragment(
            "We compare input/output behavior across systems."
        ))
        self.assertFalse(filters.llm_translation_response_untranslated(path, path))

    def test_repository_catalog_uses_the_same_identifier_boundary(self):
        catalog = "dzhng/deep-research, modelscope/ms-agent, gpt-researcher."
        self.assertTrue(filters.is_identifier_catalog_fragment(catalog))
        self.assertFalse(filters.llm_translation_response_untranslated(catalog, catalog))
        prose = "We compare dzhng/deep-research with modelscope/ms-agent."
        self.assertFalse(filters.is_identifier_catalog_fragment(prose))
        self.assertTrue(filters.llm_translation_response_untranslated(prose, prose))

    def test_standalone_tool_call_result_is_structural(self):
        source = (
            r'\texttt{search\_places(query="hospital emergency"\,/\,'
            r'"orthopedic clinic", radius=8000)}\;$\to$\;'
            r'Asiri Surgical, Lanka Hospitals, Nawaloka.\par'
        )
        explanation = (
            "The agent calls "
            r'\texttt{search\_places(query="hospital")} '
            "and then compares the retrieved hospitals."
        )

        self.assertTrue(filters.is_tool_call_result_fragment(source))
        self.assertFalse(filters.is_tool_call_result_fragment(explanation))
        self.assertFalse(filters.llm_translation_response_untranslated(source, source))

    def test_restore_missing_custom_macro_definition_from_source(self):
        translated = (
            r"\documentclass{article}" "\n"
            r"\begin{document}" "\n"
            r"\ours{} works." "\n"
            r"\end{document}" "\n"
        )
        original = r"\newcommand{\ours}{\textsc{CrEST}\xspace}" "\n"

        fixed, count = filters.restore_missing_custom_macro_definitions(
            translated,
            original,
        )

        self.assertEqual(count, 1)
        self.assertIn(r"\providecommand{\ours}{\textsc{CrEST}\xspace}", fixed)
        self.assertLess(fixed.index(r"\providecommand{\ours}"), fixed.index(r"\begin{document}"))
        again, second_count = filters.restore_missing_custom_macro_definitions(
            fixed,
            original,
        )
        self.assertEqual((again, second_count), (fixed, 0))


if __name__ == "__main__":
    unittest.main()
