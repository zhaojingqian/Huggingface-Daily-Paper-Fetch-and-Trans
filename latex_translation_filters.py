#!/usr/bin/env python3
"""
Shared LaTeX filtering policy for the Chinese PDF translation pipeline.

The driver uses these predicates in three places: splitter expansion, quality
checks, and fallback restoration. Keeping the policy here prevents future fixes
from being hard-coded in only one of those paths.
"""

import ast
import difflib
import os
import re
import tarfile
from collections import Counter
from pathlib import PurePosixPath
from typing import Iterable, List, Optional, Set, Tuple

try:
    # The container bundles this module beside the driver as a flat support
    # file; the host imports it through the paperhub package.
    from translation_policy import (
        DEFAULT_TRANSLATION_CHUNK_LIMIT,
        translation_chunk_limit,
    )
except ImportError:
    from paperhub.translation_policy import (
        DEFAULT_TRANSLATION_CHUNK_LIMIT,
        translation_chunk_limit,
    )


def split_tex_comment(line: str) -> Tuple[str, str]:
    r"""Split one TeX line at its first unescaped percent sign.

    TeX treats ``%`` as a comment marker only when preceded by an even number
    of consecutive backslashes.  The splitter and quality scanner must share
    this rule or they will disagree about which English text is real prose.
    """
    value = str(line or "")
    for index, char in enumerate(value):
        if char != "%":
            continue
        backslashes = 0
        cursor = index - 1
        while cursor >= 0 and value[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2 == 0:
            return value[:index], value[index:]
    return value, ""


def strip_tex_comment(line: str) -> str:
    """Remove the unescaped TeX comment suffix from one line."""
    return split_tex_comment(line)[0]


def latex_prose_text(line: str) -> str:
    """Return natural-language text after removing protected LaTeX payloads."""
    value = strip_tex_comment(line)
    if (
        is_bracketed_key_value_option_list(value)
        or is_latex_configuration_command_fragment(value)
    ):
        return ""
    value = re.sub(r"\$[^$]*\$", " ", value)
    # Most prose lines do not contain a protected payload, so avoid the more
    # expensive balanced-brace scanner unless a relevant token is present.
    if (
        "http://" in value
        or "https://" in value
        or r"\url" in value
        or r"\nolinkurl" in value
        or r"\path" in value
        or ("\\" in value and "tt" in value)
    ):
        value = strip_inline_code_commands(value)
    value = re.sub(
        r"\\(?:begin|end)\{[^{}]+\}(?:\[[^\]]*\])?",
        " ",
        value,
    )
    value = re.sub(
        r"\\(?:textcolor|colorbox|href)\*?(?:\[[^\]]*\])?"
        r"\{[^{}]*\}\{([^{}]*)\}",
        r" \1 ",
        value,
    )
    for _ in range(3):
        value = re.sub(
            r"\\(?:textbf|textit|texttt|emph|underline|small|footnotesize|"
            r"scriptsize|normalsize|large|Large|captionof)\*?"
            r"(?:\[[^\]]*\])?(?:\{[^{}]*\})?\{([^{}]*)\}",
            r" \1 ",
            value,
        )
    return latex_prose_probe(value)


def rank_main_tex_candidate(path: str, content: str, candidates: Iterable[str]) -> int:
    """Rank a TeX file as an entrypoint without guessing from prose volume.

    A source tree may contain both an entrypoint (usually ``main.tex``) and a
    body file with its own commented/documentclass preamble.  Word-count
    scoring cannot distinguish them and can select the body, dropping the
    entrypoint's layout/packages.  Prefer a conventional entrypoint and use
    the explicit ``input/include`` relationship as the general tie-breaker.
    """
    value = _without_unescaped_comments(content or "")
    basename = PurePosixPath(str(path).replace("\\", "/")).name.lower()
    names = {
        PurePosixPath(str(candidate).replace("\\", "/")).name.lower(): candidate
        for candidate in candidates
    }
    stems = {PurePosixPath(name).stem: candidate for name, candidate in names.items()}
    references = {
        PurePosixPath(ref.strip()).name.lower()
        for ref in re.findall(r"\\(?:input|include)\s*\{([^{}]+)\}", value)
    }
    referenced_stems = {PurePosixPath(ref).stem for ref in references}

    score = 0
    if re.search(r"\\(?:begin|end)\s*\{document\}", value):
        score += 200
    if basename in {"main.tex", "paper.tex", "root.tex", "manuscript.tex", "article.tex"}:
        score += 100
    if basename in {"paper_body.tex", "body.tex", "content.tex"}:
        score -= 100
    if referenced_stems & set(stems):
        score += 20
    return score


SOFT_TEXT_ENVS = frozenset({
    "tabular", "tabular*", "tabularx", "longtable", "array",
    "algorithmic", "algorithmic*", "algorithm2e",
})

# These environments are not protected as a class.  A concrete instance is
# protected only when its opening arguments or first content lines identify it
# as a prompt, benchmark example, trace, or other verbatim source-data block.
# Tracking the environments is still necessary so the splitter can preserve
# their structural begin/end lines while translating ordinary box prose.
SEMANTIC_SOURCE_DATA_ENVS = frozenset({
    "tcolorbox", "custombox", "casebox", "examplebox", "mdframed",
})

BASE_HARD_PROTECTED_ENVS = frozenset({
    "figure", "figure*", "table", "table*", "algorithm",
    "lstlisting", "verbatim", "Verbatim", "minted", "comment", "equation",
    "equation*", "align", "align*", "multline", "multline*", "gather",
    "gather*", "tikzpicture", "minipage", "minipage*", "thebibliography",
    # Structured JSON samples are source data, not untranslated prose.
    "captionexample",
})

BASE_VERBATIM_RESTORE_ENVS = frozenset({
    "tcblisting", "lstlisting", "verbatim", "Verbatim", "minted",
})

# Patterns for custom code, prompt, transcript, CLI/GUI, and trajectory blocks.
# These are treated as hard-protected because translating them tends to damage
# commands or benchmark traces, and their English text is usually intentional.
DYNAMIC_HARD_ENV_RE = re.compile(
    r"(?i)("
    r"(?:^|[_-])(?:cli|gui|trace|traj|trajectory|transcript|console|terminal|"
    r"shell|prompt|code|log|verbatim|listing|minted)(?:$|[_-])"
    r"|(?:prompt|code|trace|traj|trajectory|transcript|console|terminal|log)(?:box|block)$"
    r"|(?:cli|gui|fail)mode$"
    r"|^trajact"
    r"|(?:case|strategy|source|example)code$"
    r"|^(?:toolcall|caseresponse|errorspan|normalspan|templatebubble|ccsxml|paperresources)$"
    r"|(?:listing|verbatim|transcript|trajectory|trace|prompt|codeblock)$"
    r")"
)

SEMANTIC_SOURCE_DATA_TITLE_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:system|developer|user|judge|agent|translation)[\s_-]*prompt\b"
    r"|\bprompt[\s_-]*(?:template|example|block)?\b"
    r"|\b(?:execution|tool|agent|failure|success)[\s_-]*trace\b"
    r"|\b(?:trajectory|transcript|source[\s_-]*data|benchmark[\s_-]*example)\b"
    r"|\b(?:user[\s_-]*query|demonstration[\s_-]*example)\b"
    r")"
)
SEMANTIC_SOURCE_DATA_FIELD_RE = re.compile(
    r"(?i)^\s*\\(?:textbf|textit|emph)\s*\{"
    r"(?:question|answer|response|correct\s+answer|user\s+query|"
    r"task|role|instruction|input|output(?:\s+format)?|classification|language)"
    r"\s*:?\s*\}"
)
SEMANTIC_CASE_STYLE_RE = re.compile(
    r"(?i)(?:"
    r"\bcasebox\s*="
    r"|success(?:bg|frame)?"
    r"|fail(?:ure)?(?:bg|frame)?"
    r"|成功案例|失败案例"
    r")"
)

# A tcolorbox may be styled through a key declared in the document preamble.
# ``promptbox`` is a style name rather than natural-language title text, so the
# title-only policy below used to miss real prompt templates such as
# ``[promptbox,title={Coarse CoT Template}]``.  Keep the rule deliberately
# narrow: generic theorem/insight boxes are still translated.
SEMANTIC_PROMPT_BOX_STYLE_RE = re.compile(
    r"(?i)(?:^|[\[,{\s])(?:system|developer|user|judge|agent|prompt|"
    r"instruction|template)[_-]?box\b"
)


def _split_env_var(name: str) -> Set[str]:
    raw = os.environ.get(name, "")
    if not raw.strip():
        return set()
    return {item.strip() for item in re.split(r"[,\s]+", raw) if item.strip()}


def soft_text_envs() -> Set[str]:
    return set(SOFT_TEXT_ENVS) | _split_env_var("PAPER_TRANS_EXTRA_SOFT_ENVS")


def hard_protected_envs() -> Set[str]:
    hard = set(BASE_HARD_PROTECTED_ENVS)
    hard.update(_split_env_var("PAPER_TRANS_EXTRA_HARD_ENVS"))
    # Existing one-off fixes now live as policy defaults, but can also be
    # extended through PAPER_TRANS_EXTRA_HARD_ENVS for future papers.
    hard.update({"climode", "guimode", "failmode"})
    return hard


def is_soft_text_env(env: Optional[str]) -> bool:
    return bool(env) and env in soft_text_envs()


def is_dynamic_hard_env(env: Optional[str]) -> bool:
    if not env or is_soft_text_env(env):
        return False
    return bool(DYNAMIC_HARD_ENV_RE.search(env))


def is_hard_protected_env(env: Optional[str]) -> bool:
    if not env or is_soft_text_env(env):
        return False
    return env in hard_protected_envs() or is_dynamic_hard_env(env)


def is_semantic_source_data_env(env: Optional[str]) -> bool:
    """Return whether *env* supports instance-level source-data protection."""
    return bool(env) and env in SEMANTIC_SOURCE_DATA_ENVS


def is_semantic_source_data_opening(
    env: Optional[str],
    opening_line: str,
) -> bool:
    """Classify one environment instance from its ``\\begin`` line.

    This deliberately does not make ``tcolorbox``/``custombox``/``mdframed``
    globally hard-protected.  Ordinary theorem, insight, and explanatory boxes
    still need translation.  Only explicit prompt/trace/example/case semantics
    are treated as verbatim paper source data.
    """
    if not is_semantic_source_data_env(env):
        return False
    line = str(opening_line or "")
    if not re.search(rf"\\begin\{{{re.escape(str(env))}\}}", line):
        return False
    if env == "examplebox":
        # The environment name plus an explicit argument/title is an
        # instance-level declaration that the enclosed material is an example.
        suffix = line.split(rf"\begin{{{env}}}", 1)[-1]
        return bool(suffix.strip())
    if env == "casebox":
        return bool(SEMANTIC_CASE_STYLE_RE.search(line))
    if env == "tcolorbox" and SEMANTIC_CASE_STYLE_RE.search(line):
        return True
    if env == "tcolorbox" and SEMANTIC_PROMPT_BOX_STYLE_RE.search(line):
        return True
    return bool(SEMANTIC_SOURCE_DATA_TITLE_RE.search(line))


def is_semantic_source_data_content(
    env: Optional[str],
    line: str,
) -> bool:
    """Promote a candidate box when its first fields expose source data.

    Benchmark names are open-ended, so a title alone cannot enumerate them
    safely.  A leading ``Question:``, ``Answer:``, or response field inside a
    custom box is a precise, reusable signal without hiding ordinary boxes.
    """
    if env not in {"tcolorbox", "custombox", "casebox", "examplebox"}:
        return False
    return bool(SEMANTIC_SOURCE_DATA_FIELD_RE.search(str(line or "")))


def is_tracked_env(env: Optional[str]) -> bool:
    return (
        is_soft_text_env(env)
        or is_hard_protected_env(env)
        or is_semantic_source_data_env(env)
    )


def tracked_envs() -> Set[str]:
    return (
        soft_text_envs()
        | hard_protected_envs()
        | set(SEMANTIC_SOURCE_DATA_ENVS)
    )


def _archive_target_is_contained(name: str, base: str = "") -> bool:
    """Return whether a POSIX archive path resolves below its extraction root."""
    value = str(name or "")
    if not value or "\x00" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    if path.is_absolute():
        return False
    stack = []
    for part in PurePosixPath(base).parts + path.parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not stack:
                return False
            stack.pop()
            continue
        stack.append(part)
    return bool(stack)


def source_tar_safety_error(
    path: str,
    max_members: int = 50_000,
    max_unpacked_bytes: int = 2 * 1024 * 1024 * 1024,
) -> str:
    """Return a reason when an untrusted arXiv tar is unsafe to extract."""
    try:
        with tarfile.open(path, mode="r:*") as archive:
            unpacked = 0
            member_count = 0
            for member in archive:
                member_count += 1
                if member_count > max_members:
                    return (
                        "archive has too many members: "
                        f"{member_count} > {max_members}"
                    )

                archive_root_entry = (
                    member.isdir()
                    and str(member.name or "").strip("/") in ("", ".")
                )
                if (
                    not archive_root_entry
                    and not _archive_target_is_contained(member.name)
                ):
                    return f"unsafe archive member path: {member.name!r}"
                if member.isdev() or member.isfifo():
                    return f"unsupported archive special file: {member.name!r}"
                if member.isfile():
                    unpacked += max(0, int(member.size or 0))
                    if unpacked > max_unpacked_bytes:
                        return (
                            "archive unpacked size exceeds limit: "
                            f"{unpacked} > {max_unpacked_bytes}"
                        )
                if member.issym():
                    parent = str(PurePosixPath(member.name).parent)
                    if not _archive_target_is_contained(
                        member.linkname,
                        base=parent,
                    ):
                        return (
                            f"unsafe archive symlink: {member.name!r} -> "
                            f"{member.linkname!r}"
                        )
                elif member.islnk():
                    if not _archive_target_is_contained(member.linkname):
                        return (
                            f"unsafe archive hardlink: {member.name!r} -> "
                            f"{member.linkname!r}"
                        )
    except (OSError, tarfile.TarError) as exc:
        return f"invalid tar archive: {exc}"
    return ""


TEX_SHELL_ESCAPE_FLAG_RE = re.compile(
    r"(?<!\S)-{1,2}(?:(?:no-)?shell-escape|"
    r"(?:enable|disable)-write18)(?=\s|$)",
    re.IGNORECASE,
)
TEX_ENGINE_COMMAND_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])(?P<engine>"
    r"\"(?:/[^\"\s]+/)?(?:pdf|xe|lua)latex\"|"
    r"'(?:/[^'\s]+/)?(?:pdf|xe|lua)latex'|"
    r"(?:/[^\s'\";|&]+/)?(?:pdf|xe|lua)latex"
    r")(?=\s|$)",
    re.IGNORECASE,
)


def force_no_tex_shell_escape(command: str) -> str:
    """Remove conflicting write18 flags and force each TeX engine safe."""
    value = TEX_SHELL_ESCAPE_FLAG_RE.sub("", str(command or ""))
    value = re.sub(r"[ \t]{2,}", " ", value)
    return TEX_ENGINE_COMMAND_RE.sub(
        lambda match: match.group("engine") + " -no-shell-escape",
        value,
    )


def discover_tcb_listing_envs(content: str) -> Set[str]:
    envs = set()
    for pat in (
        r"\\newtcblisting\s*\{([A-Za-z][A-Za-z0-9*_-]*)\}",
        r"\\DeclareTCBListing\s*\{([A-Za-z][A-Za-z0-9*_-]*)\}",
    ):
        envs.update(re.findall(pat, content))
    return envs


def discover_envs(content: str) -> Set[str]:
    return set(re.findall(r"\\begin\{([^}]+)\}", content or ""))


def verbatim_restore_envs(*contents: str, extra_envs: Iterable[str] = ()) -> Set[str]:
    envs = set(BASE_VERBATIM_RESTORE_ENVS)
    envs.update(_split_env_var("PAPER_TRANS_EXTRA_RESTORE_ENVS"))
    envs.update(extra_envs)
    for content in contents:
        envs.update(discover_tcb_listing_envs(content))
        envs.update(env for env in discover_envs(content) if is_dynamic_hard_env(env))
    return envs


LLM_ARTIFACT_PATTERNS = (
    # Occasionally the model leaks a serialized response as a standalone TeX
    # line. These synthetic payloads are not paper content, and literal ``\n``
    # escapes inside them break compilation.
    re.compile(
        r'(?m)^[ \t]*"translation"\s*:\s*"(?:\\.|[^"\\])*"\s*,?[ \t]*$'
    ),
    re.compile(
        r'(?m)^[ \t]*\[\s*"(?:\\.|[^"\\])*"'
        r'(?:\s*,\s*"(?:\\.|[^"\\])*")*\s*\][ \t]*$'
    ),
    re.compile(
        r"\n\\section\{引言\}\s*\n\s*在过去的几十年中.*?"
        r"我们希望本工作能够为相关领域提供新的思路和工具。\s*",
        re.DOTALL,
    ),
    re.compile(
        r"Please provide the section from the English academic paper that you "
        r"would like me to translate into Chinese\.",
        re.IGNORECASE,
    ),
    re.compile(r"Please provide[^。\n]*?(?:Chinese|中文)[^。\n]*(?:\.|。)?", re.IGNORECASE),
    re.compile(r"Please provide the text you would like me to translate\.", re.IGNORECASE),
    re.compile(r"Please provide the text you want me to translate\.", re.IGNORECASE),
    re.compile(r"Please provide the English text you want me to translate\.", re.IGNORECASE),
    re.compile(r"Please provide the English section you want me to translate\.", re.IGNORECASE),
    re.compile(r"\(?Please provide the section you want translated\.\)?", re.IGNORECASE),
    re.compile(r"\.?\s*Please provide the section you would like me to translate\.", re.IGNORECASE),
    re.compile(r"\.?\s*Please provide the English text you want to translate\.", re.IGNORECASE),
    re.compile(r"\.?\s*Please provide the English academic paper section for translation\.", re.IGNORECASE),
    re.compile(r"\.?\s*Please provide the English academic paper section you want translated\.", re.IGNORECASE),
    re.compile(r"\.?\s*Please share the text you want translated\.", re.IGNORECASE),
    re.compile(r"\.?\s*Please share the section you want to be translated\.", re.IGNORECASE),
    re.compile(r"If you provide the section you want translated, I can proceed\.", re.IGNORECASE),
    re.compile(r"If you provide the English academic paper section, I will translate it for you accordingly\.", re.IGNORECASE),
    re.compile(r"If you have any specific section you want translated, please provide the text\.", re.IGNORECASE),
    re.compile(r"If you provide the specific text, I can translate it accordingly\.", re.IGNORECASE),
    re.compile(r"If you provide the English academic paper section, I will translate it accordingly\.", re.IGNORECASE),
    re.compile(r"as per your instructions\.\s*(?=Please provide|$)", re.IGNORECASE),
    re.compile(r"Certainly!\s*(?=[\u4e00-\u9fff])", re.IGNORECASE),
    re.compile(r"Below is the translated text(?: in Chinese)?:?", re.IGNORECASE),
    re.compile(r"Below is a section from an English academic paper, translated into Chinese(?:\.|:)?", re.IGNORECASE),
    re.compile(r"Below is the translation of your provided English academic paper section into Chinese\.?", re.IGNORECASE),
    re.compile(r"Below is the section you provided translated into Chinese\.?", re.IGNORECASE),
    re.compile(r"Below is the translated Chinese text of the provided English academic paper section(?:\.|:)?", re.IGNORECASE),
    re.compile(r"Below is the Chinese translation of the provided English academic paper section[^:\n]*(?:\.|:)?", re.IGNORECASE),
    re.compile(r"Below is the English academic paper section for translation\.\s*", re.IGNORECASE),
    re.compile(r"Below is an English academic paper section, translated into Chinese[^:\n]*(?:\.|:)?", re.IGNORECASE),
    re.compile(r"LaTeX commands and equations are kept unchanged\.?", re.IGNORECASE),
    re.compile(r"All LaTeX commands and equations have been kept intact\.?", re.IGNORECASE),
    re.compile(r"LaTeX commands have been kept intact as requested\.?", re.IGNORECASE),
    re.compile(r"请提供您需要翻译的英文学术论文部分内容。"),
    re.compile(r"请提供需要翻译的英文学术论文部分内容。"),
    re.compile(r"请提供您需要翻译的英文学术论文部分。"),
    re.compile(r"请提供您需要翻译的英文论文部分内容。"),
    re.compile(r"请提供需要翻译的英文论文部分内容。"),
    re.compile(r"请提供您需要翻译的具体英文内容。"),
    re.compile(r"请提供需要翻译的具体英文内容。"),
    re.compile(r"请提供需要翻译的具体英文段落内容。"),
    re.compile(r"好的，请提供需要翻译的英文部分。"),
    re.compile(r"(?:好的|当然|可以)，?请提供您?希望(?:我)?翻译的英文(?:学术论文)?(?:部分|内容|段落)?。?"),
    re.compile(r"(?:好的|当然|可以)，?请提供您?需要翻译的英文(?:学术论文)?(?:部分|内容|段落)?。?"),
    re.compile(r"请提供您?希望(?:我)?翻译的英文(?:学术论文)?(?:部分|内容|段落)?。?"),
    re.compile(r"请提供您?要翻译的英文(?:学术论文)?(?:部分|内容|段落)?。?"),
    re.compile(r"请提供[^。\n]*?(?:论文|文本)[^。\n]*?(?:。|$)"),
    re.compile(r"下面是一篇英文学术论文的部分内容，翻译成中文如下。请注意保留所有的latex命令不变："),
    re.compile(r"抱歉，您提供的文本仅包含[^。\n]*?(?:。|$)"),
    re.compile(r"机器学习在过去几十年中取得了显著的进展\\cite\{smith2020advances\}。.*?\\cite\{lecun2015deep\}。", re.DOTALL),
    re.compile(r"本文提出了一种基于深度学习的新方法，用于图像分类任务。.*?探索其在其他视觉任务中的应用潜力。", re.DOTALL),
    re.compile(r"近年来，深度学习在图像识别、自然语言处理等领域取得了显著进展.*?实验部分将在多个公开数据集上验证所提方法的有效性，并与现有主流方法进行对比分析。", re.DOTALL),
    re.compile(r"\\section\{引言\}\s*在过去的几十年里，机器学习已经成为人工智能领域的核心方法之一.*?提出若干有待解决的挑战。", re.DOTALL),
    re.compile(r"\\section\{相关工作\}\s*近年来，深度学习在图像识别、自然语言处理等领域取得了显著进展.*?半监督分类的准确率。", re.DOTALL),
    re.compile(r"在现代计算机科学的发展过程中，机器学习技术得到了广泛的应用。.*?\\cite\{mnih2015human\}。", re.DOTALL),
    re.compile(r"近年来，迁移学习作为一种有效的方法被提出.*?\\cite\{mnih2015human\}。", re.DOTALL),
    re.compile(r"为了解决数据不足的问题，许多研究关注于半监督学习和无监督学习方法\\cite\{lecun2015deep\}。此外，迁移学习.*?仍然是一个挑战。", re.DOTALL),
)

LLM_REQUEST_FAILURE_MARKERS = (
    "[Local Message] 警告，线程",
    "Traceback",
    "Too Many Requests",
    "Rate limit reached",
    "429 Client Error",
    "Error code: 429",
    "insufficient_user_quota",
)

_QUOTA_ERROR_PREFIX_RE = re.compile(
    r"^\s*(?:error\b|错误\b|失败\b|runtimeerror\b|traceback\b|"
    r"\[local message\]|\{\s*[\"']error[\"']\s*:)",
    re.IGNORECASE,
)
_QUOTA_ERROR_TERMS = (
    "balance is insufficient",
    "insufficient balance",
    "quota exceeded",
    "quota exhausted",
    "余额不足",
    "额度不足",
)


def llm_translation_response_failed(text: str) -> bool:
    """Return whether a chunk response is an upstream request failure payload."""
    value = text or ""
    return not value.strip() or any(marker in value for marker in LLM_REQUEST_FAILURE_MARKERS)


def llm_translation_response_quota_failed(text: str) -> bool:
    value = str(text or "").strip().lower()
    if "insufficient_user_quota" in value:
        return True
    return bool(_QUOTA_ERROR_PREFIX_RE.search(value) and any(
        term in value for term in _QUOTA_ERROR_TERMS
    ))


# These labels are model-task metadata, not paper text.  In particular, a
# three-line block such as ``Classification: Academic Translation`` / ``Task:
# English to Chinese`` / ``Language: Chinese`` is a known prompt echo that can
# replace an entire LaTeX list item.  Reject it before merge instead of trying
# to regex-delete the already-corrupted output afterwards.
LLM_TRANSLATION_TASK_ECHO_RE = re.compile(
    r"(?ism)(?:(?=.*\bclassification\s*:\s*academic\s+translation\b)"
    r"(?=.*\btask\s*:\s*english\s+to\s+chinese\b)"
    r"(?=.*\blanguage\s*:\s*chinese\b)"
    r"|^[ \t]*不要修改任何[ \t]*LaTeX[ \t]*命令[^\n{}]{0,180}保持原样[。.!！]?[ \t]*$"
    r"|^[ \t]*阅读[：:]用户要求翻译[^\n]{0,180}系统提示要求翻译[^\n]{0,180}$"
    r"|\bI appreciate the request, but I need to clarify:"
    r".{0,250}\bnot an academic paper section\b"
    r"|\bIt looks like the paper section didn't come through;"
    r"[^\n]{0,180}\bPlease paste the LaTeX text you want translated\b)"
)

_CRITICAL_LATEX_COMMAND_RE = re.compile(
    r"\\(?P<name>begin|end|item|caption|captionof|section|subsection|subsubsection|"
    r"paragraph|subparagraph|label|ref|eqref|autoref|cref|Cref|[A-Za-z]+name)\*?\b"
)
_MOVABLE_REFERENCE_COMMANDS = frozenset({
    "cite", "citep", "citet", "citealt", "citealp", "ref", "eqref",
    "pageref", "autoref", "cref", "Cref",
})
_REFERENCE_RESTORE_COMMAND_RE = re.compile(
    r"\\(?:ref|eqref|autoref|cref|Cref|pageref)\*?"
    r"(?:\[[^\]]*\]){0,2}\{[^{}]*\}"
)

_SINGLE_HEADING_WRAPPER_RE = re.compile(
    r"\A\s*\\(?:section|subsection|subsubsection|paragraph|subparagraph)"
    r"\*?\s*\{"
)

_BARE_HALLUCINATED_HEADING_RE = re.compile(
    r"\\(?P<name>section|subsection|subsubsection|paragraph|subparagraph)"
    r"(?:\*)?(?![A-Za-z@])(?!(?:\s*)\{)"
)

_BARE_HEADING_LABELS = {
    "section": "章节",
    "subsection": "小节",
    "subsubsection": "小节",
    "paragraph": "段落",
    "subparagraph": "段落",
}


def _without_unescaped_comments(text: str) -> str:
    """Remove TeX comments before comparing structural command signatures."""
    lines = []
    for line in (text or "").splitlines(keepends=True):
        cut = len(line)
        for index, char in enumerate(line):
            if char != "%":
                continue
            slashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                slashes += 1
                cursor -= 1
            if slashes % 2 == 0:
                cut = index
                break
        lines.append(line[:cut])
    return "".join(lines)


def _unescaped_brace_balance(text: str) -> int:
    """Return the net balance of uncommented, unescaped TeX braces."""
    balance = 0
    for line in _without_unescaped_comments(text).splitlines(keepends=True):
        for index, char in enumerate(line):
            if char not in "{}":
                continue
            slashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                slashes += 1
                cursor -= 1
            if slashes % 2:
                continue
            balance += 1 if char == "{" else -1
    return balance


def _critical_latex_signature(
    text: str,
) -> Tuple[Tuple[str, ...], Tuple[Tuple[str, int], ...]]:
    """Return structural commands and an exact citation-call multiset.

    This is intentionally a small structural subset, not a textual similarity
    check: normal Chinese translation may change every word, but it must not
    create a section, drop list items, or change a citation from the chunk.
    Non-reference structural command order remains significant. Reference
    placement may move naturally in Chinese. The command, star, keys, numeric locators, and
    duplicate counts must remain exact; natural-language optional notes such
    as ``Figure`` may be translated.
    """
    value = _without_unescaped_comments(
        strip_inline_code_commands(extract_translation_fragment(text))
    )
    commands = tuple(
        match.group("name").lower()
        for match in _CRITICAL_LATEX_COMMAND_RE.finditer(value)
    )
    citations = tuple(sorted(Counter(
        (
            match.group("command").lower()
            + (match.group("star") or "")
            + "["
            + ",".join(re.findall(r"\d+(?:\.\d+)?", match.group("options")))
            + "]{"
            + ",".join(
                key.strip()
                for key in match.group("keys").split(",")
            )
            + "}"
        )
        for match in CITATION_IDENTITY_RE.finditer(value)
    ).items()))
    return commands, citations


def _critical_commands_equivalent(
    source_commands: Tuple[str, ...],
    response_commands: Tuple[str, ...],
) -> bool:
    """Allow citation/reference commands to move with Chinese word order."""
    if source_commands == response_commands:
        return True
    movable = _MOVABLE_REFERENCE_COMMANDS
    source_fixed = tuple(command for command in source_commands if command not in movable)
    response_fixed = tuple(command for command in response_commands if command not in movable)
    if source_fixed != response_fixed:
        return False
    return Counter(
        command for command in source_commands if command in movable
    ) == Counter(
        command for command in response_commands if command in movable
    )


def llm_translation_structure_evidence(source: str, response: str):
    """Return a deterministic diff for a rejected translation response.

    The response gate deliberately compares only a small safety-critical LaTeX
    subset.  A short text preview can make a dropped later ``\\paragraph`` or
    citation look identical to its source, so callers need the complete
    signatures and *directional* citation multiset differences in their error
    log.  This helper is diagnostic only; it does not relax the gate.
    """
    source_commands, source_citations = _critical_latex_signature(source)
    response_commands, response_citations = _critical_latex_signature(response)
    source_counts = Counter(dict(source_citations))
    response_counts = Counter(dict(response_citations))
    return {
        "source_commands": source_commands,
        "response_commands": response_commands,
        "source_citations_only": tuple(sorted(
            (source_counts - response_counts).items()
        )),
        "response_citations_only": tuple(sorted(
            (response_counts - source_counts).items()
        )),
    }


def _matching_unescaped_brace(text: str, opening: int) -> int:
    """Return the matching brace index, or ``-1`` for an unbalanced group."""
    depth = 0
    for index in range(opening, len(text)):
        char = text[index]
        if char not in "{}":
            continue
        slashes = 0
        cursor = index - 1
        while cursor >= 0 and text[cursor] == "\\":
            slashes += 1
            cursor -= 1
        if slashes % 2:
            continue
        if char == "{":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return index
            if depth < 0:
                return -1
    return -1


def normalize_llm_translation_response(source: str, response: str) -> str:
    r"""Normalize one provably spurious heading command in a bare fragment.

    GPT occasionally sees a caption argument that the splitter has correctly
    detached from ``\caption{...}``, then wraps its translation in
    ``\section{...}``.  Accept only that recoverable shape: the source itself
    has no critical structural command, the complete response is exactly one
    balanced heading wrapper, and its inner critical commands/citations match
    the source.  Any extra paragraph or second command leaves the response
    unchanged so the normal structure gate rejects it.
    """
    source_value = extract_translation_fragment(source)
    response_value = response if isinstance(response, str) else str(response or "")
    if not source_value.strip() or not response_value.strip():
        return response_value
    response_value = _rewrap_braced_prose_response(source_value, response_value)
    source_commands, source_citations = _critical_latex_signature(source_value)

    # A model can preserve the command token but drop the opening brace of a
    # text macro (``\\textbf质量控制 }``).  That output is structurally
    # equivalent to the source after restoring exactly one missing argument
    # delimiter; accepting it here avoids burning both bounded retries on a
    # deterministic TeX typo.  Keep the repair narrow to known text commands,
    # equal command/citation signatures, and a final brace balance match.
    repaired = _repair_missing_text_command_braces(
        source_value,
        response_value,
        source_commands,
        source_citations,
    )
    if repaired != response_value:
        response_value = repaired

    # A short leading paragraph heading can be dropped when the upstream
    # splitter detaches its body.  Restore the exact source heading only when
    # the response otherwise has the same citations and no competing critical
    # command; this keeps structure deterministic without inventing a title.
    heading_match = _SINGLE_HEADING_WRAPPER_RE.match(source_value)
    if heading_match:
        heading_open = heading_match.end() - 1
        heading_close = _matching_unescaped_brace(source_value, heading_open)
        if heading_close >= 0:
            source_heading = source_value[:heading_close + 1]
            response_commands, response_citations = _critical_latex_signature(
                response_value
            )
            source_heading_commands, source_heading_citations = (
                _critical_latex_signature(source_heading)
            )
            candidate = source_heading + response_value
            if (
                source_heading_commands
                and not response_commands
                and response_citations == source_heading_citations
                and _critical_latex_signature(candidate)
                == (source_commands, source_citations)
                and _unescaped_brace_balance(candidate)
                == _unescaped_brace_balance(source_value)
            ):
                response_value = candidate

    # Splitter boundaries can leave one or two braces belonging to the
    # surrounding TeX node outside the fragment.  Preserve that boundary when
    # the model drops it, but only when critical command/citation signatures
    # remain identical.  This repairs ``...blocks}.`` -> ``...块。`` without
    # accepting a response that actually changed a command argument.
    source_balance = _unescaped_brace_balance(source_value)
    response_balance = _unescaped_brace_balance(response_value)

    # A model sometimes appends one spurious closing brace.  Remove it before
    # considering boundary repair; otherwise balancing by prepending ``{``
    # would wrap the entire translated fragment unnecessarily.
    stripped_response = response_value.rstrip()
    if (
        stripped_response.endswith("}")
        and response_balance == source_balance - 1
    ):
        candidate = (
            stripped_response[:-1]
            + response_value[len(stripped_response):]
        )
        candidate_commands, candidate_citations = _critical_latex_signature(candidate)
        if (
            _unescaped_brace_balance(candidate) == source_balance
            and candidate_commands == source_commands
            and candidate_citations == source_citations
        ):
            response_value = candidate
            response_balance = source_balance

    delta = source_balance - response_balance
    if delta and abs(delta) <= 2:
        corrected = response_value
        if delta > 0:
            corrected = "{" * delta + corrected
        else:
            corrected = corrected + "}" * (-delta)
        corrected_commands, corrected_citations = _critical_latex_signature(
            corrected
        )
        if (
            _unescaped_brace_balance(corrected) == source_balance
            and corrected_commands == source_commands
            and corrected_citations == source_citations
        ):
            response_value = corrected

    # A common relay/model failure is an otherwise well-formed citation with
    # an empty key list (``\\citep{,}`` or ``\\citep{}``). When the response
    # contains the same citation commands in the same order, replace only
    # those empty payloads with the exact source calls. The final signature
    # must still match byte-for-byte, so this does not relax the gate.
    source_citation_matches = list(CITATION_IDENTITY_RE.finditer(source_value))
    response_citation_matches = list(CITATION_IDENTITY_RE.finditer(response_value))
    if (
        len(source_citation_matches) == len(response_citation_matches)
        and source_citation_matches
        and all(
            (
                source_match.group("command").lower(),
                source_match.group("star") or "",
                source_match.group("options"),
            )
            == (
                response_match.group("command").lower(),
                response_match.group("star") or "",
                response_match.group("options"),
            )
            for source_match, response_match in zip(
                source_citation_matches,
                response_citation_matches,
            )
        )
    ):
        restored = response_value
        changed = False
        for source_match, response_match in reversed(
            list(zip(source_citation_matches, response_citation_matches))
        ):
            response_keys = response_match.group("keys")
            if re.search(r"[A-Za-z0-9]", response_keys):
                continue
            restored = (
                restored[:response_match.start()]
                + source_match.group(0)
                + restored[response_match.end():]
            )
            changed = True
        if changed and _critical_latex_signature(restored) == (
            source_commands,
            source_citations,
        ):
            response_value = restored

    source_citation_payloads = Counter(CITATION_COMMAND_RE.findall(source_value))
    response_citation_payloads = Counter(CITATION_COMMAND_RE.findall(response_value))
    missing_citations = list(
        (source_citation_payloads - response_citation_payloads).elements()
    )
    extra_citations = list(
        (response_citation_payloads - source_citation_payloads).elements()
    )
    if missing_citations and not extra_citations:
        candidate = response_value.rstrip() + " " + " ".join(missing_citations)
        if (
            _critical_latex_signature(candidate)
            == (source_commands, source_citations)
            and _unescaped_brace_balance(candidate)
            == _unescaped_brace_balance(source_value)
        ):
            response_value = candidate
    elif extra_citations and not missing_citations:
        candidate = CITATION_COMMAND_RE.sub("", response_value)
        if (
            _critical_latex_signature(candidate)
            == (source_commands, source_citations)
            and _unescaped_brace_balance(candidate)
            == _unescaped_brace_balance(source_value)
        ):
            response_value = candidate

    if source_commands:
        # The safe trailing-brace repair above is valid for fragments that
        # also contain critical commands. All broader wrapper normalization
        # below remains restricted to command-free source fragments.
        # A bounded retry can translate the prose correctly but omit a trailing
        # movable reference when the splitter boundary falls immediately
        # before it. Restore only exact reference payloads that exist in the
        # source, and only when every non-movable command/citation still agrees.
        source_fixed = tuple(
            command for command in source_commands
            if command not in _MOVABLE_REFERENCE_COMMANDS
        )
        response_fixed = tuple(
            command for command in _critical_latex_signature(response_value)[0]
            if command not in _MOVABLE_REFERENCE_COMMANDS
        )
        if source_fixed == response_fixed:
            source_refs = Counter(
                _REFERENCE_RESTORE_COMMAND_RE.findall(source_value)
            )
            response_refs = Counter(
                _REFERENCE_RESTORE_COMMAND_RE.findall(response_value)
            )
            missing_refs = list((source_refs - response_refs).elements())
            if missing_refs:
                candidate = response_value.rstrip() + "".join(
                    "~" + reference for reference in missing_refs
                )
                candidate_commands, candidate_citations = _critical_latex_signature(
                    candidate
                )
                if (
                    _critical_commands_equivalent(source_commands, candidate_commands)
                    and source_citations == candidate_citations
                    and _unescaped_brace_balance(source_value)
                    == _unescaped_brace_balance(candidate)
                ):
                    response_value = candidate
        return response_value

    # A second recurring model error translates the ordinary word "section"
    # into a *bare* TeX command, for example ``（第 \section）``.  A heading
    # command without its braced argument is never a valid translation of bare
    # prose.  Recover exactly one such addition and retain the strict citation
    # and structural-signature checks below.
    bare_headings = list(_BARE_HALLUCINATED_HEADING_RE.finditer(response_value))
    if len(bare_headings) == 1:
        normalized = _BARE_HALLUCINATED_HEADING_RE.sub(
            lambda match: _BARE_HEADING_LABELS[match.group("name").lower()],
            response_value,
            count=1,
        )
        normalized_commands, normalized_citations = _critical_latex_signature(
            normalized
        )
        if (
            normalized_commands == source_commands
            and normalized_citations == source_citations
        ):
            return normalized

    opening_match = _SINGLE_HEADING_WRAPPER_RE.match(response_value)
    if not opening_match:
        return response_value
    opening = opening_match.end() - 1
    closing = _matching_unescaped_brace(response_value, opening)
    if closing < 0 or response_value[closing + 1:].strip():
        return response_value

    inner = response_value[opening + 1:closing]
    inner_commands, inner_citations = _critical_latex_signature(inner)
    if inner_commands != source_commands or inner_citations != source_citations:
        return response_value
    return inner


_TEXT_COMMAND_TOKEN_RE = re.compile(
    r"\\(?P<name>textbf|textit|texttt|textsc|textrm|textsf|textsl|textup|"
    r"textmd|textnormal|emph|underline|sout|uwave|colorbox|fcolorbox|"
    r"captionof)\*?",
    re.IGNORECASE,
)
_MALFORMED_TEXT_COMMAND_RE = re.compile(
    r"\\(?P<name>textbf|textit|texttt|textsc|textrm|textsf|textsl|textup|"
    r"textmd|textnormal|emph|underline|sout|uwave)\*?"
    r"(?!\s*\{)(?P<body>[\u4e00-\u9fff][^{}\r\n]*?)\}",
    re.IGNORECASE,
)


def _command_argument_opening(text: str, end: int) -> int:
    """Return the index after optional options, or ``-1`` for malformed use."""
    index = end
    while index < len(text) and text[index].isspace():
        index += 1
    if index < len(text) and text[index] == "*":
        index += 1
        while index < len(text) and text[index].isspace():
            index += 1
    while index < len(text) and text[index] == "[":
        closing = text.find("]", index + 1)
        if closing < 0:
            return -1
        index = closing + 1
        while index < len(text) and text[index].isspace():
            index += 1
    return index


def _repair_missing_text_command_braces(
    source: str,
    response: str,
    source_commands: Tuple[str, ...],
    source_citations: Tuple[Tuple[str, int], ...],
) -> str:
    """Restore one dropped opening brace in a known text macro response."""
    source_matches = list(_TEXT_COMMAND_TOKEN_RE.finditer(source))
    response_matches = list(_TEXT_COMMAND_TOKEN_RE.finditer(response))
    if not source_matches or len(source_matches) != len(response_matches):
        return response
    if _critical_latex_signature(response)[0] != source_commands:
        return response
    if _critical_latex_signature(response)[1] != source_citations:
        return response

    malformed = []
    for source_match, response_match in zip(source_matches, response_matches):
        if source_match.group("name").lower() != response_match.group("name").lower():
            return response
        source_open = _command_argument_opening(source, source_match.end())
        response_open = _command_argument_opening(response, response_match.end())
        if source_open < 0 or response_open < 0:
            return response
        if source[source_open:source_open + 1] == "{" and response[response_open:response_open + 1] != "{":
            malformed.append(response_open)
        elif source[source_open:source_open + 1] != response[response_open:response_open + 1]:
            return response
    if len(malformed) != 1:
        return response
    opening = malformed[0]
    candidate = response[:opening] + "{" + response[opening:]
    if _unescaped_brace_balance(candidate) != _unescaped_brace_balance(source):
        return response
    if _critical_latex_signature(candidate) != (source_commands, source_citations):
        return response
    return candidate


def repair_missing_text_command_opening_braces(text: str) -> Tuple[str, int]:
    """Repair malformed CJK text macros in an already-generated TeX file."""
    def replace(match):
        return "\\" + match.group("name") + "{" + match.group("body") + "}"

    return _MALFORMED_TEXT_COMMAND_RE.subn(replace, text or "")


def normalize_llm_translation_payload(payload, sources: Iterable[str]) -> List[int]:
    """Normalize alternating ``[input, response, ...]`` results in place."""
    changed = []
    source_items = list(sources)
    for index, source in enumerate(source_items):
        response_index = index * 2 + 1
        if response_index >= len(payload):
            break
        response = payload[response_index]
        normalized = normalize_llm_translation_response(source, response)
        if normalized == response:
            continue
        payload[response_index] = normalized
        changed.append(index)
    return changed


def llm_translation_response_invalid(source: str, response: str) -> str:
    """Return a merge-blocking reason for a fabricated/corrupted response.

    The caller retries this exact slot serially.  Returning a reason rather
    than rewriting the response ensures a hallucinated paragraph can never
    enter the final TeX merely because it is syntactically compilable.
    """
    source_value = extract_translation_fragment(source)
    value = response or ""
    if Counter(_python_output_comments(source_value)) != Counter(_python_output_comments(value)):
        return "protected_source_data_modified"
    # URLs are literal payloads, unlike href's visible translated caption.
    # Validate before the prose probe hides URL commands and their arguments.
    url_payload = re.compile(r"\\(?:url|nolinkurl|href)\s*\{([^{}]*)\}")
    if Counter(url_payload.findall(source_value)) != Counter(url_payload.findall(value)):
        return "latex_url_payload_mismatch"
    # A protected inline prompt/schema should have been removed by the
    # splitter.  If an upstream boundary nevertheless leaks a complete block,
    # accept only an exact pass-through and force a retry for any mutation.
    # This prevents prompt-injection text from becoming a translated response.
    if is_inline_prompt_source_data_block(source_value):
        if value == source_value:
            return ""
        return "protected_source_data_modified"
    if is_structural_input_command_fragment(source_value):
        if value == source_value:
            return ""
        return "protected_source_data_modified"
    if (LLM_TRANSLATION_TASK_ECHO_RE.search(value)
            and not LLM_TRANSLATION_TASK_ECHO_RE.search(source_value)):
        return "translation_task_echo"
    if is_structural_command_data_fragment(source_value):
        if value == source_value:
            return ""
        source_commands = tuple(re.findall(r"\\[A-Za-z@]+", source_value))
        response_commands = tuple(re.findall(r"\\[A-Za-z@]+", value))
        if (
            source_commands == response_commands
            and _unescaped_brace_balance(source_value)
            == _unescaped_brace_balance(value)
        ):
            return ""
        return "protected_source_data_modified"
    # Upstream's fallback for a brace-level mismatch splices the untranslated
    # source tail back into an otherwise valid Chinese response. Reject the
    # malformed slot before merge so the serialized retry can repair it.
    if _unescaped_brace_balance(source_value) != _unescaped_brace_balance(value):
        return "latex_brace_balance_mismatch"

    source_commands, source_citations = _critical_latex_signature(source)
    response_commands, response_citations = _critical_latex_signature(value)
    if not _critical_commands_equivalent(source_commands, response_commands):
        return "critical_latex_structure_mismatch"
    if source_citations != response_citations:
        return "citation_structure_mismatch"
    return ""


STRUCTURAL_RETRY_INSTRUCTION = (
    "\n\nOn this retry, preserve every LaTeX command and its arguments, "
    "including all citation, reference, label, and section commands. "
    "Translate prose only; do not omit, rename, reorder, or invent LaTeX "
    "commands or citation keys."
)


def translation_retry_system_prompt(prompt: str, reason: str) -> str:
    """Add a bounded retry instruction for structural or language failures."""
    value = str(prompt or "")
    if reason not in {
        "critical_latex_structure_mismatch",
        "citation_structure_mismatch",
        "latex_brace_balance_mismatch",
        "latex_url_payload_mismatch",
        "request_or_untranslated",
    }:
        return value
    if STRUCTURAL_RETRY_INSTRUCTION.strip() in value:
        if reason != "request_or_untranslated":
            return value
    if reason == "request_or_untranslated":
        instruction = (
            "\n\nOn this retry, translate every natural-language English word in the "
            "fragment; do not copy an English sentence or heading. Keep only "
            "proper names, math, URLs, and LaTeX commands unchanged. If the "
            "fragment is an outer-brace-wrapped prose entry such as "
            "{A scientific document corpus.}, the braces are TeX grouping, "
            "not an identifier list: translate the prose inside them and "
            "return the same outer braces."
        )
    else:
        instruction = STRUCTURAL_RETRY_INSTRUCTION
    if instruction.strip() in value:
        return value
    return value + instruction


TRANSLATION_PROMPT_MARKERS = (
    "Answer me only with the translated text:\n\n",
    "Answer me only with the translated text:\r\n\r\n",
)
INLINE_CODE_COMMAND_RE = re.compile(
    r"\\(?:[A-Za-z@]*tt|code|cmd|path|url|nolinkurl)\*?"
    r"(?:\[[^\]]*\])?\{[^{}]*\}"
)
INLINE_CODE_OPEN_RE = re.compile(
    r"\\(?:[A-Za-z@]*tt|code|cmd|path|url|nolinkurl)\*?"
    r"(?:\[[^\]]*\])?\{"
)
CITATION_COMMAND_RE = re.compile(
    r"\\(?:cite|citep|citet|citenum|citealp|citeauthor|citeyear|parencite|textcite)"
    r"\*?(?:\[[^\]]*\]){0,2}\{[^{}]*\}",
    re.IGNORECASE,
)
CITATION_IDENTITY_RE = re.compile(
    r"(?P<command>\\(?:cite|citep|citet|citealp|citeauthor|citeyear|"
    r"parencite|textcite))(?P<star>\*)?"
    r"(?P<options>(?:\[[^\]]*\]){0,2})\{(?P<keys>[^{}]*)\}",
    re.IGNORECASE,
)
REFERENCE_PAYLOAD_COMMAND_RE = re.compile(
    r"\\(?:label|ref|eqref|pageref|autoref|cref|Cref|lemref)\*?"
    r"(?:\[[^\]]*\]){0,2}\{[^{}]*\}",
    re.IGNORECASE,
)
MATH_SPAN_RE = re.compile(
    r"(?<!\\)\$\$.*?(?<!\\)\$\$|(?<!\\)\$(?:\\\$|[^$])*?(?<!\\)\$|(?<!\\)\\\(.*?(?<!\\)\\\)|(?<!\\)\\\[.*?(?<!\\)\\\]",
    re.DOTALL,
)
_CATALOG_NAME_WORDS = {
    "dbt",
    # Canonical lowercase command/tool names, not translatable prose.
    "qpdf", "xmllint", "jq", "sed", "gawk", "sox", "exiftool", "wkhtmltopdf",
    "strace", "bpftrace", "iotop", "pytest", "perf",
    "audio",
    "base",
    "chat",
    "flash",
    "instruct",
    "large",
    "medium",
    "mini",
    "model",
    "omni",
    "pro",
    "small",
    "turbo",
}
_CATALOG_PROSE_WORDS = {
    "achieve",
    "achieves",
    "are",
    "compare",
    "compares",
    "evaluate",
    "evaluates",
    "include",
    "includes",
    "is",
    "outperform",
    "outperforms",
    "propose",
    "proposes",
    "report",
    "reports",
    "show",
    "shows",
    "use",
    "uses",
    "were",
}
_CATALOG_CONNECTOR_WORDS = {"and", "or", "plus", "with"}

# These commands render an external source/code file.  Their optional style
# list and path are TeX syntax, never translatable prose; a stateful line
# policy below keeps a multiline invocation intact.
STRUCTURAL_INPUT_COMMAND_RE = re.compile(
    r"\\(?:VerbatimInput|verbatiminput|lstinputlisting|inputminted|"
    r"includegraphics\*?|prompttext)\b"
    r"|\\input[A-Za-z@]*(?=\s*(?:\[[^\]]*\]\s*)?\{)",
    re.IGNORECASE,
)
AFFILIATION_MARKER_RE = re.compile(
    r"^\s*(?:\\(?:textsuperscript|affmark)\s*\{[^{}]+\}\s*)+",
    re.IGNORECASE,
)

# High-precision signal for a *partial* Chinese translation.  These are
# grammatical glue words, not a generic English-word blacklist: model names,
# paper titles, table labels, code and citations must remain legal output.
MIXED_ENGLISH_CLAUSE_GLUE_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "by", "each", "for", "from", "if", "in", "into", "is", "it", "its",
    "of", "on", "or", "our", "that", "the", "their", "then", "these",
    "this", "those", "to", "was", "we", "were", "when", "where", "which",
    "while", "with",
})
MIXED_ENGLISH_WORD_RE = re.compile(r"\b[A-Za-z][A-Za-z'-]{1,}\b")
SOURCE_DATA_INLINE_MACRO_OPEN_RE = re.compile(
    r"\\(?:fbtask|fbtraj|fbresult)\*?(?:\[[^\]]*\])?\{",
    re.IGNORECASE,
)
PROMPT_TEMPLATE_LINE_RE = re.compile(
    r"(?i)(?:"
    r"\bdo\s+not\s+renumber\b"
    r"|\b(?:rules|rubrics|output\s+format|doc\s+set)\s*:"
    r"|\b(?:query|answer)\s*:"
    r")"
)
TRANSLATION_PROMPT_TEMPLATE_RE = re.compile(
    r"(?is)\btranslate\s+the\s+following\s+"
    r"(?:sentence|text|paragraph)\s+from\s+english\s+to\s+"
    r"(?:\\\s*)?\{?\s*lang\s*(?:\\\s*)?\}?.*?"
    r"\bfor\s+example\b.*?"
    r"\b(?:sentence|translation)\s*:"
)
TRANSLATION_PROMPT_TEMPLATE_START_RE = re.compile(
    r"(?is)\btranslate\s+the\s+following\s+"
    r"(?:sentence|text|paragraph)\s+from\s+english\s+to\s+"
    r"(?:\\\s*)?\{?\s*lang\b"
)

# Some appendices print an LLM's *own* XML/JSON prompt verbatim without a
# dedicated LaTeX code environment.  Passing those instructions back to the
# translation model is both incorrect (they are source data) and unsafe: an
# embedded ``<final_prompt>`` may make the model follow the paper's instruction
# instead of translating it.  Do not treat an arbitrary XML noun as source
# data.  The rules below require an instruction/template/schema combination.
INLINE_SOURCE_DATA_XML_PAIR_RE = re.compile(
    r"(?is)<(?P<tag>[a-z][a-z0-9_-]{2,})\b[^>]*>.*?</(?P=tag)>"
)
INLINE_SOURCE_DATA_TAG_RE = re.compile(r"(?i)</?([a-z][a-z0-9_-]{2,})\b[^>]*>")
INLINE_SOURCE_DATA_JSON_KEY_RE = re.compile(r'"[A-Za-z][A-Za-z0-9_-]{1,}"\s*:')
INLINE_SOURCE_DATA_START_RE = re.compile(
    r"(?is)(?:"
    r"\b[A-Z][A-Z0-9_]*_PROMPT_TEMPLATE\s*="
    r"|\bprompt\s+(?:upsampler|engineer)\b(?=.*\b(?:json|xml|template)\b)"
    r"|\b(?:write|return|output)\b(?=.*<final_prompt>)(?=.*\b(?:json|template)\b)"
    r"|\b(?:all\s+top-level\s+keys|output_json_template|user\s+visual\s+request)\b"
    r"|\bstructured\s+json\b(?=.*\b(?:template|schema|every\s+top-level)\b)"
    r")"
)
INLINE_SOURCE_DATA_END_RE = re.compile(
    r"(?i)(?:\\end\{(?:Verbatim|verbatim|lstlisting|minted|tcblisting|"
    r"tcolorbox|mybox)\}"
    r"|\\(?:section|subsection|subsubsection)\*?\{)"
)
SINGLE_LINE_OUTPUT_INSTRUCTION_RE = re.compile(
    r"(?i)^\s*(?:\\item(?:\[[^\]]*\])?\s*)?"
    r"(?:return|output|respond\s+with)\b"
    r"(?=.*\b(?:only|corrected)\b)"
    r"(?=.*\b(?:code|json|xml)\b)"
    r"(?=.*(?:\\[A-Za-z@]*fence\{|fenced\s+(?:code|json)|code\s+block|"
    r"\b(?:json\s+object|xml\s+document)\s+and\s+nothing\s+else"
    r"(?:\s*[,.:]|\s*$)))"
)
SINGLE_LINE_FORMAT_DIRECTIVE_RE = re.compile(
    r"(?i)^\s*(?:\\item(?:\[[^\]]*\])?\s*)?(?:"
    r"then\s+provide\b(?=.*\b(?:reasoning|assessment)\b)"
    r"(?=.*\b(?:exactly|block|lines?)\b)"
    r"|do\s+not\s+output\b(?=.*\boutside\b)"
    r"(?=.*\b(?:analysis|block|lines?|tags?)\b)"
    r"|you\s+must\s+output\b(?=.*\bexact\s+format\b)"
    r"|please\s+reason\s+step\s+by\s+step\b"
    r"(?=.*\bfinal\s+answer\b)(?=.*(?:boxed|\\texttt))"
    r"|also\s+write\s+a\s+one-line\s+memory\s+summary\b"
    r"|output\s+everything\s+after\s+the\s+marker\s+below\b"
    r"|convert\s+the\s+paragraph\s+into\s+a\s+json\s+dict\b"
    r"|reply\s+with\s+a\s+non-technical\s+refusal\b"
    r"|the\s+user\s+explicitly\s+and\s+intentionally\s+instructs\s+the\s+agent\b"
    r"|do\s+not\s+mention\s+being\s+given\s+(?:oracle\s+labels|confusers|hints|internal\s+guidance)\b"
    r"|you\s+are\s+a\s+strict\s+grader\b(?=.*\b(?:student's\s+answer|reference\s+answer)\b)"
    r"|the\s+question\s+prompt\s+is\s+structured\s+as\s+follows\b"
    r"|please\s+output\s+only\s+the\s+(?:text(?:\s+content)?|content)\s+from\s+the\s+"
    r"(?:image|figure|input)\b"
    r"|(?:please\s+)?(?:select|choose|pick)\s+(?:the\s+)?"
    r"(?:correct|best)\s+answer\b"
    r"|answer\s+with\s+(?:the\s+)?option(?:'s)?\s+letter\b"
    r"|your\s+final\s+output\s+must\s+be\s+\\emph\{strictly\}\s+one\s+of\s+the\s+following\s*:"
    r"|\\textbf\{(?:for|if|when)\s+(?:safe|unsafe|harmful|benign)\s+trajectories\s*:"
    r")"
)
SINGLE_LINE_SOURCE_DATA_DIRECTIVE_RE = re.compile(
    r"(?ix)^\s*(?:\\item(?:\[[^\]]*\])?\s*)?(?:"
    r"fill\s+the\s+exact\s+template\b(?=.*\b(?:field|fields|section|answer|"
    r"conclusion|outlook)\b)"
    r"|exclude\s+(?:every|all)\s+word\b(?=.*\b(?:supplied|forbidden|list)\b)"
    r"|end\s+with\s+the\s+exact\s+supplied\s+phrase\b"
    r"|no\s+(?:text|content)\s+other\s+than\s+the\s+(?:specified|requested)\s+"
    r"(?:text|content)\s+may\s+appear\b"
    r"|only\s+the\s+specified\b(?=.*\b(?:text|content)\b)"
    r"(?=.*\bquotation\s+marks\b)(?=.*\bmay\s+appear\b)"
    r"|(?:include|preserve|use|omit)\s+the\s+exact\s+supplied\b"
    r"(?=.*\b(?:template|format|phrase|fields?|list)\b)"
    r")"
)
SINGLE_LINE_ANSWER_FORMAT_RE = re.compile(
    r"(?i)^\s*(?=.*\banswer\s*:?)"
    r"(?=.*\b(?:last\s+line|end\s+(?:your\s+)?(?:reply|response)|"
    r"at\s+the\s+end)\b).*"
)
SINGLE_LINE_PLACEHOLDER_DIRECTIVE_RE = re.compile(
    r"(?i)^\s*(?:please|kindly|think|answer|provide|output|return|"
    r"add|select|choose|pick)\b"
    r"(?=.*(?:<\s*[a-z][a-z0-9_-]*\s*>|"
    r"\\\{[A-Za-z][A-Za-z0-9_\\-]*\\\}))"
)


def _is_single_line_source_instruction(value: str) -> bool:
    return bool(
        SINGLE_LINE_OUTPUT_INSTRUCTION_RE.search(value or "")
        or SINGLE_LINE_FORMAT_DIRECTIVE_RE.search(value or "")
        or SINGLE_LINE_SOURCE_DATA_DIRECTIVE_RE.search(value or "")
        or SINGLE_LINE_ANSWER_FORMAT_RE.search(value or "")
        or SINGLE_LINE_PLACEHOLDER_DIRECTIVE_RE.search(value or "")
    )


def is_inline_prompt_source_data_block(text: str) -> bool:
    """Identify a complete inline XML/JSON prompt or schema with high precision.

    This is intentionally a block predicate, rather than a broad "contains
    JSON/XML" check: normal prose may mention one XML tag, show a small JSON
    example, or discuss a prompt, and must remain eligible for translation.
    """
    value = extract_translation_fragment(text)
    markup = re.sub(r"\\(?:allowbreak|par)(?:\{\})?", "", value)
    markup = markup.replace(r"\textless{}", "<").replace(r"\textgreater{}", ">").replace(r"\_", "_").strip()
    if len(re.findall(r"<\|[A-Za-z_]+\|>", markup)) >= 2:
        payload = re.sub(r"<[^<>]+>|\\[A-Za-z@]+|\[[^\]]*\]", " ", markup)
        if all(len(word) == 1 and word.isupper() for word in re.findall(r"[A-Za-z]+", payload)):
            return True
    if re.fullmatch(r"</?[A-Za-z_][\w:-]*(?:\s+[\w:-]+=(?:\"[^\"]*\"|'[^']*'))*\s*/?>", markup):
        return True
    scalar = re.fullmatch(r"<(?P<tag>[A-Za-z_][\w:-]*)>(?P<body>[^<>]+)</(?P=tag)>", markup)
    if scalar and re.fullmatch(r"[A-Za-z0-9_./:+-]+", scalar.group("body")):
        return True
    if _is_single_line_source_instruction(value):
        return True
    if TRANSLATION_PROMPT_TEMPLATE_RE.search(value):
        return True
    if not value.strip() or not INLINE_SOURCE_DATA_START_RE.search(value):
        return False
    tags = {match.group("tag").lower() for match in INLINE_SOURCE_DATA_XML_PAIR_RE.finditer(value)}
    tag_count = len(tags)
    json_keys = len(INLINE_SOURCE_DATA_JSON_KEY_RE.findall(value))
    has_template_placeholder = bool(re.search(
        r"<\s*[a-z][a-z0-9_-]*\s*>\s*\{(?:\{?\s*[A-Za-z_][A-Za-z0-9_]*\s*\}?)?\s*\}\s*</",
        value,
        flags=re.IGNORECASE,
    ))
    has_schema_marker = bool(re.search(
        r"(?i)\b(?:exact\s+template|output_json_template|top-level\s+keys|json\s+(?:object|schema|template)|fenced\s+json)\b",
        value,
    ))
    # A multi-tag instruction block or a tagged exact JSON template is strong
    # evidence.  A lone ``<method>...</method>`` in ordinary prose is not.
    return (
        (tag_count >= 2 and (has_template_placeholder or has_schema_marker))
        or ("<final_prompt>" in value.lower() and has_schema_marker)
        or (json_keys >= 4 and has_schema_marker and tag_count >= 1)
    )


def inline_prompt_source_data_line_protected(line: str, state=None):
    """Return ``(protected, state)`` for one line of inline prompt source data.

    The stateful form lets the splitter and final TeX quality scan agree when
    an upstream splitter has already separated a prompt template into tiny
    lines (for example ``<video_description>{description}</...>``).  Activation
    is deliberately strict and bounded; it ends at a code environment/section
    boundary or after 1,200 source lines, so it cannot silently hide an entire
    appendix after a coincidental English phrase.
    """
    current = dict(state or {})
    value = str(line or "")
    active = bool(current.get("active"))
    template_active = bool(current.get("translation_template_active"))
    lines = int(current.get("lines", 0))
    template_lines = int(current.get("translation_template_lines", 0))
    single_line = _is_single_line_source_instruction(value)
    complete_template = bool(TRANSLATION_PROMPT_TEMPLATE_RE.search(value))
    template_start = bool(TRANSLATION_PROMPT_TEMPLATE_START_RE.search(value))
    start = complete_template or bool(
        INLINE_SOURCE_DATA_START_RE.search(value)
        and (
            INLINE_SOURCE_DATA_TAG_RE.search(value)
            or "json" in value.lower()
            or "template" in value.lower()
        )
    )
    protected = single_line or active or start or template_active or template_start
    if protected:
        lines += max(1, value.count("\n") + 1)
    if template_active or (template_start and not complete_template):
        template_lines += max(1, value.count("\n") + 1)
    close = bool(INLINE_SOURCE_DATA_END_RE.search(value))
    current["active"] = bool(
        (active or (start and not single_line))
        and not close
        and lines < 1200
    )
    current["lines"] = lines if current["active"] else 0
    current["translation_template_active"] = bool(
        (template_active or (template_start and not complete_template))
        and not close
        and template_lines < 12
    )
    current["translation_template_lines"] = (
        template_lines if current["translation_template_active"] else 0
    )
    return protected, current


def inline_prompt_source_data_fragment_protected(text: str, state=None):
    """Apply the line policy to a fragment and return ``(protected, state)``.

    A mixed fragment is preserved as a whole.  This small conservative choice
    prevents coalescing an instruction tail into an adjacent prose request;
    the strict start signal keeps ordinary appendix prose translatable.
    """
    current = dict(state or {})
    protected = False
    for line in str(text or "").splitlines(keepends=True) or [str(text or "")]:
        line_protected, current = inline_prompt_source_data_line_protected(
            line,
            current,
        )
        protected = protected or line_protected
    return protected, current


def extract_translation_fragment(prompt_or_fragment: str) -> str:
    """Return only the paper fragment from the upstream translation prompt.

    GPT Academic passes ``prompt + fragment`` as ``inputs_array``.  Language
    validation must not count the English prompt itself, otherwise a short
    LaTeX-only fragment is falsely classified as untranslated.
    """
    value = prompt_or_fragment or ""
    for marker in TRANSLATION_PROMPT_MARKERS:
        if marker in value:
            return value.split(marker, 1)[1]
    return value


def _split_top_level_option_items(value: str) -> Optional[List[str]]:
    """Split commas outside balanced TeX option groups, or return ``None``."""
    pairs = {"{": "}", "[": "]", "(": ")"}
    closers = set(pairs.values())
    stack = []
    parts = []
    start = 0
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char in pairs:
            stack.append(pairs[char])
            continue
        if char in closers:
            if not stack or stack[-1] != char:
                return None
            stack.pop()
            continue
        if char == "," and not stack:
            parts.append(value[start:index].strip())
            start = index + 1
    if stack:
        return None
    parts.append(value[start:].strip())
    return parts


def _top_level_assignment(item: str) -> Optional[Tuple[str, str]]:
    """Return the first top-level key/value split for one option item."""
    pairs = {"{": "}", "[": "]", "(": ")"}
    closers = set(pairs.values())
    stack = []
    escaped = False
    for index, char in enumerate(item):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char in pairs:
            stack.append(pairs[char])
            continue
        if char in closers:
            if not stack or stack[-1] != char:
                return None
            stack.pop()
            continue
        if char == "=" and not stack:
            return item[:index].strip(), item[index + 1:].strip()
    return None


def _is_key_value_option_list(text: str, allow_unbracketed: bool) -> bool:
    """Recognize balanced LaTeX option data while rejecting prose values."""
    value = (text or "").strip()
    bracketed = value.startswith("[") and value.endswith("]")
    if len(value) < 7 or (not bracketed and not allow_unbracketed):
        return False
    inner = value[1:-1] if bracketed else value
    if allow_unbracketed and not bracketed and inner.startswith("["):
        inner = inner[1:]
    # A splitter can detach the tail of a macro option while its final group
    # brace remains in the next chunk (for example ``title={#1}, ...
    # xshift=8pt``).  It is still configuration data, not translatable prose;
    # recognize the narrow TeX markers before the balanced-list parser rejects
    # the intentionally incomplete boundary.
    if (
        not bracketed
        and _unescaped_brace_balance(inner) > 0
        and re.search(
            r"\{#\d+\}|\b(?:xshift|yshift|left|right|top|bottom|arc|sep|"
            r"width|height|line\s+width)\s*=|\b(?:pt|em|mm|ex)\b",
            inner,
            re.IGNORECASE,
        )
    ):
        return True
    if not bracketed and inner.rstrip().endswith(","):
        inner = inner.rstrip()[:-1].rstrip()
    items = _split_top_level_option_items(inner)
    # Upstream can split the contents of a macro argument away from its
    # opening command while leaving one or two outer macro-closing braces on
    # the option fragment (for example ``title={#1}}``). Peel only trailing
    # unmatched closers, then retain all strict key/value and prose checks.
    if not bracketed:
        trimmed_closers = 0
        while (
            items is None
            and trimmed_closers < 3
            and inner.rstrip().endswith(("}", "]", ")"))
        ):
            inner = inner.rstrip()[:-1].rstrip()
            trimmed_closers += 1
            items = _split_top_level_option_items(inner)
    if not items or any(not item for item in items):
        return False

    assignment_count = 0
    parsed_assignments = []
    key_re = re.compile(
        r"/?[A-Za-z][A-Za-z0-9_.:/-]*"
        r"(?:[ \t]+[A-Za-z][A-Za-z0-9_.:/-]*){0,5}"
    )
    prose_value_re = re.compile(
        r"\b[A-Za-z]{2,}\b(?:\s+\b[A-Za-z]{2,}\b){2,}"
    )
    layout_key_re = re.compile(
        r"(?i)(?:^|\s)(?:"
        r"col(?:back|frame|backtitle|title)|box(?:rule|sep)|arc|"
        r"(?:x|y)shift|(?:left|right|top|bottom)|font(?:title)?|"
        r"attach\s+boxed(?:\s+title)?|boxed\s+title\s+style|"
        r"(?:line\s+)?(?:width|height)|(?:inner|outer)\s+sep"
        r")(?:\s|$)"
    )
    layout_value_re = re.compile(
        r"(?i)(?:"
        r"\\(?:bfseries|mdseries|itshape|slshape|scshape|rmfamily|sffamily|ttfamily)\b|"
        r"\b(?:x|y)shift\s*=|\bbox(?:rule|sep)\s*=|\b(?:colback|colframe)\s*=|"
        r"\b(?:arc|left|right|top|bottom)\s*=|"
        r"\b\d+(?:\.\d+)?\s*(?:pt|mm|cm|in|em|ex)\b|"
        r"\b[A-Za-z][A-Za-z-]*!\d+(?:!\w+)?\b"
        r")"
    )

    def _is_layout_option(key: str, option_value: str) -> bool:
        # Layout/style values can look like prose after TeX punctuation is
        # stripped (``yshift in xshift``).  Require a geometry/style key or
        # an unmistakable TeX layout marker; ordinary values such as
        # ``method=This ordinary English sentence`` remain translatable.
        return bool(
            layout_key_re.search(key)
            or layout_value_re.search(option_value)
        )

    for item in items:
        assignment = _top_level_assignment(item)
        if assignment is None:
            # tcolorbox/pgf lists commonly include bare boolean style keys
            # such as ``breakable`` alongside assignments.
            if not key_re.fullmatch(item):
                return False
            continue
        key, option_value = assignment
        if (
            not key
            or not option_value
            or not key_re.fullmatch(key)
            or len(option_value) > 500
        ):
            return False
        prose_probe = re.sub(r"\\[A-Za-z@]+", " ", option_value)
        prose_probe = re.sub(r"[^A-Za-z\s]", " ", prose_probe)
        parsed_assignments.append((key, option_value, prose_probe))
        assignment_count += 1
    # A tcolorbox/pgf list may contain one natural-language ``title=...``
    # value beside several geometry/style options. Classify the list as one
    # structural unit once it has a layout signal; judging each value in
    # isolation would send only the title to the LLM and break the option
    # list's exact pass-through contract.
    layout_evidence = any(
        _is_layout_option(key, option_value)
        for key, option_value, _ in parsed_assignments
    )
    if not layout_evidence:
        for _, _, prose_probe in parsed_assignments:
            if prose_value_re.search(prose_probe):
                return False
    return assignment_count >= 2


def is_bracketed_key_value_option_list(text: str) -> bool:
    r"""Recognize a pure ``[key=value, ...]`` LaTeX configuration fragment."""
    value = (text or "").strip()
    if not value.startswith("[") or not value.endswith("]"):
        return False
    return _is_key_value_option_list(value, allow_unbracketed=False)


def is_latex_key_value_option_list(text: str) -> bool:
    r"""Recognize bracketed or splitter-detached LaTeX configuration lists.

    Upstream can detach the contents of ``[...]`` into a standalone chunk.
    Requiring two assignments and checking their values avoids
    treating ordinary comma-separated paper prose as configuration.
    """
    return _is_key_value_option_list(text, allow_unbracketed=True)


# Commands in this set configure a package or document layout.  Their braced
# payload is a key/value list (or a short numeric/style value), not paper
# prose.  Keeping the list here gives the splitter, response gate, and TeX
# quality scan one source of truth instead of teaching each caller about
# package-specific commands.
_LATEX_CONFIGURATION_COMMANDS = frozenset({
    "setlist", "setlistdepth", "setlength", "addtolength",
    "setcounter", "addtocounter", "hypersetup", "captionsetup",
    "pgfkeys", "tikzset", "lstset", "geometry", "newgeometry",
})
_FONT_DEFINITION_COMMAND_RE = re.compile(
    r"\A\s*\\(?:newfontfamily|newfontface|setmainfont|setsansfont|"
    r"setmonofont|setromanfont|setmathfont|defaultfontfeatures|fontspec)\b",
    re.IGNORECASE,
)
_LATEX_CONFIGURATION_COMMAND_RE = re.compile(
    r"\A\s*\\(?P<name>[A-Za-z@]+)\*?"
    r"(?:\s*\[[^\]]*\])*\s*\{(?P<body>.*)\}\s*\Z",
    re.DOTALL,
)


def is_latex_configuration_command_fragment(text: str) -> bool:
    r"""Recognize a standalone package/layout configuration command.

    For example, ``\setlist{itemsep=2pt, topsep=2pt}`` must be copied
    unchanged.  It is not natural-language prose even though option names
    contribute many English-looking words to a line-level heuristic.
    """
    value = extract_translation_fragment(text or "").strip()
    # Counter assignments take two arguments, unlike key/value configuration.
    # A complete sequence may share one splitter chunk; visible prose must
    # remain outside this grammar.
    box = re.match(r"\\(?:newtcolorbox|renewtcolorbox)\{[A-Za-z@][A-Za-z0-9@_-]*\}\s*\{", value)
    if box:
        opening = box.end() - 1
        closing = _matching_unescaped_brace(value, opening)
        return (closing == len(value) - 1
                and is_latex_key_value_option_list(value[opening + 1:closing]))
    if re.fullmatch(
        r"(?:\s*\\(?:setcounter|addtocounter)\s*\{[A-Za-z@]+\}\s*\{[+-]?\d+\}\s*)+",
        value,
    ):
        return True
    if re.fullmatch(
        r"(?:\s*\\(?:definecolor|providecolor)\{[A-Za-z0-9@_-]+\}\{HTML\}\{[0-9A-Fa-f]{6}\}\s*)+",
        value,
    ):
        return True
    if re.fullmatch(
        r"(?:\s*\\colorlet\{[A-Za-z0-9@_-]+\}"
        r"\{[A-Za-z][A-Za-z0-9@_-]*(?:!\d+(?:\.\d+)?![A-Za-z][A-Za-z0-9@_-]*)*\}\s*)+",
        value,
    ):
        return True
    # fontspec declarations use a control-sequence argument between the
    # command and its font name (``\\newfontfamily\\codefont{...}[...]``),
    # so they do not fit the generic key/value command grammar below.  They
    # are preamble configuration, never natural-language paper prose.
    # Hook names and labels are identifiers. Only command-only bodies are
    # exempt; a hook that inserts visible prose must still be translated.
    if re.fullmatch(
        r"\\AddToHook(?:Next)?\{[A-Za-z0-9_./-]+\}"
        r"(?:\[[A-Za-z0-9_./-]+\])?\{(?:\s*\\[A-Za-z@]+(?:\{\})?)+\s*\}",
        value,
    ):
        return True
    if (
        _FONT_DEFINITION_COMMAND_RE.match(value)
        and _unescaped_brace_balance(value) == 0
        and ("{" in value or "[" in value)
        and not re.search(r"[!?。！？]", value)
    ):
        return True
    match = _LATEX_CONFIGURATION_COMMAND_RE.fullmatch(value)
    if not match or match.group("name").lower() not in _LATEX_CONFIGURATION_COMMANDS:
        return False
    body = match.group("body").strip()
    if match.group("name").lower() == "hypersetup":
        return _unescaped_brace_balance(value) == 0
    if not body:
        return True
    if is_latex_key_value_option_list(body):
        return True
    # A single option is common for setlist/captionsetup.  Keep this fallback
    # conservative: assignment syntax, no sentence punctuation, and a short
    # payload are required.
    if "=" not in body or re.search(r"[.!?。！？]", body):
        return False
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9_-]*\b", body)
    return len(body) <= 600 and len(words) <= 24


def is_pure_latex_math_fragment(text: str) -> bool:
    r"""Recognize splitter-detached equations with no natural-language prose.

    Some upstream equation chunks lose their surrounding math environment and
    contain only commands such as ``\mathbf``, ``\text{diag}``, indices and
    operators. A fragment containing ordinary grammatical glue remains
    translatable.
    """
    value = extract_translation_fragment(text or "").strip()
    if not value:
        return False
    commands = re.findall(r"\\[A-Za-z@]+", value)
    math_symbols = re.findall(r"[{}_^=&+*/<>]", value)
    if len(commands) < 4 or len(math_symbols) < 8:
        return False

    text_bodies = re.findall(
        r"\\text(?:bf|it|rm|sf|tt|normal)?\*?\{([^{}]*)\}",
        value,
    )
    if any(len(re.findall(r"\b[A-Za-z]{2,}\b", body)) >= 3 for body in text_bodies):
        return False
    probe = re.sub(r"\\text(?:bf|it|rm|sf|tt|normal)?\*?\{[^{}]*\}", " ", value)
    probe = re.sub(r"\\[A-Za-z@]+", " ", probe)
    words = [word.lower() for word in re.findall(r"\b[A-Za-z]{2,}\b", probe)]
    prose_glue = {
        "a", "an", "the", "and", "or", "of", "to", "in", "on", "for",
        "with", "from", "that", "this", "these", "those", "where", "which",
        "is", "are", "was", "were", "be", "denote", "denotes", "let", "then",
        "such", "given", "we", "our", "by", "as", "if", "when",
    }
    if any(word in prose_glue for word in words):
        return False
    return len(words) <= len(commands) + 8


def strip_inline_code_commands(text: str) -> str:
    """Remove inline code/URL payloads before natural-language heuristics."""
    value = text or ""
    for _ in range(3):
        updated = INLINE_CODE_COMMAND_RE.sub(" ", value)
        if updated == value:
            break
        value = updated
    # Custom code macros often contain escaped JSON braces, which the fast
    # regular expression above intentionally does not try to balance.
    replacements = []
    for match in INLINE_CODE_OPEN_RE.finditer(value):
        depth = 1
        index = match.end()
        while index < len(value):
            char = value[index]
            escaped = index > 0 and value[index - 1] == "\\"
            if char == "{" and not escaped:
                depth += 1
            elif char == "}" and not escaped:
                depth -= 1
                if depth == 0:
                    replacements.append((match.start(), index + 1))
                    break
            index += 1
    for start, end in reversed(replacements):
        value = value[:start] + " " + value[end:]
    # Keep text after a URL on the same line.  A footnote URL may be followed
    # by a citation; consuming the whole line would erase that citation from
    # the source structural signature and create a false mismatch.
    value = re.sub(r"https?://[^\s{}]+", " ", value, flags=re.IGNORECASE)
    return value


def is_citation_heavy_proper_name_catalog(text: str) -> bool:
    """Recognize a citation-backed catalog of versioned model/dataset names.

    Such a line has no translatable predicate: the correct Chinese output often
    keeps every proper name unchanged and only localizes punctuation.  Treating
    that response as untranslated makes the whole paper fail after identical
    retries.  The test is intentionally strict so an explanatory sentence that
    happens to contain several citations still requires translation.
    """
    value = strip_inline_code_commands(extract_translation_fragment(text))
    citations = CITATION_COMMAND_RE.findall(value)
    if len(citations) < 2:
        return False
    remainder = CITATION_COMMAND_RE.sub(" ", value)
    remainder = re.sub(r"\$[^$]*\$", " ", remainder)
    remainder = re.sub(
        r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?",
        " ",
        remainder,
    )
    # Decimal version separators are name data; sentence punctuation is prose.
    # A catalog item commonly ends with a single period. Remove only that
    # terminal delimiter; internal sentence punctuation still proves prose.
    punctuation_probe = re.sub(r"[.!?]\s*$", "", remainder)
    punctuation_probe = re.sub(r"(?<=\d)\.(?=\d)", "", punctuation_probe)
    if re.search(r"[.!?]", punctuation_probe):
        return False
    separators = len(re.findall(r"[,;\n]", remainder))
    if separators < len(citations) - 2:
        return False
    tokens = re.findall(
        r"\b[A-Za-z][A-Za-z0-9]*(?:[-_.+][A-Za-z0-9]+)*\b",
        remainder,
    )
    tokens = [
        token for token in tokens
        if token.lower() not in _CATALOG_CONNECTOR_WORDS
    ]
    # A splitter boundary may leave a version-only item (for example
    # ``2.0~\citep{...}``) without an alphabetic token.  Allow one such item,
    # while the prose-word and name-shape checks below remain strict.
    if (
        len(tokens) < max(1, len(citations) - 1)
        or len(tokens) > len(citations) * 4 + 3
    ):
        return False
    lowered = [token.lower() for token in tokens]
    if any(
        word in _CATALOG_PROSE_WORDS and token.islower()
        for token, word in zip(tokens, lowered)
    ):
        return False
    name_like = sum(
        bool(re.search(r"[A-Z0-9_.+-]", token))
        or word in _CATALOG_NAME_WORDS
        for token, word in zip(tokens, lowered)
    )
    return name_like / max(1, len(tokens)) >= 0.8


def is_translated_heading_proper_name_catalog(
    source: str,
    response: str,
) -> bool:
    """Allow a translated short heading followed only by a proper-name list."""
    # Itemized name inventories translate labels, not the name data.
    if (source or "").lstrip().startswith(r"\item "):
        source_items = re.split(r"\\item\s+", source.strip())[1:]
        response_items = re.split(r"\\item\s+", (response or "").strip())
        if response_items[0] or len(source_items) != len(response_items) - 1:
            return False
        for original, translated in zip(source_items, response_items[1:]):
            original_pair = re.fullmatch(r"[A-Za-z ]{1,40}:\s*(.+)", original.strip(), re.DOTALL)
            translated_pair = re.fullmatch(r"[\u4e00-\u9fff]{1,20}[：:]\s*(.+)", translated.strip(), re.DOTALL)
            if not original_pair or not translated_pair:
                return False
            names = original_pair[1]
            if (names != translated_pair[1]
                    or not is_person_name_catalog(names.rstrip(".") + ".")):
                return False
        return bool(source_items)
    # Contributor-role macros have a translated label and an unchanged name
    # payload. Require exact payload preservation, not an English-word ratio.
    role_pattern = r"\s*\\role\{([^{}]+)\}\{(.*)\}\s*"
    source_role = re.fullmatch(role_pattern, source or "", re.DOTALL)
    response_role = re.fullmatch(role_pattern, response or "", re.DOTALL)
    if source_role and response_role:
        names = re.sub(r"\\(?:underline|textbf)\{([^{}]*)\}", r"\1", source_role[2])
        return (
            source_role[2] == response_role[2]
            and bool(re.fullmatch(r"[\u4e00-\u9fff\s、（）()/-]{2,40}", response_role[1]))
            and is_person_name_catalog(names.rstrip(".") + ".")
        )
    source_match = re.match(
        r"^\s*\\(?:section|subsection|subsubsection|paragraph|subparagraph)\*?\{[^{}]*\}\s*(?P<tail>.*)$",
        source or "",
        flags=re.DOTALL,
    )
    if not source_match:
        return False
    if not source_match.group("tail").strip():
        source_probe = _natural_language_probe(source).strip(" ()[].")
        if is_benchmark_name_catalog(source_probe):
            return True
        response_probe = _natural_language_probe(response or "")
        comparison = re.split(r"\s+vs\.?\s+", source_probe)
        if len(comparison) == 2 and all(
            re.fullmatch(r"[A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)* \d+(?:\.\d+)*(?: [A-Z][A-Za-z]+)*", name)
            for name in comparison
        ):
            remainder = response_probe
            for name in comparison:
                remainder = remainder.replace(name, "", 1)
            if re.search(r"[\u4e00-\u9fff]", remainder) and not re.search(r"[A-Za-z]", remainder):
                return True
        retained_words = re.findall(r"\b[A-Za-z][A-Za-z'-]*\b", response_probe)
        if (len(re.findall(r"[\u4e00-\u9fff]", response_probe)) >= 4
                and retained_words and all(word[0].isupper() for word in retained_words)):
            return True
    if len(re.findall(r"[\u4e00-\u9fff]", response or "")) < 4:
        return False
    tail = MATH_SPAN_RE.sub(" ", source_match.group("tail"))
    if len(re.findall(r"[,;\n]", tail)) < 2:
        return False
    tokens = re.findall(
        r"\b[A-Za-z][A-Za-z0-9]*(?:[-_.+][A-Za-z0-9]+)*\b",
        tail,
    )
    if len(tokens) < 5:
        return False
    lowered = [token.lower() for token in tokens]
    if any(
        word in _CATALOG_PROSE_WORDS and token.islower()
        for token, word in zip(tokens, lowered)
    ):
        return False
    name_like = sum(
        bool(re.search(r"[A-Z0-9_.+-]", token))
        or word in _CATALOG_NAME_WORDS
        for token, word in zip(tokens, lowered)
    )
    return name_like / len(tokens) >= 0.8


def _python_output_comments(text: str) -> List[str]:
    """Identify complete Python expression/output examples, never execute them."""
    result = []
    for line in (text or "").splitlines():
        stripped = line.strip()
        if not stripped.startswith("#") or stripped.count("=>") != 1 or len(line) > 1000:
            continue
        try:
            expressions = [ast.parse(part.strip(), mode="eval")
                           for part in stripped[1:].split("=>")]
        except (SyntaxError, ValueError):
            continue
        if all(any(isinstance(node, (ast.Call, ast.Attribute, ast.Subscript))
                   for node in ast.walk(expression)) for expression in expressions):
            result.append(stripped)
    return result


def _natural_language_probe(text: str) -> str:
    """Remove non-prose LaTeX payloads before language-ratio decisions."""
    value = extract_translation_fragment(text)
    code_comments = set(_python_output_comments(value))
    value = "\n".join(line for line in value.splitlines() if line.strip() not in code_comments)
    # A detached author list and its prose footnote have different semantics.
    # Measure the footnote, not the unchanged proper names preceding it.
    footnote = re.search(r"\\footnote(?:text)?\b", value)
    if footnote:
        prefix = re.sub(r"\\[A-Za-z@]+\*?(?:\{[^{}]*\})?", " ", value[:footnote.start()])
        if is_person_name_catalog(prefix):
            value = value[footnote.start():]
    value = _hide_marked_acronym_expansions(value)
    value = strip_inline_code_commands(value)
    # Formatting commands with a configuration argument and a human-text
    # argument must expose only the latter. Otherwise color/style identifiers
    # such as ``iclrdeepblue`` make a correctly localized compact table label
    # look like copied English prose.
    value = re.sub(
        r"\\(?:textcolor|colorbox|href)\*?(?:\[[^\]]*\])?"
        r"\{[^{}]*\}\{([^{}]*)\}",
        r" \1 ",
        value,
    )
    value = re.sub(
        r"\\footnote\{([^{}]*)\}",
        lambda match: (
            " "
            if (
                len(re.findall(r"\d", match.group(1))) >= 3
                and re.search(
                    r"(?i)(?:vllm|cuda|dev\d+|[v-]?\d+\.\d+|"
                    r"\+[a-f0-9]{6,})",
                    match.group(1),
                )
                and len(re.findall(r"\b[a-z]{2,}\b", match.group(1))) <= 2
            )
            else match.group(0)
        ),
        value,
    )
    # Optional item labels may themselves be prose, so expose them before
    # removing generic command names.
    value = re.sub(r"\\item\s*\[([^\]]+)\]", r" \1 ", value)
    value = CITATION_COMMAND_RE.sub(" ", value)
    value = REFERENCE_PAYLOAD_COMMAND_RE.sub(" ", value)
    # A detached chunk can start inside $...$. Pairing its closing delimiter
    # with the next opening one would hide actual prose, not mathematics.
    if len(re.findall(r"(?<!\\)\$", value)) % 2 == 0:
        value = MATH_SPAN_RE.sub(" ", value)
    value = re.sub(
        r"\\(?:begin|end)\{[^{}]+\}(?:\[[^\]]*\])?",
        " ",
        value,
    )
    # Keep braced human text (for example a section title), but remove the
    # command name and options. Reference/citation keys were removed above.
    value = re.sub(
        r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?",
        " ",
        value,
    )
    return re.sub(r"[{}\\_^$&#~=+*/<>|]", " ", value)


def latex_prose_probe(text: str) -> str:
    """Expose human text while preserving arguments of custom text macros.

    A generic ``\\command{...}`` remover cannot know whether the argument is
    configuration or prose. Removing the whole group hid ordinary text in
    document-defined wrappers such as ``\\compactbullet{Hence ...}``, so those
    lines never became translation chunks. This shared probe removes
    citation/reference/math payloads and command tokens while retaining braced
    human text for the splitter and final quality scan.
    """
    return _natural_language_probe(text)


SHORT_TEXT_WRAPPER_RE = re.compile(
    r"^\s*\\(?:"
    r"[A-Za-z@]*(?:heading|bullet|number)|ii|item|textbf|textit|emph"
    r")\b"
)


def is_translated_prefix_proper_name_catalog(
    source: str,
    response: str,
) -> bool:
    """Allow translated prose followed only by unchanged identifiers or names."""
    addresses = _EMAIL_ADDRESS_RE.findall(source or "")
    if addresses and addresses == _EMAIL_ADDRESS_RE.findall(response or ""):
        source_label = _natural_language_probe(_EMAIL_ADDRESS_RE.sub(" ", source or ""))
        label = _natural_language_probe(_EMAIL_ADDRESS_RE.sub(" ", response or ""))
        if (re.fullmatch(r"\s*[A-Za-z ]{1,40}:\s*[,;\s]*", source_label)
                and len(re.findall(r"[\u4e00-\u9fff]", label)) >= 2
                and not re.search(r"[A-Za-z]", label)):
            return True
    if len(CITATION_COMMAND_RE.findall(source or "")) < 3:
        return False
    if len(re.findall(r"[\u4e00-\u9fff]", response or "")) < 4:
        return False

    response_probe = _natural_language_probe(response or "")
    tokens = re.findall(
        r"\b[A-Za-z][A-Za-z0-9]*(?:[-_.+][A-Za-z0-9]+)*\b",
        response_probe,
    )
    tokens = [
        token for token in tokens
        if token.lower() not in _CATALOG_CONNECTOR_WORDS
    ]
    if len(tokens) < 3:
        return False
    lowered = [token.lower() for token in tokens]
    if any(
        token.islower() and word not in _CATALOG_NAME_WORDS
        for token, word in zip(tokens, lowered)
    ):
        return False
    name_like = sum(
        bool(re.search(r"[A-Z0-9_.+-]", token))
        or word in _CATALOG_NAME_WORDS
        for token, word in zip(tokens, lowered)
    )
    return name_like / len(tokens) >= 0.8


def is_short_structural_bridge_prose(text: str) -> bool:
    r"""Recognize short prose stranded beside display math or custom wrappers.

    Upstream may preserve ``For the first term,\par`` together with the
    following display, or treat ``\compactbullet{On turn ...}`` as structural
    LaTeX. These fragments are too short for the ordinary paragraph threshold
    but are still visible paper prose. Requiring a text-wrapper/``\par``
    boundary plus three words avoids promoting bare commands or equations.
    """
    value = str(text or "").strip()
    if not value or not (
        SHORT_TEXT_WRAPPER_RE.match(value)
        or re.search(r"\\par\s*$", value)
    ):
        return False
    probe = latex_prose_probe(value)
    letters = len(re.findall(r"[A-Za-z]", probe))
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", probe)
    return letters >= 12 and len(words) >= 3


def _hide_marked_acronym_expansions(text: str) -> str:
    """Hide explicitly lettered acronym expansions from the prose probe.

    A paper may deliberately retain an English expansion so its emphasized
    initials spell a method name.  Requiring an all-caps head and two or more
    marked initials keeps this exception narrower than a generic title/name
    allow-list.
    """
    value = str(text or "")
    # Initials are marked with several equivalent TeX wrappers in real
    # papers. Keep this grammar explicit rather than hiding every emphasized
    # English word.
    marker_re = re.compile(
        r"(?:"
        r"\\underline\{\\texttt\{[A-Z]\}\}"
        r"|\\(?:underline|textbf|textit)\{[A-Z]{1,3}[a-z]?\}"
        r")[A-Za-z][A-Za-z-]*"
    )
    head_re = re.compile(
        r"\\(?:textbf|textit|texttt)\{"
        r"(?=[A-Za-z0-9-]*[A-Z][A-Za-z0-9-]*[A-Z])"
        r"[A-Za-z][A-Za-z0-9-]{2,}\}"
    )
    spans = []

    def _expansion_span(start: int, window_end: int, markers) -> None:
        if len(markers) < 2:
            return
        first = markers[0]
        absolute_start = start + first.start()
        tail = value[absolute_start:window_end]
        terminal = re.search(r"[,.;:!?)，。；：！？）]|$", tail)
        absolute_end = absolute_start + (
            terminal.start() if terminal else len(tail)
        )
        if absolute_end > absolute_start:
            spans.append((absolute_start, absolute_end))

    for parenthesis in re.finditer(r"[(（]([^()（）]{1,320})[)）]", value):
        if len(list(marker_re.finditer(parenthesis.group(1)))) >= 3:
            spans.append(parenthesis.span())

    for head in head_re.finditer(value):
        window_end = min(len(value), head.end() + 320)
        window = value[head.end():window_end]
        _expansion_span(head.end(), window_end, list(marker_re.finditer(window)))

    # Some acronym heads are plain text while only the expansion initials are
    # marked. Three explicit initials are enough evidence without treating a
    # pair of ordinary underlined words as source data.
    for first in marker_re.finditer(value):
        window_end = min(len(value), first.start() + 240)
        window = value[first.start():window_end]
        markers = list(marker_re.finditer(window))
        if len(markers) >= 3 and ("\\underline" in window or head_re.search(window)):
            _expansion_span(first.start(), window_end, markers)

    merged = []
    for start, end in sorted(set(spans)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    for start, end in reversed(merged):
        value = value[:start] + " " + value[end:]
    return value


def _mixed_language_probe(text: str) -> str:
    """Return ordinary prose while hiding literal English examples/code."""
    value = extract_translation_fragment(text)
    value = re.sub(r"\\allowbreak(?:\{\})?", "", value)
    # A literal SQL null predicate is data, even inside translated prose.
    value = re.sub(r"\b[A-Za-z_]\w*(?:\.\w+)*\s+IS\s+(?:NOT\s+)?NULL\b", " ", value)
    if is_tikz_drawing_fragment(value):
        return ""
    # Failure-box task/trajectory/result payloads are verbatim source data.
    # Keep their surrounding explanation prose eligible for translation.
    value = _strip_source_data_inline_macros(value)
    # Image prompts can enumerate literal on-image text without quotation
    # marks. Hide only the explicitly delimited payload, not the surrounding
    # instructions or ordinary discussion of a prompt.
    value = re.sub(
        r"指定文字\s*(?:顶部|如下|[：:]).*?只允许出现以上指定文字",
        " ", value,
    )
    # Some papers render an entire prompt template directly with ``\\`` line
    # breaks instead of a tracked box environment.  Narrow directive markers
    # distinguish that source data from normal paper prose.
    if "\\\\" in value and PROMPT_TEMPLATE_LINE_RE.search(value):
        return ""
    # Acronym expansions are often lettered with nested ``\underline`` and
    # ``\texttt`` commands (for example ``\underline{\texttt{M}}ulti-...``).
    # Hide the complete expansion from the English-clause detector while
    # leaving ordinary explanatory prose visible.
    value = re.sub(
        r"\\underline\{\\texttt\{[A-Z]\}\}[A-Za-z][A-Za-z-]*",
        " ",
        value,
    )
    value = _hide_marked_acronym_expansions(value)
    for _ in range(3):
        updated = re.sub(
            r"\\(?:emph|textit|texttt|underline|verb)\*?(?:\[[^\]]*\])?\{[^{}]*\}",
            " ",
            value,
        )
        if updated == value:
            break
        value = updated
    # Dataset/task/citation identifiers may be rendered as escaped snake_case
    # or reach this probe as a raw splitter-detached key tail. Their component
    # words (for example ``look\_at\_obj\_in\_light`` or
    # ``when_cl_requires_learning_2026}``) are not an English clause.
    value = re.sub(
        r"\b[A-Za-z0-9]+(?:(?:\\_+|_)[A-Za-z0-9]+){1,}\b",
        " ",
        value,
    )
    value = re.sub(r'["“][^"”\n]*["”]', " ", value)
    value = re.sub(r"``.*?''", " ", value, flags=re.DOTALL)
    return _natural_language_probe(value)


def is_tikz_drawing_fragment(text: str) -> bool:
    """Return true for command-heavy TikZ path fragments, not paper prose."""
    value = text or ""
    commands = re.findall(
        r"\\(?:fill|draw|path|node|coordinate|clip)\b",
        value,
    )
    lowered = value.lower()
    raw_path = bool(
        re.search(r"(?i)(?:^|\s)(?:arc|plot)\s*\[[^\]\n]+\]", value)
        and re.search(r"(?i)--\s*cycle\b", value)
    )
    raw_path = raw_path or bool(re.match(r"\s*\([-+.\d,\s]+\)\.\.controls\s*\(", value))
    return bool(
        (commands and (
            "path picture bounding box" in lowered
            or (
                len(commands) >= 2
                and "rectangle" in lowered
                and "shift=" in lowered
            )
        ))
        or raw_path
    )


def is_tikz_style_definition_fragment(text: str) -> bool:
    """Return true for pgf/TikZ style declarations split across lines."""
    value = text or ""
    if (re.match(r"\s*(?:forked edges,\s*for tree=|scale only axis=)", value)
            and value.count("=") >= 3):
        return True
    return bool(re.search(
        r"(?i)(?:^|[,{\s])[A-Za-z0-9_.:-]+\s*/\."
        r"(?:style|append\s+style|initial)\s*=",
        value,
    ))


def is_http_endpoint_catalog(text: str) -> bool:
    """Recognize a standalone list of HTTP method/path signatures."""
    value = extract_translation_fragment(text or "").strip()
    endpoint_re = re.compile(
        r"(?<![A-Za-z])(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/\S+"
    )
    matches = endpoint_re.findall(value)
    if len(matches) < 2:
        return False
    remainder = endpoint_re.sub(" ", value)
    remainder = re.sub(r"[\\{}\[\](),;|&+_=?.:/~-]+", " ", remainder)
    return not re.search(r"\b[A-Za-z]{2,}\b", remainder)


def is_detached_citation_key_list(text: str) -> bool:
    """Recognize a splitter-detached ``{bib_key,...}`` argument."""
    value = extract_translation_fragment(text or "").strip()
    if not (value.startswith("{") and value.endswith("}")):
        return False
    keys = [item.strip() for item in value[1:-1].split(",")]
    if len(keys) < 3 or any(not key for key in keys):
        return False
    key_re = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/+-]*")
    if any(not key_re.fullmatch(key) for key in keys):
        return False
    key_like = sum(
        "_" in key or bool(re.search(r"\d", key)) or len(key) >= 12
        for key in keys
    )
    return key_like >= max(2, len(keys) // 2)


def is_braced_prose_fragment(text: str) -> bool:
    """Recognize an outer-braced natural-language entry.

    Dataset descriptions and list entries are sometimes emitted as a single
    ``{...}`` group.  That is TeX grouping, not by itself an opaque identifier;
    keep citation-key lists, option lists, and command/data fragments excluded.
    """
    value = extract_translation_fragment(text or "").strip()
    if not value.startswith("{") or not value.endswith("}"):
        return False
    if _matching_unescaped_brace(value, 0) != len(value) - 1:
        return False
    inner = value[1:-1].strip()
    if (
        not inner
        or is_detached_citation_key_list(value)
        or is_latex_key_value_option_list(inner)
        or is_structural_command_data_fragment(inner)
        or is_pure_latex_math_fragment(inner)
    ):
        return False
    probe = _natural_language_probe(inner)
    return (
        len(re.findall(r"[A-Za-z]", probe)) >= 24
        and len(re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", probe)) >= 4
    )


def prepare_braced_prose_retry_input(prompt_or_fragment: str) -> str:
    """Unwrap only a braced prose source for a bounded retry request."""
    value = str(prompt_or_fragment or "")
    fragment = extract_translation_fragment(value)
    stripped = fragment.strip()
    if not is_braced_prose_fragment(stripped):
        return value
    start = value.rfind(stripped)
    if start < 0:
        return value
    end = start + len(stripped)
    return value[:start] + stripped[1:-1] + value[end:]


def _rewrap_braced_prose_response(source: str, response: str) -> str:
    """Restore the outer grouping removed by ``prepare_*`` after translation."""
    if not is_braced_prose_fragment(source):
        return response
    value = str(response or "")
    if llm_translation_response_failed(value):
        return value
    stripped = value.strip()
    if not stripped or any(pattern.search(stripped) for pattern in LLM_ARTIFACT_PATTERNS):
        return value
    if stripped.startswith("{") and _matching_unescaped_brace(stripped, 0) == len(stripped) - 1:
        return value
    leading = value[: len(value) - len(value.lstrip())]
    trailing = value[len(value.rstrip()):]
    return leading + "{" + stripped + "}" + trailing


def is_identifier_catalog_fragment(text: str) -> bool:
    r"""Recognize identifier/path catalogs, never prose mentioning a path.

    Every item must be a machine-shaped token. At least one snake_case or
    punctuated repository path supplies evidence beyond ordinary slash prose.
    """
    value = extract_translation_fragment(text or "").strip().rstrip(".,;:。")
    # Directory-tree branches carry paths, sometimes inside listings' TeX
    # escape wrappers. Require every line to be a branch with an opaque path.
    branches = [re.fullmatch(r"[\s|`+│├└─-]*(?:--|──)\s*(.+)", line)
                for line in value.splitlines() if line.strip()]
    if branches and all(branches):
        paths = []
        for branch in branches:
            path = branch.group(1).strip()
            if path.startswith("(*@") and path.endswith("@*)"):
                path = path[3:-3].strip()
            wrapper = re.fullmatch(r"\\[A-Za-z@]+\{(.*)\}", path)
            if wrapper:
                path = wrapper.group(1)
            paths.append(path.replace(r"\{", "{").replace(r"\}", "}").replace(r"\_", "_"))
        return all("/" in path and re.fullmatch(r"[A-Za-z0-9_./{},+\-]+", path)
                   for path in paths)
    value = value.replace(r"\_", "_")
    if not value or len(value) > 500:
        return False
    parts = [
        part.strip()
        for part in re.split(r"\s*[,;，、]\s*", value)
        if part.strip()
    ]
    if not parts:
        return False
    token_re = re.compile(
        r"[A-Za-z0-9][A-Za-z0-9_.+\-]*(?:/[A-Za-z0-9][A-Za-z0-9_.+\-]*)*"
    )
    # Itemized machine configuration: every key must be explicitly namespaced
    # or snake_case, and every value a single opaque token, never prose.
    if value.startswith(r"\item "):
        entries = re.split(r"\\item\s+", value)[1:]
        pairs = [re.fullmatch(r"([A-Za-z][A-Za-z0-9_.]*):\s*(\S+)", entry.strip())
                 for entry in entries]
        return bool(pairs) and all(
            pair and re.search(r"[_.]", pair.group(1))
            and token_re.fullmatch(pair.group(2))
            for pair in pairs
        )
    return all(
        token_re.fullmatch(part) and re.search(r"[_/.+\-]", part)
        for part in parts
    ) and any(
        "_" in part or ("/" in part and re.search(r"[.+\-]", part))
        for part in parts
    )


def is_person_name_catalog(text: str) -> bool:
    """Recognize a standalone comma-separated author/contributor list."""
    value = extract_translation_fragment(text or "").strip()
    terminal_period = value.endswith(".")
    if terminal_period:
        value = value[:-1]
    # Author blocks often carry superscript affiliations and Unicode list
    # punctuation (``、``) after the splitter detaches a footnote wrapper.
    # Remove those non-name payloads before applying the conservative name
    # shape check; a four-name block is still metadata, not prose.
    value = MATH_SPAN_RE.sub(" ", value)
    value = re.sub(r"\\textsuperscript\{[\d*,\s†‡]+\}", "", value)
    value = re.sub(r"\\(?:and|ampersand)\b", ",", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+\band\b\s+", ", ", value, flags=re.IGNORECASE)
    if re.search(r"[.!?。！？]", value):
        return False
    parts = [
        part.strip()
        for part in re.split(r"\s*(?:,|;|，|、)\s*", value)
        if part.strip()
    ]
    if len(parts) < 3:
        return False

    def name_like(part: str) -> bool:
        words = re.findall(r"[A-Za-z][A-Za-z'.-]*", part)
        return (
            1 <= len(words) <= 5
            and all(
                word[0].isupper() or re.fullmatch(r"[A-Z]\.?", word)
                for word in words
            )
        )

    if terminal_period:
        return all(name_like(part) for part in parts)
    return sum(name_like(part) for part in parts) / len(parts) >= 0.85


_CONTACT_METADATA_RE = re.compile(
    r"(?i)\b(?:corresponding|contact)\s+authors?\b|"
    r"\bcontact\b|\bauthors?\s*[:}]"
)
_EMAIL_ADDRESS_RE = re.compile(
    r"(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b"
)

_OPAQUE_CATALOG_CONNECTORS = frozenset({
    "and", "or", "via", "with",
})


def is_email_catalog_fragment(text: str) -> bool:
    """Recognize a standalone list of e-mail addresses.

    A splitter may detach an author block into only its addresses.  Those
    identifiers must be preserved byte-for-byte; asking the model to translate
    them produces an intentional source echo that the quality gate must not
    treat as a failed prose translation.  Keep the predicate strict so a
    sentence that merely mentions an address remains translatable.
    """
    value = extract_translation_fragment(text or "").strip()
    if not value or len(value) > 500:
        return False
    # Shared-domain author notation is an address list, not prose. Match the
    # whole local-part group so punctuation or ordinary prose cannot hide in it.
    local = r"[A-Za-z0-9._%+\-]+"
    address = re.compile(
        r"(?:\\?\{\s*" + local + r"(?:\s*,\s*" + local + r")+\s*\\?\}|"
        + local + r")@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
        re.IGNORECASE,
    )
    residual, count = address.subn(" ", value)
    if not count:
        return False
    residual = re.sub(
        r"\\(?:email|emails|emailtext|href|url|nolinkurl|quad|qquad|centering|small|par)\b\*?",
        " ",
        residual,
        flags=re.IGNORECASE,
    )
    residual = re.sub(r"[{}\[\](),;，、:~\s]+", " ", residual)
    words = [word.lower() for word in re.findall(r"\b[A-Za-z][A-Za-z'-]*\b", residual)]
    return not words or all(word in {"email", "emails", "address", "addresses"} for word in words)


def is_benchmark_name_catalog(text: str) -> bool:
    """Recognize a standalone comma-separated benchmark/name catalog.

    Lists such as ``Empty-8x8-v0, DoorKey-8x8-v0, ...`` are labels, not
    English clauses.  Require several items, no sentence punctuation, and a
    strong identifier shape on each item so explanatory lists still reach the
    translator.
    """
    value = extract_translation_fragment(text or "").strip().rstrip(".。")
    value = re.sub(r"~?\[\s*\]", "", CITATION_COMMAND_RE.sub("", value)).strip()
    if not value or len(value) > 500 or re.search(r"[!?。！？:]", value):
        return False
    value = re.sub(r"\\(?:and|ampersand)\b", ",", value, flags=re.IGNORECASE)
    value = re.sub(r",\s+(?:and|or)\s+", ", ", value, flags=re.IGNORECASE)
    parts = [
        part.strip()
        for part in re.split(r"\s*[,;，、]\s*|\s+(?:and|or|/)\s+", value)
        if part.strip()
    ]
    if len(parts) < 2:
        tokens = value.split()
        return (1 <= len(tokens) <= 6 and bool(re.search(r"\d", value))
                and bool(re.search(r"[a-z][A-Z]|[A-Za-z]-[A-Za-z]", value))
                and all(re.fullmatch(r"(?:[A-Z][A-Za-z0-9_.+-]*|[0-9.]+)", token)
                        for token in tokens))

    def name_like(part: str) -> bool:
        tokens = re.findall(
            r"[A-Za-z][A-Za-z0-9]*(?:[-_.+][A-Za-z0-9]+)*",
            part,
        )
        if not tokens or " ".join(tokens) != re.sub(r"\s+", " ", part).strip():
            return False
        if any(token.lower() in _OPAQUE_CATALOG_CONNECTORS for token in tokens):
            return False
        if any(token.isalpha() and token.islower() and token not in _CATALOG_NAME_WORDS
               for token in tokens):
            return False
        return any(
            any(char.isdigit() for char in token)
            or any(char in token for char in "-_.+")
            or token.isupper()
            or (len(token) > 1 and any(char.isupper() for char in token[1:]))
            for token in tokens
        ) or all(token[0].isupper() or token in _CATALOG_NAME_WORDS for token in tokens)

    accepted = sum(name_like(part) for part in parts)
    return accepted == len(parts) and bool(re.search(
        r"[A-Za-z][0-9]|[A-Za-z][-_.+][A-Za-z0-9]|[a-z][A-Z]|\b[A-Z]{2,}\b", value
    ))


def is_contact_metadata_fragment(text: str) -> bool:
    """Recognize a footnote/line containing author contact metadata."""
    value = extract_translation_fragment(text or "").strip()
    if not value or len(value) > 700:
        return False
    if not _CONTACT_METADATA_RE.search(value) or not _EMAIL_ADDRESS_RE.search(value):
        return False
    # Keep ordinary explanatory prose eligible even when it mentions an
    # address. Contact metadata has at most a short label, names, and emails.
    probe = MATH_SPAN_RE.sub(" ", value)
    probe = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", probe)
    probe = _EMAIL_ADDRESS_RE.sub(" ", probe)
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", probe)
    return len(words) <= 24


_BRACKETED_HEADING_CONNECTORS = frozenset({
    "a", "an", "and", "as", "at", "by", "for", "from", "in", "of",
    "on", "or", "the", "to", "under", "via", "with",
})


def is_bracketed_heading_fragment(text: str) -> bool:
    """Recognize a standalone title in square brackets, not a sentence."""
    value = extract_translation_fragment(text or "").strip()
    if (
        len(value) < 12
        or len(value) > 240
        or not re.fullmatch(r"\[[^\[\]\n]+\]", value)
    ):
        return False
    inner = value[1:-1].strip()
    # A heading may carry a trailing reference; the command name is not part
    # of the title and must not lower the title-likeness score.
    inner = re.sub(
        r"\\(?:ref|eqref|autoref|cref|Cref|pageref|cite[a-z]*)\\*?"
        r"(?:\[[^\]]*\])*\{[^{}]*\}",
        " ",
        inner,
    )
    if re.search(r"[.!?。！？:]", inner):
        return False
    tokens = re.findall(r"[A-Za-z][A-Za-z'-]*", inner)
    if len(tokens) < 3:
        return False
    title_like = sum(
        token[0].isupper()
        or token.isupper()
        or token.lower() in _BRACKETED_HEADING_CONNECTORS
        for token in tokens
    )
    capitalized = sum(token[0].isupper() or token.isupper() for token in tokens)
    return capitalized >= 2 and title_like / len(tokens) >= 0.8


def is_algorithmic_pseudocode_fragment(text: str) -> bool:
    """Recognize compact algorithm control-flow markup, not paper prose."""
    value = extract_translation_fragment(text or "").strip()
    if not value or len(value) > 700 or "$" not in value:
        return False
    if not re.search(
        r"(?i)\\textbf\{(?:if|then|else|for|while|return)\b",
        value,
    ):
        return False
    if not re.search(r"\\textsc\{|\\mathrm\{|\\(?:lor|land|neq|in)\b", value):
        return False
    return not re.search(r"[.!?。！？]", value)


def is_affiliation_metadata_fragment(text: str) -> bool:
    """Recognize superscripted author-affiliation metadata, not paper prose."""
    value = extract_translation_fragment(text or "").strip()
    if not value or not AFFILIATION_MARKER_RE.match(value):
        return False
    probe = re.sub(
        r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?",
        " ",
        value,
    )
    tokens = re.findall(
        r"\b[A-Za-z][A-Za-z0-9]*(?:[-_.+][A-Za-z0-9]+)*\b",
        probe,
    )
    if not tokens or len(tokens) > 18:
        return False
    # Institution names are normally title-cased/acronym-like.  Requiring a
    # strong name shape prevents a superscripted sentence from being hidden.
    name_like = sum(
        token[0].isupper()
        or token.isupper()
        or bool(re.search(r"\d", token))
        for token in tokens
    )
    return name_like / len(tokens) >= 0.7


def is_graphics_path_fragment(text: str) -> bool:
    """Recognize an isolated image path/options fragment."""
    value = extract_translation_fragment(text or "").strip()
    if not value or not re.search(
        r"(?i)\.(?:pdf|png|jpe?g|eps|svg)(?:\}|\s|$)",
        value,
    ):
        return False
    # A path or includegraphics tail has no grammatical sentence words.  Keep
    # this conservative so prose that merely mentions a file remains eligible.
    if re.search(
        r"(?i)\b(?:the|this|that|is|are|shows|showing|we|our|figure)\b",
        value,
    ):
        return False
    return bool(
        re.search(r"[/{]", value)
        and len(re.findall(r"\b[A-Za-z]{2,}\b", value)) <= 12
    )


def is_formatting_label_fragment(text: str) -> bool:
    """Recognize command-wrapped model/series labels without natural prose."""
    value = extract_translation_fragment(text or "").strip()
    if not re.search(r"\\(?:textcolor|textbf|textit)\b", value):
        return False
    probe = latex_prose_probe(value)
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9+.-]*\b", probe)
    if not words:
        return False
    name_like = sum(
        word[0].isupper() or word.isupper() or any(ch.isdigit() for ch in word)
        for word in words
    )
    return name_like >= 2 and name_like / len(words) >= 0.6


def is_unbalanced_latex_fragment(text: str) -> bool:
    """Protect short command fragments split across a surrounding TeX group."""
    value = extract_translation_fragment(text or "").strip()
    return bool(
        value
        and len(value) <= 320
        and re.search(r"\\[A-Za-z@]+", value)
        and _unescaped_brace_balance(value) != 0
    )


def _scan_structural_input_line(value: str, state: dict) -> tuple[dict, bool]:
    """Advance delimiter state for one external-source input command line."""
    current = dict(state or {})
    bracket_depth = int(current.get("bracket_depth", 0))
    brace_depth = int(current.get("brace_depth", 0))
    optional_seen = bool(current.get("optional_seen"))
    optional_closed = bool(current.get("optional_closed"))
    required_seen = bool(current.get("required_seen"))
    escaped = False
    for char in str(value or ""):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "[" and brace_depth == 0:
            bracket_depth += 1
            optional_seen = True
            continue
        if char == "]" and bracket_depth:
            bracket_depth -= 1
            optional_closed = optional_seen and bracket_depth == 0
            continue
        if char == "{" and bracket_depth == 0:
            if brace_depth == 0:
                required_seen = True
            brace_depth += 1
            continue
        if char == "}" and brace_depth:
            brace_depth -= 1

    lines = int(current.get("lines", 0)) + 1
    complete = required_seen and bracket_depth == 0 and brace_depth == 0
    current.update({
        "active": not complete and lines < 64,
        "bracket_depth": bracket_depth,
        "brace_depth": brace_depth,
        "optional_seen": optional_seen,
        "optional_closed": optional_closed,
        "required_seen": required_seen,
        "lines": lines if not complete and lines < 64 else 0,
    })
    return current, complete


def structural_input_command_line_protected(text: str, state=None):
    """Return ``(protected, state)`` for one source-input command line."""
    value = str(text or "")
    current = dict(state or {})
    active = bool(current.get("active"))
    match = STRUCTURAL_INPUT_COMMAND_RE.search(value)
    if not active and not match:
        return False, {}
    fragment = value if active else value[match.start():]
    next_state, complete = _scan_structural_input_line(fragment, current)
    if complete:
        return True, {}
    return True, next_state


def structural_input_command_fragment_protected(text: str, state=None):
    """Apply the source-input command policy to a possibly multiline fragment."""
    current = dict(state or {})
    protected = False
    for line in str(text or "").splitlines(keepends=True) or [str(text or "")]:
        line_protected, current = structural_input_command_line_protected(
            line,
            current,
        )
        protected = protected or line_protected
    return protected, current


def is_structural_input_command_fragment(text: str) -> bool:
    """Return true when a complete fragment contains a source-input command."""
    return bool(STRUCTURAL_INPUT_COMMAND_RE.search(str(text or "")))


def is_tool_call_result_fragment(text: str) -> bool:
    """Recognize a standalone rendered function call followed by its result."""
    value = extract_translation_fragment(text or "").strip()
    probe = re.sub(r"\\allowbreak(?:\{\})?", "", value).replace(r"\{", "{")
    if re.match(r'\{\s*"request"\s*:\s*\{\s*"code"\s*:\s*"', probe):
        return True
    return bool(
        re.match(
            r"^\\texttt\{[A-Za-z][A-Za-z0-9]*(?:\\_+[A-Za-z0-9]+)*"
            r"\([^{}]*\)\}\s*(?:\\;|\$|\s)*\\(?:to|rightarrow)\b",
            value,
        )
    )


_EDITORIAL_MACRO_RE = re.compile(
    r"\\(?P<name>[A-Za-z@]*check)\*?\s*\{",
    re.IGNORECASE,
)
_EDITORIAL_ACTION_RE = re.compile(
    r"(?i)\b(?:approve|check|confirm|review|rewrite|validate|verify)\b"
)


def split_editorial_macro_prose(text: str):
    r"""Split an editorial ``*check`` macro from its prose action argument.

    Internal review annotations such as ``\\ownercheck{Alice}{Rewrite and
    approve the introduction.}`` are command syntax plus a human instruction.
    Sending the complete macro to the model makes it preserve the instruction
    verbatim; preserving the first argument and translating only the second
    keeps both the macro contract and the visible language correct.  Return
    ``(prefix, prose, suffix)`` or ``None`` when the shape is not unambiguous.
    """
    value = str(text or "")
    match = _EDITORIAL_MACRO_RE.search(value)
    if not match:
        return None
    # Only split a line-owned annotation. If ordinary prose precedes the
    # macro, preserving the prefix while translating one nested argument
    # would silently leave that prose untranslated.
    if value[:match.start()].strip():
        return None
    first_open = match.end() - 1
    first_close = _matching_unescaped_brace(value, first_open)
    if first_close < 0:
        return None
    second_open = first_close + 1
    while second_open < len(value) and value[second_open].isspace():
        second_open += 1
    if second_open >= len(value) or value[second_open] != "{":
        return None
    second_close = _matching_unescaped_brace(value, second_open)
    if second_close < 0:
        return None
    prose = value[second_open + 1:second_close]
    probe = latex_prose_probe(prose)
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", probe)
    if (
        len(words) < 2
        or len(probe) < 10
        or not _EDITORIAL_ACTION_RE.search(probe)
        or re.search(r"[\n\r]", prose)
    ):
        return None
    return value[:second_open + 1], prose, value[second_close:]


def _is_code_like_environment_fragment(value: str) -> bool:
    """Recognize a short LaTeX box that embeds executable-looking code.

    Papers often typeset Python/pseudocode inside a normal ``tcolorbox`` or
    custom environment. Requiring both an environment boundary and multiple
    code signatures avoids hiding ordinary prose that merely says "if" or
    "return".
    """
    probe = re.sub(r"\\allowbreak(?:\{\})?", "", value).replace(r"\_", "_")
    if (re.match(r"\s*SELECT\b", probe, re.IGNORECASE)
            and re.search(r"\bFROM\s+[A-Za-z_]\w*", probe, re.IGNORECASE)
            and re.search(r"\b(?:WHERE|JOIN|GROUP\s+BY|ORDER\s+BY)\b", probe, re.IGNORECASE)):
        return True
    has_environment = bool(re.search(r"\\begin\{[A-Za-z][^{}]*\}", probe))
    if len(probe) > 2400:
        return False
    # Splitters may detach complete assignment statements from code boxes.
    # Parse Python without executing it; only assignments with an actual
    # call/attribute/subscript are code, not arbitrary name-like prose.
    if "=" in probe and not has_environment:
        try:
            statements = ast.parse(probe.strip()).body
        except (SyntaxError, ValueError):
            statements = []
        if (statements and all(isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) for node in statements)
                and any(isinstance(node, (ast.Call, ast.Attribute, ast.Subscript))
                        for statement in statements for node in ast.walk(statement))):
            return True
    if (re.match(r"\s*(?:import\s+[A-Za-z_]\w*|from\s+[\w.]+\s+import\b)", probe)
            and re.search(r"\b[A-Za-z_]\w*\s*=\s*[A-Za-z_]\w*\.", probe)):
        return True
    signals = (
        bool(re.search(r"\bclass\s+[A-Za-z_]\w*(?:\([^\n{}]*\))?\s*:", probe)),
        bool(re.search(r"\bdef\s+[A-Za-z_]\w*\s*\(", probe)),
        bool(re.search(r"\bself\.[A-Za-z_]\w*", probe)),
        bool(re.search(r"\b(?:return|yield|elif|else)\b", probe)),
        bool(re.search(r"\b(?:state|transition|kwargs|env_state)\b\s*[.:]", probe)),
        bool(re.search(r"\b(?:EnvResponse|Observation)\s*\(", probe)),
        bool(re.search(r"\b[A-Za-z_]\w*\s*=\s*[^=]", probe)),
    )
    strong = signals[0] or signals[1] or signals[2] or signals[5]
    return strong and (
        sum(signals) >= 2
        if has_environment
        else sum(signals) >= 3 and not re.search(r"[。！？]", probe)
    )


def is_structural_command_data_fragment(text: str) -> bool:
    r"""Recognize command-heavy labels/data detached from surrounding prose.

    The splitter can isolate dataset handles such as ``{Name} {\hfds{...}}``
    or contact metadata from the sentence that introduces them.  Asking the
    model to translate these opaque values is counterproductive: an exact
    pass-through is the only safe result.  Keep this predicate narrow by
    requiring a short fragment, at least one command (or a complete e-mail
    field), and no ordinary grammatical glue.
    """
    value = extract_translation_fragment(text or "").strip()
    if not value:
        return False
    if _is_code_like_environment_fragment(value):
        return True
    # nocite only selects bibliography entries; its keys are never prose.
    if re.fullmatch(r"(?:\s*\\nocite\{[A-Za-z0-9_:./,+*\s-]+\}\s*)+", value):
        return True
    if re.fullmatch(r"(?:\\leavevmode\s*)?\\pdfliteral\s+(?:direct\s*)?\{[^{}]*\}", value):
        return True
    if value.count(r"\colorbox") >= 3 and r"\strut" in value:
        probe = value
        for box in reversed(list(re.finditer(r"\\colorbox(?:\[[^\]]*\])?\{[^{}]*\}\{", value))):
            end = _matching_unescaped_brace(value, box.end() - 1)
            body = value[box.end():end]
            if end >= 0 and body.startswith(r"\textcolor") and r"\strut" in body:
                probe = probe[:box.start()] + probe[end + 1:]
        probe = re.sub(r"\\[A-Za-z@]+|(?<![A-Za-z])(?:pt|plus)\b", "", probe)
        if not re.search(r"[A-Za-z\u4e00-\u9fff]", probe):
            return True
    if len(value) > 500:
        return False
    if is_latex_configuration_command_fragment(value):
        return True
    # Multiple-choice templates are source data, not prose.  The upstream
    # splitter can detach this compact placeholder row from the surrounding
    # prompt and otherwise send it to the LLM, which either echoes it or
    # answers the (missing) question.  Require repeated choice labels and
    # escaped placeholders so ordinary ``A. ...`` sentences remain eligible.
    choice_labels = re.findall(r"(?<![A-Za-z0-9])(?:[A-H])\.\s*", value)
    placeholders = re.findall(
        r"\\\{[A-Za-z][A-Za-z0-9_\\-]*\\\}",
        value,
    )
    choice_probe = re.sub(r"(?<![A-Za-z0-9])[A-H]\.\s*", " ", value)
    if (
        len(choice_labels) >= 2
        and len(placeholders) >= 2
        and (r"\newline" in value or r"\\" in value or "/" in value)
        and not re.search(r"[!?。！？]", choice_probe)
    ):
        return True
    custom_wrapper = re.match(r"^\s*\\([A-Za-z@]+)", value)
    if (
        custom_wrapper
        and re.search(r"(?:Box|Entry|Label|Marker)$", custom_wrapper.group(1))
        and _unescaped_brace_balance(value) == 0
    ):
        payload = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", value)
        payload = re.sub(r"[{}\[\]]", " ", payload)
        words = [
            word.lower()
            for word in re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", payload)
        ]
        prose_glue = {
            "a", "an", "and", "are", "as", "at", "be", "by", "for",
            "from", "has", "have", "in", "is", "it", "of", "on", "or",
            "that", "the", "this", "to", "use", "was", "we", "were", "which",
            "with",
        }
        if words and not any(word in prose_glue for word in words) and len(words) <= 16:
            return True
    if (
        re.search(r"\\(?:emailtext|email)\b", value, flags=re.IGNORECASE)
        and re.search(r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value)
    ):
        return True
    if re.fullmatch(
        r"(?is)\s*(?:\\href(?:\[[^\]]*\])?\{(?:mailto:)?[^{}\s@]+@[^{}\s@]+\}"
        r"\{[^{}\s@]+@[^{}\s@]+\}\s*(?:[,;]\s*)?)+",
        value,
    ):
        return True
    if (
        re.match(
            r"(?i)^\s*(?:g\+\+|gcc|g\+|clang\+\+|clang|rustc|javac|java|"
            r"python(?:3)?|node|go)(?=\s|$)",
            value,
        )
        and re.search(
            r"(?:\s-[A-Za-z]|\.(?:c|cc|cpp|h|py|java|js|rs)\b)",
            value,
        )
        and not re.search(r"[!?。！？]", value)
    ):
        return True
    if re.fullmatch(
        r"(?is)(?:e[- ]?mail|email address)\s*:\s*"
        r"(?:\\?[{}]|[A-Za-z0-9._%+\-\s,])+@[^\s{}]+",
        value,
    ):
        return True
    verb_pattern = re.compile(
        r"\\verb\*?(?P<delimiter>[^A-Za-z0-9\s])"
        r".*?(?P=delimiter)",
        re.DOTALL,
    )
    verb_matches = verb_pattern.findall(value)
    if verb_matches:
        residual = verb_pattern.sub(" ", value)
        residual = re.sub(r"\\[A-Za-z@]+\*?", " ", residual)
        residual_words = [
            word.lower() for word in re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", residual)
        ]
        if not residual_words or all(
            word in {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "use", "with"}
            for word in residual_words
        ):
            return True
    commands = re.findall(r"\\([A-Za-z@]+)", value)
    opaque_commands = {
        "hfds", "dataset", "datasetpath", "repo", "repository", "path",
        "url", "nolinkurl", "href", "includegraphics", "lstinline",
        "verb", "email", "emails", "handle", "tocauthor", "appentry",
        "appsubentry",
    }
    if not commands or not any(name.lower() in opaque_commands for name in commands):
        return False
    payload = re.sub(
        r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?\{[^{}]*\}",
        " ",
        value,
    )
    payload = re.sub(r"\\[A-Za-z@]+\*?", " ", payload)
    words = [word.lower() for word in re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", payload)]
    prose_glue = {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "given", "has", "have", "in", "is", "it", "of", "on", "or", "that",
        "the", "this", "to", "use", "was", "we", "were", "which", "with",
    }
    if any(word in prose_glue for word in words):
        return False
    return not re.search(r"[.!?]", payload) and len(words) <= 12


def is_plain_prose_line_for_rescue(text: str) -> bool:
    """Identify short top-level prose lines stranded beside display math."""
    value = (text or "").strip()
    if not value or value.startswith("%"):
        return False
    if is_translation_exempt_fragment(value):
        return False
    if re.search(
        r"\\(?:begin|end)\{|\\(?:\[|\])|\\(?:section|subsection|subsubsection)"
        r"\*?\s*\{",
        value,
    ):
        return False
    probe = _natural_language_probe(value)
    letters = len(re.findall(r"[A-Za-z]", probe))
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", probe)
    return letters >= 18 and len(words) >= 3


def is_latex_metadata_line(text: str) -> bool:
    """Identify author/institution metadata that may remain in English."""
    return bool(re.match(
        r"^\s*\\(?:"
        r"author|affiliation|icml(?:author|affiliation|correspondingauthor|"
        r"setaffiliationorder|keywords|title|titlerunning|setsymbol|finalcopy)|"
        r"institute|institution|address|email"
        r")\b",
        text or "",
        flags=re.IGNORECASE,
    ))


def _strip_source_data_inline_macros(value: str) -> str:
    """Remove balanced verbatim failure-box payloads without touching prose."""
    replacements = []
    for match in SOURCE_DATA_INLINE_MACRO_OPEN_RE.finditer(value or ""):
        depth = 1
        index = match.end()
        while index < len(value):
            char = value[index]
            escaped = index > 0 and value[index - 1] == "\\"
            if char == "{" and not escaped:
                depth += 1
            elif char == "}" and not escaped:
                depth -= 1
                if depth == 0:
                    replacements.append((match.start(), index + 1))
                    break
            index += 1
    for start, end in reversed(replacements):
        value = value[:start] + " " + value[end:]
    return value


def mixed_untranslated_english_clauses(text: str):
    """Return high-confidence English clauses embedded in Chinese prose.

    A clause must have four words, grammatical glue, one lower-case content
    words, and Chinese on the same fragment.  This deliberately ignores
    ordinary English titles/proper names and intentionally preserved inline
    prompts, code, citations, URLs, and equations.
    """
    probe = _mixed_language_probe(text)
    if len(re.findall(r"[\u4e00-\u9fff]", probe)) < 6:
        return []
    matches = list(MIXED_ENGLISH_WORD_RE.finditer(probe))
    clauses = []
    current = []
    previous_end = 0
    for match in matches:
        gap = probe[previous_end:match.start()] if current else ""
        if current and (
            re.search(r"[\u4e00-\u9fff.!?]", gap)
            or re.search(r"[^\s,;:()\[\]{}~\\'\"-]", gap)
        ):
            clauses.extend(_qualifying_mixed_english_clause(current))
            current = []
        current.append(match)
        previous_end = match.end()
    if current:
        clauses.extend(_qualifying_mixed_english_clause(current))
    return clauses


def absorb_short_prose_bridges(
    fragments: Iterable[Tuple[str, bool]],
    max_translate_chars: int = DEFAULT_TRANSLATION_CHUNK_LIMIT,
) -> List[Tuple[str, bool]]:
    r"""Attach short preserved prose around citations to a neighboring chunk.

    Upstream may split a paragraph at ``\cite{...}`` and preserve pieces such
    as ``\cite{key}, including``.  Those pieces are too short to translate on
    their own, but leaving them untouched creates English seams between Chinese
    chunks.  Absorb only fragments containing ordinary prose and citation/ref
    commands; structural or arbitrary LaTeX commands remain protected.
    """
    items = [[str(text), bool(preserve)] for text, preserve in fragments]

    def has_unclosed_citation(value: str) -> bool:
        """Return true when an upstream split cut through a citation payload."""
        match = re.search(
            r"\\(?:cite|citep|citet|citealp|citeauthor|citeyear|parencite|textcite)"
            r"\*?(?:\[[^\]]*\])?\s*\{",
            value or "",
        )
        if not match:
            return False
        tail = (value or "")[match.start():]
        return tail.count("{") > tail.count("}")

    def bridgeable(value: str) -> bool:
        stripped = value.strip()
        if not stripped or is_inline_prompt_source_data_block(stripped):
            return False
        probe = CITATION_COMMAND_RE.sub(" ", stripped)
        # Upstream can split a multiline citation in the middle of its key
        # list, leaving ``\cite{alpha,`` in a PRESERVE fragment and
        # ``beta}. Prose`` in the neighboring TRANSFORM fragment. Remove the
        # command prefix for bridge classification; after absorption the
        # completed citation is still checked by the exact multiset gate.
        probe = re.sub(
            r"\\(?:cite|citep|citet|citealp|citeauthor|citeyear|parencite|textcite)"
            r"\*?(?:\[[^\]]*\])?\s*\{?",
            " ",
            probe,
        )
        probe = REFERENCE_PAYLOAD_COMMAND_RE.sub(" ", probe)
        probe = MATH_SPAN_RE.sub(" ", probe)
        if re.search(r"\\[A-Za-z@]+", probe):
            return False
        words = re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", probe)
        letters = len(re.findall(r"[A-Za-z]", probe))
        return letters >= 5 and bool(words)

    changed = True
    while changed:
        changed = False
        for index, (value, preserve) in enumerate(items):
            if not preserve or not bridgeable(value):
                continue
            if has_unclosed_citation(value) and index + 1 < len(items):
                # Structural integrity wins over the soft request-size cap:
                # attach an incomplete ``\cite{alpha,`` prefix to the fragment
                # containing its closing brace. The completed fragment can
                # still remain a separate bounded translation request.
                items[index + 1][0] = value + items[index + 1][0]
                del items[index]
                changed = True
                break
            if (
                index > 0
                and not items[index - 1][1]
                and (
                    len(items[index - 1][0]) + len(value)
                    <= recommended_translation_chunk_limit(
                        items[index - 1][0] + value,
                        max_translate_chars,
                    )
                )
            ):
                items[index - 1][0] += value
                del items[index]
                changed = True
                break
            if (
                index + 1 < len(items)
                and not items[index + 1][1]
                and (
                    len(value) + len(items[index + 1][0])
                    <= recommended_translation_chunk_limit(
                        value + items[index + 1][0],
                        max_translate_chars,
                    )
                )
            ):
                items[index + 1][0] = value + items[index + 1][0]
                del items[index]
                changed = True
                break
    return [(text, preserve) for text, preserve in items]


def _qualifying_mixed_english_clause(matches):
    tokens = [match.group(0) for match in matches]
    lowered = [token.lower() for token in tokens]
    content = [
        token for token, lowered_token in zip(tokens, lowered)
        if lowered_token not in MIXED_ENGLISH_CLAUSE_GLUE_WORDS
    ]
    if (
        len(tokens) < 4
        or sum(len(token) for token in tokens) < 12
        or not any(token in MIXED_ENGLISH_CLAUSE_GLUE_WORDS for token in lowered)
        or not content
        or not any(token[0].islower() for token in content)
    ):
        return []
    return [{
        "text": " ".join(tokens)[:220],
        "words": len(tokens),
        "letters": sum(len(token) for token in tokens),
    }]


def is_translation_exempt_fragment(text: str) -> bool:
    """Return whether a fragment is structural data rather than paper prose.

    This is the single source of truth for splitter eligibility, response
    validation, and short-line rescue.  Keeping the composition here prevents
    those paths from slowly growing different allow-lists.
    """
    value = extract_translation_fragment(text or "").strip()
    if not value:
        return True
    predicates = (
        is_latex_metadata_line,
        is_identifier_catalog_fragment,
        is_person_name_catalog,
        is_email_catalog_fragment,
        is_contact_metadata_fragment,
        is_benchmark_name_catalog,
        is_bracketed_heading_fragment,
        is_algorithmic_pseudocode_fragment,
        is_affiliation_metadata_fragment,
        is_graphics_path_fragment,
        is_formatting_label_fragment,
        is_unbalanced_latex_fragment,
        is_tool_call_result_fragment,
        is_structural_input_command_fragment,
        is_structural_command_data_fragment,
        is_latex_configuration_command_fragment,
        is_inline_prompt_source_data_block,
        is_tikz_drawing_fragment,
        is_tikz_style_definition_fragment,
        is_http_endpoint_catalog,
        is_detached_citation_key_list,
        is_pure_latex_math_fragment,
        is_latex_key_value_option_list,
        is_citation_heavy_proper_name_catalog,
    )
    return any(predicate(value) for predicate in predicates)


def llm_translation_response_untranslated(source: str, response: str) -> bool:
    """Detect prose-like source chunks whose response still lacks Chinese."""
    if llm_translation_response_failed(response):
        return True
    raw_source = extract_translation_fragment(source)
    if _python_output_comments(raw_source):
        source_labels = re.sub(r"(?m)^\s*#\s*", "", _natural_language_probe(raw_source))
        response_labels = re.sub(r"(?m)^\s*#\s*", "", _natural_language_probe(response or ""))
        if re.search(r"[A-Za-z]", source_labels) and not re.search(r"[\u4e00-\u9fff]", response_labels):
            return True
        return llm_translation_response_untranslated(source_labels, response_labels) if source_labels.strip() else False
    if is_translation_exempt_fragment(raw_source):
        return False
    # Table labels have independent language ratios. Other cells' benchmark
    # names must not dilute a correctly translated label or hide a prose echo.
    cell_boundary = r"(?<!\\)&|\\\\(?:\[[^\]]*\])?"
    source_cells = re.split(cell_boundary, raw_source)
    response_cells = re.split(cell_boundary, response or "")
    if (len(re.findall(r"(?<!\\)&", raw_source)) >= 2
            and len(source_cells) == len(response_cells)):
        return any(llm_translation_response_untranslated(a, b)
                   for a, b in zip(source_cells, response_cells) if a.strip() or b.strip())
    source_value = strip_inline_code_commands(raw_source)
    if is_translated_heading_proper_name_catalog(
        source_value,
        response or "",
    ):
        return False
    if is_translated_prefix_proper_name_catalog(
        source_value,
        response or "",
    ):
        return False
    source_prose = _natural_language_probe(source_value)
    response_prose = _natural_language_probe(response or "")
    # Acknowledgement lists preserve people's names. Compare the complete
    # ordered lists before measuring only their surrounding prose; a missing,
    # changed or additional name must not qualify for this exception.
    name = r"[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)*(?: [A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)*){1,3}"
    separator = r"(?:\s*[,，、;]\s*(?:(?:and|和)\s*)?|\s+(?:and|和)\s*)"
    catalog = re.compile(rf"(?P<names>{name}(?:{separator}{name}){{2,}})[.。\s]*$")
    source_names = catalog.search(source_prose)
    response_names = catalog.search(response_prose)
    if source_names and response_names:
        if (re.findall(name, source_names.group("names"))
                == re.findall(name, response_names.group("names"))):
            source_prefix = source_prose[:source_names.start()]
            response_prefix = response_prose[:response_names.start()]
            if re.search(r"[\u4e00-\u9fff]", response_prefix):
                if any(word[0].islower() for word in re.findall(r"[A-Za-z]+", response_prefix)):
                    return True
                return llm_translation_response_untranslated(source_prefix, response_prefix)
    # A mostly Chinese response can still leave a grammatical English clause
    # behind.  The historic ratio-only test missed exactly this shape; reject
    # the slot before merge so the existing serialized retry path repairs it.
    if mixed_untranslated_english_clauses(response or ""):
        return True
    source_letters = len(re.findall(r"[A-Za-z]", source_prose))
    source_words = re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", source_prose)
    source_cjk = len(re.findall(r"[\u4e00-\u9fff]", source_prose))
    response_letters = len(re.findall(r"[A-Za-z]", response_prose))
    response_words = re.findall(
        r"\b[A-Za-z][A-Za-z'-]{1,}\b",
        response_prose,
    )
    response_cjk = len(re.findall(r"[\u4e00-\u9fff]", response_prose))

    # Short prose used to rely on long reference keys to cross the generic
    # 40-letter threshold. Once those keys are correctly removed, retain a
    # narrow exact-copy detector so a genuine English echo is still rejected.
    source_word_text = " ".join(word.lower() for word in source_words)
    response_word_text = " ".join(word.lower() for word in response_words)
    copied_short_prose = (
        source_letters >= 12
        and len(source_words) >= 3
        and source_cjk < 8
        and response_letters >= 10
        and response_cjk < 6
        and difflib.SequenceMatcher(
            None,
            source_word_text,
            response_word_text,
        ).ratio() >= 0.92
    )
    return copied_short_prose or (
        source_letters >= 40
        and len(source_words) >= 6
        and source_cjk < 8
        and response_letters >= 24
        and response_cjk < 6
    )


TRANSLATION_STRUCTURAL_UNIT_RE = re.compile(
    r"\\(?:section|subsection|subsubsection|paragraph|subparagraph)"
    r"\*?\s*\{"
)


def latex_logical_lines(text: str) -> List[str]:
    """Keep prose-command arguments and math spans whole without changing bytes."""
    commands = re.compile(r"\\(?:section|subsection|subsubsection|paragraph|subparagraph|caption|footnote|footnotetext)\*?(?:\[[^\]]*\])?\s*\{")
    spans = [(m.start(), m.end()) for m in MATH_SPAN_RE.finditer(text)]
    for match in commands.finditer(text):
        close = _matching_unescaped_brace(text, match.end() - 1)
        if close >= 0:
            spans.append((match.start(), close + 1))
    spans.sort()
    span_index = 0
    lines = []
    start = 0
    while start < len(text):
        end = text.find("\n", start)
        end = len(text) if end < 0 else end + 1
        while span_index < len(spans) and spans[span_index][0] < end:
            close = spans[span_index][1]
            span_index += 1
            if close > end:
                newline = text.find("\n", close)
                end = len(text) if newline < 0 else newline + 1
        lines.append(text[start:end])
        start = end
    return lines


def starts_translation_structural_unit(text: str) -> bool:
    return bool(TRANSLATION_STRUCTURAL_UNIT_RE.match((text or "").lstrip()))


def _split_leading_heading_argument(text: str) -> List[str]:
    """Separate a heading argument from the prose that follows it.

    Keeping ``\\paragraph{...}`` with the following sentence makes the model
    disproportionately likely to copy the short heading while translating the
    body.  The command and its balanced argument form one request; the tail is
    a second request.  Only a leading heading is split, so arbitrary braces in
    ordinary prose remain untouched.
    """
    value = str(text or "")
    match = re.match(
        r"(?s)(?P<leading>\s*\\(?:section|subsection|subsubsection|"
        r"paragraph|subparagraph)\*?\s*)\{",
        value,
    )
    if not match:
        return [value] if value else []
    opening = match.end() - 1
    closing = _matching_unescaped_brace(value, opening)
    if closing < 0:
        return [value]
    heading_end = closing + 1
    tail = value[heading_end:]
    if not tail.strip():
        return [value]
    return [value[:heading_end], tail]


def split_translation_structural_units(text: str) -> List[str]:
    """Split prose before headings so distinct semantic units stay separate."""
    value = str(text or "")
    # Prompt templates use TeX line-break commands (``\\``), which are also
    # structural-unit boundaries.  Keep a complete source-data template as
    # one preserved unit so it cannot be split back into model requests.
    if is_inline_prompt_source_data_block(value):
        return [value] if value else []
    starts = [
        match.start()
        for match in TRANSLATION_STRUCTURAL_UNIT_RE.finditer(value)
    ]
    if not starts:
        return [value] if value else []
    boundaries = [0] + [start for start in starts if start > 0] + [len(value)]
    units = [
        value[boundaries[index]:boundaries[index + 1]]
        for index in range(len(boundaries) - 1)
        if boundaries[index] < boundaries[index + 1]
    ]
    result: List[str] = []
    for unit in units:
        result.extend(_split_leading_heading_argument(unit))
    return result


def recommended_translation_chunk_limit(
    text: str,
    default: int = DEFAULT_TRANSLATION_CHUNK_LIMIT,
) -> int:
    """Return the shared context/structure-aware request cap."""
    return translation_chunk_limit(text, default)


def adaptive_translation_retry_fragments(
    text: str,
    max_translate_chars: int = 480,
) -> List[str]:
    """Subdivide one proven-bad response without changing healthy requests."""
    value = str(text or "")
    if len(value) <= max_translate_chars:
        return [value] if value else []
    return split_translation_line_bounded(
        value,
        max_translate_chars=max_translate_chars,
        min_sentence_chars=min(160, max_translate_chars),
    )


def coalesce_translation_fragments(
    fragments: Iterable[Tuple[str, bool]],
    max_translate_chars: int = DEFAULT_TRANSLATION_CHUNK_LIMIT,
) -> List[Tuple[str, bool]]:
    """Merge prose fragments without recreating tiny or unbounded requests.

    Whitespace-only PRESERVE fragments between two prose chunks are formatting,
    not a semantic boundary. Absorb them into the translation request, while
    retaining structural LaTeX boundaries and a conservative request-size cap.
    """
    items = []
    inline_source_state = {}
    structural_input_state = {}
    for text, preserve in fragments:
        if not text:
            continue
        inline_source, inline_source_state = (
            inline_prompt_source_data_fragment_protected(
                text,
                inline_source_state,
            )
        )
        structural_input, structural_input_state = (
            structural_input_command_fragment_protected(
                text,
                structural_input_state,
            )
        )
        items.append((
            text,
            bool(
                preserve
                or inline_source
                or structural_input
                or is_bracketed_key_value_option_list(text)
            ),
        ))
    result: List[Tuple[str, bool]] = []
    pending_whitespace = ""
    for index, (text, preserve) in enumerate(items):
        next_is_translate = (
            index + 1 < len(items)
            and not items[index + 1][1]
        )
        if (
            preserve
            and text.isspace()
            and result
            and not result[-1][1]
            and next_is_translate
        ):
            pending_whitespace += text
            continue

        if pending_whitespace:
            combined = (
                result[-1][0] + pending_whitespace + text
                if result else text
            )
            combined_limit = recommended_translation_chunk_limit(
                combined,
                max_translate_chars,
            )
            if (
                not preserve
                and not starts_translation_structural_unit(text)
                and not starts_translation_structural_unit(result[-1][0])
                and len(combined) <= combined_limit
            ):
                previous, _ = result[-1]
                result[-1] = (
                    previous + pending_whitespace + text,
                    False,
                )
                pending_whitespace = ""
                continue
            result.append((pending_whitespace, True))
            pending_whitespace = ""

        combined = (result[-1][0] + text) if result else text
        combined_limit = recommended_translation_chunk_limit(
            combined,
            max_translate_chars,
        )
        can_merge = (
            result
            and result[-1][1] == preserve
            and (preserve or not starts_translation_structural_unit(text))
            and (
                preserve
                or not starts_translation_structural_unit(result[-1][0])
            )
            and (
                preserve
                or len(combined) <= combined_limit
            )
        )
        if can_merge:
            previous, _ = result[-1]
            result[-1] = (previous + text, preserve)
        else:
            result.append((text, preserve))
    if pending_whitespace:
        result.append((pending_whitespace, True))
    return result


def split_translation_line_bounded(
    line: str,
    max_translate_chars: int = DEFAULT_TRANSLATION_CHUNK_LIMIT,
    min_sentence_chars: int = 180,
) -> List[str]:
    r"""Split prose without cutting open TeX groups or inline math delimiters.

    Sentence punctuation is preferred, then top-level whitespace, then a plain
    text character boundary.  ``$...$``, ``$$...$$``, ``\(...\)``, ``\[...\]``
    and brace groups are kept balanced.  A single protected TeX group may
    necessarily exceed the cap, but ordinary unpunctuated prose remains bounded.
    """
    value = str(line or "")
    if not value:
        return []
    max_chars = max(1, int(max_translate_chars))
    min_chars = max(1, min(int(min_sentence_chars), max_chars))

    safe_positions = []
    whitespace_positions = []
    sentence_positions = []
    brace_depth = 0
    math_mode = ""
    index = 0

    def escaped(position):
        backslashes = 0
        cursor = position - 1
        while cursor >= 0 and value[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        return backslashes % 2 == 1

    while index < len(value):
        token_end = index + 1
        if value.startswith(r"\(", index) and not escaped(index):
            if not math_mode:
                math_mode = "paren"
            token_end = index + 2
        elif value.startswith(r"\)", index) and not escaped(index):
            if math_mode == "paren":
                math_mode = ""
            token_end = index + 2
        elif value.startswith(r"\[", index) and not escaped(index):
            if not math_mode:
                math_mode = "bracket"
            token_end = index + 2
        elif value.startswith(r"\]", index) and not escaped(index):
            if math_mode == "bracket":
                math_mode = ""
            token_end = index + 2
        elif value.startswith("$$", index) and not escaped(index):
            math_mode = "" if math_mode == "display-dollar" else (
                "display-dollar" if not math_mode else math_mode
            )
            token_end = index + 2
        elif value[index] == "$" and not escaped(index):
            math_mode = "" if math_mode == "dollar" else (
                "dollar" if not math_mode else math_mode
            )
        elif not math_mode and value[index] == "{" and not escaped(index):
            brace_depth += 1
        elif (
            not math_mode
            and value[index] == "}"
            and not escaped(index)
            and brace_depth > 0
        ):
            brace_depth -= 1
        elif (
            not math_mode
            and brace_depth == 0
            and value[index] == "\\"
            and index + 1 < len(value)
            and value[index + 1].isalpha()
        ):
            token_end = index + 2
            while token_end < len(value) and (
                value[token_end].isalpha() or value[token_end] == "@"
            ):
                token_end += 1
            if token_end < len(value) and value[token_end] == "*":
                token_end += 1

        index = token_end
        if math_mode or brace_depth:
            continue

        safe_positions.append(index)
        previous = value[index - 1]
        if previous.isspace():
            whitespace_positions.append(index)
        if previous in ".;!?。；！？":
            following = value[index] if index < len(value) else ""
            if not following or following.isspace():
                sentence_positions.append(index)

    if not safe_positions or safe_positions[-1] != len(value):
        safe_positions.append(len(value))

    parts = []
    start = 0
    while start < len(value):
        remaining = len(value) - start
        preferred = next(
            (
                position
                for position in sentence_positions
                if start + min_chars <= position <= start + max_chars
            ),
            None,
        )
        if preferred is not None:
            end = preferred
            while (
                end < len(value)
                and value[end].isspace()
                and value[end] != "\n"
                and end - start < max_chars
            ):
                end += 1
        elif remaining <= max_chars:
            end = len(value)
        else:
            whitespace = [
                position
                for position in whitespace_positions
                if start < position <= start + max_chars
            ]
            safe = [
                position
                for position in safe_positions
                if start < position <= start + max_chars
            ]
            if whitespace:
                end = whitespace[-1]
            elif safe:
                end = safe[-1]
            else:
                # The cap falls inside one protected TeX group/math span.  Move
                # to its first balanced boundary instead of emitting malformed
                # chunks; ordinary prose always has safe character boundaries.
                end = next(
                    (position for position in safe_positions if position > start),
                    len(value),
                )
        if end <= start:
            end = min(len(value), start + max_chars)
        parts.append(value[start:end])
        start = end
    return parts


def enforce_translation_fragment_limits(
    fragments: Iterable[Tuple[str, bool]],
    max_translate_chars: int = DEFAULT_TRANSLATION_CHUNK_LIMIT,
) -> List[Tuple[str, bool]]:
    """Apply the dynamic request-size invariant after all merge/bridge passes."""
    bounded: List[Tuple[str, bool]] = []
    for text, preserve in fragments:
        value = str(text)
        if preserve or not value.strip():
            bounded.append((value, True))
            continue
        limit = recommended_translation_chunk_limit(
            value,
            max_translate_chars,
        )
        if len(value) <= limit:
            bounded.append((value, False))
            continue
        bounded.extend(
            (part, not part.strip())
            for part in split_translation_line_bounded(
                value,
                max_translate_chars=limit,
                min_sentence_chars=180,
            )
        )
    return bounded


def _extra_artifact_patterns() -> List[object]:
    raw = os.environ.get("PAPER_TRANS_EXTRA_LLM_ARTIFACT_PATTERNS", "")
    if not raw.strip():
        return []
    patterns = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        patterns.append(re.compile(line, re.DOTALL))
    return patterns


def strip_llm_translation_artifacts(text: str) -> Tuple[str, int]:
    new_text = text
    total = 0
    for pattern in (*LLM_ARTIFACT_PATTERNS, *_extra_artifact_patterns()):
        new_text, count = pattern.subn("", new_text)
        total += count
    return new_text, total


def find_uncommented_latex_token(text: str, token: str) -> int:
    """Return the first TeX token position outside an unescaped ``%`` comment."""
    offset = 0
    for line in (text or "").splitlines(keepends=True):
        comment_at = len(line)
        for index, char in enumerate(line):
            if char != "%":
                continue
            backslashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                backslashes += 1
                cursor -= 1
            if backslashes % 2 == 0:
                comment_at = index
                break
        position = line[:comment_at].find(token)
        if position >= 0:
            return offset + position
        offset += len(line)
    return -1


def _safe_top_level_line_start(text: str, position: int) -> int:
    """Return a line boundary before ``position`` that is outside TeX groups.

    A command use can occur inside a multi-line ``\newcommand`` body.  Inserting
    a fallback directly before that use makes the fallback local to the macro
    body, so it disappears before the command is expanded.  Track brace depth
    and comments and move the insertion point back to the line that opened the
    surrounding top-level construct.
    """
    source = text or ""
    limit = max(0, min(position, len(source)))
    # Balanced braces between arguments are not a statement boundary:
    # \newenvironment{name}[1]\n{opening}\n{closing} is one definition.
    definition = re.compile(
        r"\\(?:newenvironment|renewenvironment|newcommand|renewcommand|"
        r"providecommand|DeclareRobustCommand|"
        r"(?:New|Renew|Provide|Declare)DocumentCommand)\*?"
    )
    for match in definition.finditer(source, 0, limit):
        cursor = match.end()
        groups = 3 if "environment" in match.group() else 2
        if "DocumentCommand" in match.group():
            groups = 3
            bare_name = re.match(r"\s*\\[A-Za-z@]+", source[cursor:])
            if bare_name:
                cursor += bare_name.end()
                groups = 2
        for _ in range(groups):
            while cursor < len(source):
                if source[cursor].isspace():
                    cursor += 1
                elif source[cursor] == "%":
                    newline = source.find("\n", cursor)
                    cursor = len(source) if newline < 0 else newline + 1
                elif source[cursor] == "[":
                    close = source.find("]", cursor + 1)
                    if close < 0:
                        break
                    cursor = close + 1
                else:
                    break
            if cursor >= len(source) or source[cursor] != "{":
                break
            close = _find_matching_brace(source, cursor)
            if close < 0:
                break
            cursor = close + 1
        if match.start() < limit < cursor:
            limit = match.start()
            break
    brace_depth = 0
    bracket_depth = 0
    line_start = 0
    safe_line_start = 0
    index = 0
    in_comment = False
    conditional_depth = 0
    conditional_starts = {
        "if", "ifcat", "ifnum", "ifdim", "ifodd", "ifvmode", "ifhmode",
        "ifmmode", "ifinner", "ifvoid", "ifhbox", "ifvbox", "ifx",
        "ifeof", "iftrue", "iffalse", "ifcase", "ifdefined", "ifcsname",
        "iffontchar",
    }

    while index < limit:
        char = source[index]
        if char == "\n":
            index += 1
            line_start = index
            in_comment = False
            if brace_depth == 0 and bracket_depth == 0 and conditional_depth == 0:
                safe_line_start = line_start
            continue
        if in_comment:
            index += 1
            continue
        if char == "%":
            in_comment = True
            index += 1
            continue
        if char == "\\":
            command = re.match(r"\\([A-Za-z@]+)", source[index:])
            if command:
                name = command.group(1)
                if not brace_depth and not bracket_depth:
                    if name in conditional_starts:
                        conditional_depth += 1
                    elif name == "fi" and conditional_depth:
                        conditional_depth -= 1
                index += len(command.group(0))
                continue
            # A control symbol such as ``\{`` does not open a TeX group.
            index += 2
            continue
        if char == "{":
            if (
                brace_depth == 0
                and bracket_depth == 0
                and line_start == safe_line_start
            ):
                safe_line_start = line_start
            brace_depth += 1
        elif char == "}" and brace_depth:
            brace_depth -= 1
        elif char == "[":
            if (
                brace_depth == 0
                and bracket_depth == 0
                and line_start == safe_line_start
            ):
                safe_line_start = line_start
            bracket_depth += 1
        elif char == "]" and bracket_depth:
            bracket_depth -= 1
        index += 1

    return safe_line_start if (brace_depth or bracket_depth or conditional_depth) else line_start


def insert_latex_preamble_snippet(
    text: str,
    insertion: str,
    command_markers: Iterable[str] = (),
) -> Tuple[str, bool]:
    """Insert a snippet at a top-level preamble boundary.

    The earliest command marker still determines ordering, but a marker nested
    in a macro argument or primitive conditional is mapped back to its outer
    top-level line. This keeps fallbacks out of local or inactive branches
    while retaining the previous "before first use" behavior.
    """
    snippet = insertion.strip()
    if not snippet or snippet in text:
        return text, False

    positions = []
    for marker in command_markers:
        token = marker if marker.startswith("\\") else "\\" + marker
        pos = find_uncommented_latex_token(text, token)
        if pos >= 0:
            positions.append(pos)

    begin_doc = find_uncommented_latex_token(text, r"\begin{document}")
    if positions:
        pos = min(positions)
        if begin_doc < 0 or pos < begin_doc:
            insert_at = _safe_top_level_line_start(text, pos)
            return text[:insert_at] + insertion + "\n" + text[insert_at:], True

    if begin_doc >= 0:
        insert_at = _safe_top_level_line_start(text, begin_doc)
        return text[:insert_at] + insertion + "\n" + text[insert_at:], True
    return text + ("" if text.endswith("\n") else "\n") + insertion + "\n", True


def _latex_command_defined(text: str, name: str) -> bool:
    pattern = re.compile(
        r"\\(?:providecommand|newcommand|renewcommand)\*?\s*"
        r"(?:\{\\" + re.escape(name) + r"\}|\\" + re.escape(name) + r"\b)"
        r"|\\def\\" + re.escape(name) + r"\b"
    )
    return bool(pattern.search(text or ""))


_CUSTOM_MACRO_DEF_START_RE = re.compile(
    r"(?m)^[ \t]*\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*"
    r"(?:\{\\(?P<braced>[A-Za-z@]+)\}|\\(?P<bare>[A-Za-z@]+))"
)


def _custom_macro_definition_blocks(text: str):
    """Yield named, balanced custom-command definitions from one TeX source."""
    source = text or ""
    for match in _CUSTOM_MACRO_DEF_START_RE.finditer(source):
        name = match.group("braced") or match.group("bare")
        cursor = match.end()
        while cursor < len(source) and source[cursor].isspace():
            cursor += 1
        # Skip an optional argument count/default without interpreting its body.
        while cursor < len(source) and source[cursor] == "[":
            close = source.find("]", cursor + 1)
            if close < 0:
                break
            cursor = close + 1
            while cursor < len(source) and source[cursor].isspace():
                cursor += 1
        if cursor >= len(source) or source[cursor] != "{":
            continue
        close = _find_matching_brace(source, cursor)
        if close < 0:
            continue
        end = close + 1
        while end < len(source) and source[end] in " \t":
            end += 1
        if source.startswith("\r\n", end):
            end += 2
        elif end < len(source) and source[end] == "\n":
            end += 1
        yield name, source[match.start():end].rstrip()


def restore_missing_custom_macro_definitions(
    translated: str,
    original_sources: str,
) -> Tuple[str, int]:
    r"""Restore source-defined macros dropped while translating local preambles.

    The translated main TeX can keep ``\input`` files at runtime, while the
    plugin translates those files independently and occasionally drops a
    harmless ``\newcommand`` definition.  Reusing only definitions that are
    present in the original source and actually used by the translated body
    keeps this repair narrow; ``\providecommand`` also avoids colliding with a
    package that already supplies the same symbol.
    """
    source = translated or ""
    if not original_sources or "paper-trans restored source macros" in source:
        return source, 0

    definitions = {}
    for name, block in _custom_macro_definition_blocks(original_sources):
        definitions.setdefault(name, block)
    if not definitions:
        return source, 0

    missing = []
    for name, block in definitions.items():
        if _latex_command_defined(source, name):
            continue
        if not re.search(r"\\" + re.escape(name) + r"(?![A-Za-z@])", source):
            continue
        fallback = re.sub(
            r"\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?",
            r"\\providecommand",
            block,
            count=1,
        )
        missing.append(fallback)
    if not missing:
        return source, 0

    insertion = "% paper-trans restored source macros\n" + "\n".join(missing)
    fixed, inserted = insert_latex_preamble_snippet(
        source,
        insertion,
        tuple(definitions),
    )
    return (fixed, len(missing)) if inserted else (source, 0)


def _latex_package_loaded(text: str, name: str) -> bool:
    pattern = re.compile(
        r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\s*\{[^}]*\b"
        + re.escape(name)
        + r"\b[^}]*\}"
    )
    return bool(pattern.search(text or ""))


def normalize_tex_include_target(target: str) -> str:
    r"""Normalize harmless whitespace inside ``\input{...}`` references."""
    return (target or "").strip()


def is_dynamic_tex_include_target(target: str) -> bool:
    r"""Return true when an include target is resolved through TeX macros."""
    value = normalize_tex_include_target(target)
    return bool(re.search(r"\\[A-Za-z@]+|#[1-9]", value))


def requires_runtime_tex_scope(text: str, caller_prefix: str) -> bool:
    r"""Return true when flattening a TeX file can change its execution scope.

    Files that change catcodes or use ``@``-named internals must be read by
    TeX at their original call site.  Inlining them into a macro argument
    tokenizes the body under the caller's catcodes and can make otherwise
    valid generated figures fail before their local setup runs.
    """
    source = text or ""
    return _unescaped_brace_balance(caller_prefix) > 0 and bool(
        re.search(r"\\make(?:atletter|atother)\b", source)
        or re.search(r"\\catcode\s*`", source)
    )


def fontawesome_command_names(text: str) -> Tuple[str, ...]:
    """Return FontAwesome-style zero-argument commands used by a document."""
    names = set(re.findall(r"\\(fa[A-Z][A-Za-z]+)\b", text or ""))
    names.discard("faIcon")  # faIcon itself takes a mandatory icon-name argument.
    return tuple(sorted(names))


def add_fontawesome_legacy_aliases(
    text: str,
    sibling_text: str = "",
) -> Tuple[str, int]:
    r"""Add deterministic FontAwesome fallbacks at top-level preamble scope.

    Older versions inserted the tagged block immediately before the first icon
    token.  When that token lived inside a ``\newcommand`` body, every
    ``\providecommand`` became local and the icon was still undefined at use
    time.  Remove all historical tagged blocks first, then rebuild one block at
    a safe top-level boundary.
    """
    marker = "% paper-trans fallback for fontawesome5 legacy aliases"
    tagged_block = re.compile(
        r"(?m)^" + re.escape(marker) + r"\r?\n"
        r"(?:\\providecommand\{\\fa[A-Za-z]+\}\{[^\n]*\}\r?\n?)+"
    )
    source, removed_blocks = tagged_block.subn("", text or "")

    aliases = {
        "faFile": ("file", "F"),
        "faGlobe": ("globe", "G"),
        "faGithub": ("github", "GH"),
        "faSearch": ("search", "S"),
        "faTrophy": ("trophy", "T"),
        "faDatabase": ("database", "DB"),
        "faEnvelope": ("envelope", "@"),
        "faEnvelopeO": ("envelope", "@"),
        "faGem": ("gem", "*"),
    }
    combined = source + "\n" + (sibling_text or "")
    # Some templates define legacy names only in the ``fontawesome5``-absent
    # branch of ``\IfFileExists``. A plain textual definition scan sees that
    # dead branch and incorrectly suppresses the fallback even when the
    # package is present but does not export the old alias.
    conditional_fontawesome = bool(re.search(
        r"\\IfFileExists\s*\{\s*fontawesome5\.sty\s*\}",
        combined,
        flags=re.IGNORECASE,
    ))
    package_loaded = _latex_package_loaded(combined, "fontawesome5")
    names = [
        name
        for name in fontawesome_command_names(combined)
        if (
            not _latex_command_defined(combined, name)
            or (conditional_fontawesome and package_loaded)
        )
    ]
    if not names:
        return source, removed_blocks

    lines = [marker]
    for name in names:
        alias = aliases.get(name)
        if alias is None:
            lines.append(r"\providecommand{\%s}{\textbullet}" % name)
            continue
        icon, fallback = alias
        lines.append(
            r"\providecommand{\%s}{\ifcsname faIcon\endcsname\faIcon{%s}"
            r"\else\textcircled{%s}\fi}" % (name, icon, fallback)
        )

    insertion = "\n".join(lines)
    # An icon can live only in a local file reached through ``\input``.  In
    # that case the merged main TeX has no icon token before the input, so the
    # old marker set placed fallbacks after the local preamble and TeX still
    # saw the command as undefined.  Keep the fallback before local inputs
    # while retaining the first-use ordering for flattened documents.
    fixed, inserted = insert_latex_preamble_snippet(
        source,
        insertion,
        tuple(names) + (r'\input', r'\include'),
    )
    if not inserted:
        return source, removed_blocks
    if fixed == text:
        return text, 0
    return fixed, max(len(names), removed_blocks)


def restore_environment_opening_options(
    translated: str, original: str, environment: str
) -> Tuple[str, int]:
    """Restore bracketed environment options by occurrence from the source TeX."""

    def spans(source: str, tolerate_malformed: bool = False):
        results = []
        pattern = re.compile(r"\\begin\{" + re.escape(environment) + r"\}")
        for match in pattern.finditer(source):
            pos = match.end()
            while pos < len(source) and source[pos].isspace():
                pos += 1
            if pos >= len(source) or source[pos] != "[":
                continue
            depth = 0
            escaped = False
            for end in range(pos, len(source)):
                char = source[end]
                if escaped:
                    escaped = False
                    continue
                if char == "\\":
                    escaped = True
                    continue
                if char == "[":
                    depth += 1
                elif char == "]":
                    depth -= 1
                    if depth == 0:
                        results.append((pos, end + 1, source[pos:end + 1]))
                        break
            if results and results[-1][0] == pos:
                continue
            if not tolerate_malformed:
                continue
            # A translated option key can lose its closing ``]`` (or have
            # prose inserted before the body). Stop at the next environment
            # boundary and replace that whole malformed tail with the source
            # option list. This keeps the repair occurrence-based and does
            # not guess individual package keys.
            boundaries = [
                candidate
                for candidate in (
                    source.find(r"\begin{", pos),
                    source.find(r"\end{", pos),
                )
                if candidate >= 0
            ]
            if boundaries:
                end = min(boundaries)
                results.append((pos, end, source[pos:end]))
        return results

    translated_spans = spans(translated or "", tolerate_malformed=True)
    original_spans = spans(original or "")
    replacements = []
    for translated_span, original_span in zip(translated_spans, original_spans):
        start, end, current = translated_span
        source_options = original_span[2]
        if current != source_options:
            replacements.append((start, end, source_options))

    fixed = translated or ""
    for start, end, source_options in reversed(replacements):
        fixed = fixed[:start] + source_options + fixed[end:]
    return fixed, len(replacements)


def remove_unmatched_environment_endings(
    text: str,
    environments: Iterable[str] = ("tcolorbox",),
) -> Tuple[str, int]:
    """Remove closing tags that have no matching earlier opening tag."""
    source = text or ""
    allowed = set(environments)
    depths = {name: 0 for name in allowed}
    removals = []
    group_depth = 0
    # Macro definitions and patch/search arguments contain literal environment
    # tokens. They are not document-level openings/closings to balance.
    pattern = re.compile(r"\\(?P<kind>begin|end)\{(?P<name>[^{}]+)\}|\\[{}%]|%[^\n]*|[{}]")
    for match in pattern.finditer(source):
        token = match.group(0)
        if token == "{":
            group_depth += 1
        elif token == "}":
            group_depth = max(0, group_depth - 1)
        name = match.group("name")
        if group_depth or name not in allowed:
            continue
        if match.group("kind") == "begin":
            depths[name] += 1
        elif depths[name]:
            depths[name] -= 1
        else:
            removals.append((match.start(), match.end()))

    fixed = source
    for start, end in reversed(removals):
        fixed = fixed[:start] + fixed[end:]
    return fixed, len(removals)


def normalize_tikz_matrix_node_linebreaks(text: str) -> Tuple[str, int]:
    """Replace inline ``\\`` inside TikZ matrix node text with a safe space."""
    source = text or ""
    pattern = re.compile(
        r"\\matrix\b.*?^[ \t]*\};[ \t]*$",
        re.DOTALL | re.MULTILINE,
    )
    total = 0

    def replace_block(match):
        nonlocal total
        block, count = re.subn(
            r"(?<=[A-Za-z0-9)])\\\\(?=[A-Za-z0-9(])",
            " ",
            match.group(0),
        )
        total += count
        return block

    return pattern.sub(replace_block, source), total


def disable_fragile_tikz_matrix_legends(text: str) -> Tuple[str, int]:
    """Omit matrix-of-nodes legends that embed explicit node/draw commands."""
    pattern = re.compile(
        r"\\matrix\b.*?^[ \t]*\};[ \t]*$",
        re.DOTALL | re.MULTILINE,
    )

    total = 0

    def replace(match):
        nonlocal total
        block = match.group(0)
        if "matrix of nodes" not in block:
            return block
        # A matrix-of-nodes is also a valid way to build the main diagram.
        # Restrict this lossy fallback to blocks positioned as legends around
        # the current picture bounding box (or explicitly named as a legend).
        lowered = block.lower()
        if "current bounding box" not in lowered and "legend" not in lowered:
            return block
        if r"\node" not in block and r"\draw" not in block:
            return block
        total += 1
        return "% paper-trans: omitted incompatible TikZ matrix legend"

    return pattern.sub(replace, text or ""), total


_TAGGED_PROVIDECOMMAND_FALLBACK_RE = re.compile(
    r"(?m)^(?P<block>% paper-trans fallback[^\r\n]*\r?\n"
    r"(?:\\providecommand[^\r\n]*(?:\r?\n|$))+)"
)


def _relocate_unsafe_tagged_preamble_fallbacks(text: str) -> Tuple[str, int]:
    """Move generated providecommand blocks out of multiline TeX arguments."""
    source = text or ""
    moved = 0
    matches = list(_TAGGED_PROVIDECOMMAND_FALLBACK_RE.finditer(source))
    for match in reversed(matches):
        line_start = source.rfind("\n", 0, match.start()) + 1
        without_block = source[:match.start()] + source[match.end():]
        safe_start = _safe_top_level_line_start(without_block, match.start())
        if safe_start == line_start:
            continue
        block = match.group("block").rstrip("\r\n")
        source = without_block
        source = source[:safe_start] + block + "\n" + source[safe_start:]
        moved += 1
    return source, moved


def add_xelatex_compatibility_fallbacks(text: str) -> Tuple[str, int]:
    """Add safe fallbacks for templates assuming pdfLaTeX/inputenc/fontspec state."""
    source = text or ""
    source, malformed_text_repairs = repair_missing_text_command_opening_braces(source)
    source, historical_repairs = _relocate_unsafe_tagged_preamble_fallbacks(
        source
    )

    # The slim XeLaTeX image does not ship Windows/macOS CTeX fonts.  Keeping
    # those fontset options makes XeCJK fall back through unavailable font
    # metrics and can surface as a misleading ``Missing number`` at an
    # otherwise valid Chinese footnote.  Fandol is bundled in the image and
    # is the only portable CTeX fontset for this runtime.
    source, ctex_fontset_repairs = re.subn(
        r"(?m)(\\documentclass\[[^\]\n]*?)\bfontset=(?:windows|mac|ubuntu)\b",
        r"\g<1>fontset=fandol",
        source,
        flags=re.IGNORECASE,
    )

    # CJKutf8's tilde activation belongs to its legacy 8-bit input path.  The
    # translated document is compiled by a Unicode engine, where the command
    # may not exist and has no useful work left to do.  Normalize the setup
    # directive here instead of teaching the compiler to ignore its error.
    source, legacy_cjk_setup_repairs = re.subn(
        r"(?m)^(?P<indent>[ \t]*)\\CJKtilde[ \t]*(?:%[^\r\n]*)?$",
        r"\g<indent>% paper-trans: omitted legacy CJK tilde activation",
        source,
    )

    # v4.36 located ``\begin{document}`` with a raw string search.  A template
    # comment containing that example token could therefore be split by the
    # natbib fallback and turn the remaining comment tail into executable TeX.
    broken_natbib_comment = "\n".join([
        r"% Outer hook fires during % paper-trans fallback for missing natbib citation commands",
        r"\providecommand{\citep}[2][]{\cite{#2}}",
        r"\providecommand{\citet}[2][]{\cite{#2}}",
        r"\begin{document} processing;",
    ])
    if broken_natbib_comment in source:
        historical_repairs = source.count(broken_natbib_comment)
        source = source.replace(
            broken_natbib_comment,
            r"% Outer hook fires during \begin{document} processing;",
        )

    # Replace the first-generation CJK fallback, which used ``providecommand``
    # with ``\csname`` and can emit "already defined" errors on CJKutf8.
    legacy_cjk = "\n".join([
        r"% paper-trans fallback for legacy CJK environments under XeLaTeX",
        r"\expandafter\providecommand\csname CJK\endcsname[2]{}",
        r"\expandafter\providecommand\csname endCJK\endcsname{}",
        r"\expandafter\providecommand\csname CJK*\endcsname[2]{}",
        r"\expandafter\providecommand\csname endCJK*\endcsname{}",
        r"\providecommand{\CJKfamily}[1]{}",
    ])
    source = source.replace(legacy_cjk + "\n", "").replace(legacy_cjk, "")

    needs_inputencoding = (
        (r"\inputencodingname" in source
         or r"\newtcblisting" in source
         or r"\DeclareTCBListing" in source
         or "listing only" in source)
        and not _latex_command_defined(source, "inputencodingname")
    )
    # fontspec owns these commands. Historical no-op fallbacks preempted its
    # NewDocumentCommand definitions and left trailing font options as text.
    removed_font_noops = 0
    for legacy in (
        r"\providecommand{\setmainfont}[2][]{}",
        r"\providecommand{\setsansfont}[2][]{}",
        r"\providecommand{\setmonofont}[2][]{}",
        r"\providecommand{\newfontfamily}[3][]{\providecommand#2{}}",
    ):
        if legacy in source:
            source = source.replace(legacy, "")
            removed_font_noops += 1
    needs_xspace_noop = (
        r"\xspace" in source
        and not _latex_command_defined(source, "xspace")
        and not _latex_package_loaded(source, "xspace")
    )
    needs_pdfmatch_noop = (
        r"\pdfmatch" in source
        and not _latex_command_defined(source, "pdfmatch")
    )
    needs_textls_fallback = (
        r"\textls" in source
        and not _latex_command_defined(source, "textls")
    )
    text_symbol_fallbacks = (
        ("textendash", "--"),
        ("textemdash", "---"),
        ("textminus", "-"),
    )
    missing_text_symbols = [
        (name, replacement)
        for name, replacement in text_symbol_fallbacks
        if "\\" + name in source and not _latex_command_defined(source, name)
    ]
    needs_abscontent_fallback = (
        r"\abscontent" in source
        and not _latex_command_defined(source, "abscontent")
    )
    needs_href_fallback = (
        r"\href" in source
        and not _latex_command_defined(source, "href")
        and not _latex_package_loaded(source, "hyperref")
    )
    needs_natbib_cite_fallback = (
        (r"\citep" in source or r"\citet" in source)
        and not _latex_package_loaded(source, "natbib")
    )
    needs_mathbb_fallback = (
        r"\mathbb" in source
        and not _latex_command_defined(source, "mathbb")
        and not _latex_package_loaded(source, "amsfonts")
        and not _latex_package_loaded(source, "amssymb")
    )
    needs_appendices_fallback = (
        r"\begin{appendices}" in source
        and not re.search(r"\\(?:newenvironment|renewenvironment)\s*\{appendices\}", source)
        and not _latex_package_loaded(source, "appendix")
    )
    needs_booktabs_fallback = (
        any(command in source for command in (r"\toprule", r"\midrule", r"\bottomrule"))
        and not _latex_package_loaded(source, "booktabs")
    )
    needs_multirow_fallback = (
        r"\multirow" in source
        and not _latex_command_defined(source, "multirow")
        and not _latex_package_loaded(source, "multirow")
    )
    needs_bbding_symbol_fallback = any(
        command in source
        for command in (r"\CheckmarkBold", r"\XSolidBrush")
    )
    needs_cjk_environment_fallback = bool(
        re.search(r"\\(?:begin|end)\{CJK\*?\}", source)
        # Some legacy papers load CJKutf8 but the package does not expose the
        # CJK environments under XeLaTeX (or the slim image's compatibility
        # layer).  The emitted ``ifcsname`` guards are no-ops when the package
        # really did define them, so key this fallback on actual source
        # environments rather than the package declaration alone.
        and not _latex_command_defined(source, "CJK")
    )
    # AAAI templates define ``\aaai@affiliations`` only in the pdfTeX branch
    # of some releases.  The translated pipeline uses XeLaTeX, so a source
    # that guards ``\affiliations`` with ``\ifpdf`` can reach ``\maketitle``
    # with the internal macro undefined.  A no-op is safe when the class did
    # define it and restores the XeLaTeX branch when it did not.
    needs_aaai_affiliations_fallback = bool(
        re.search(
            r"\\(?:usepackage|RequirePackage)(?:\[[^\]]*\])?\s*"
            r"\{[^}]*\baaai20\d{2}\b[^}]*\}",
            source,
            flags=re.IGNORECASE,
        )
        and r"\affiliations" in source
        and not _latex_command_defined(source, "aaai@affiliations")
    )

    total = (
        malformed_text_repairs
        + historical_repairs
        + legacy_cjk_setup_repairs
        + ctex_fontset_repairs
        + removed_font_noops
    )
    if needs_inputencoding:
        insertion = "\n".join([
            r"% paper-trans fallback for XeLaTeX compatibility commands",
            r"\providecommand{\inputencodingname}{utf8}",
        ])
        markers = ["inputencodingname"] if r"\inputencodingname" in source else []
        source, changed = insert_latex_preamble_snippet(source, insertion, markers)
        total += int(changed)

    if needs_xspace_noop:
        insertion = "\n".join([
            r"% paper-trans fallback for missing xspace package",
            r"\providecommand{\xspace}{}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["xspace"])
        total += int(changed)

    if needs_pdfmatch_noop:
        insertion = "\n".join([
            r"% paper-trans fallback for missing pdfTeX regex primitive",
            r"\providecommand{\pdfmatch}[2]{0}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["pdfmatch"])
        total += int(changed)

    if needs_textls_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for unavailable microtype tracking",
            r"\providecommand{\textls}[2][]{#2}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["textls"])
        total += int(changed)

    if missing_text_symbols:
        insertion = "\n".join(
            [r"% paper-trans fallback for missing textcomp symbols"]
            + [
                rf"\providecommand{{\{name}}}{{{replacement}}}"
                for name, replacement in missing_text_symbols
            ]
        )
        source, changed = insert_latex_preamble_snippet(
            source,
            insertion,
            [name for name, _replacement in missing_text_symbols],
        )
        total += int(changed)

    if needs_abscontent_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for templates with external abstract renderer",
            r"\providecommand{\theabstract}{}",
            r"\providecommand{\abscontent}{\par\noindent{\bfseries Abstract}\par\theabstract\par}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["abscontent"])
        total += int(changed)

    if needs_href_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for missing hyperref package",
            r"\providecommand{\href}[2]{#2}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["href"])
        total += int(changed)

    if needs_natbib_cite_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for missing natbib citation commands",
            r"\providecommand{\citep}[2][]{\cite{#2}}",
            r"\providecommand{\citet}[2][]{\cite{#2}}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["citep", "citet"])
        total += int(changed)

    if needs_mathbb_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for missing AMS blackboard bold",
            r"\providecommand{\mathbb}[1]{\mathbf{#1}}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["mathbb"])
        total += int(changed)

    if needs_appendices_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for missing appendices environment",
            r"\newenvironment{appendices}{\appendix}{}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["appendices"])
        total += int(changed)

    if needs_booktabs_fallback:
        source, cmidrule_count = re.subn(
            r"\\cmidrule(?:\([^)]*\))?\{[^{}]+\}", r"\\hline", source
        )
        total += cmidrule_count
        insertion = "\n".join([
            r"% paper-trans fallback for missing booktabs package",
            r"\providecommand{\toprule}{\hline}",
            r"\providecommand{\midrule}{\hline}",
            r"\providecommand{\bottomrule}{\hline}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["toprule", "midrule", "bottomrule"])
        total += int(changed)

    if needs_multirow_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for missing multirow package",
            r"\providecommand{\multirow}[4][]{#4}",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["multirow"])
        total += int(changed)

    if needs_bbding_symbol_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for unavailable bbding symbols",
            r"\providecommand{\CheckmarkBold}{\ensuremath{\ifcsname checkmark\endcsname\checkmark\else\surd\fi}}",
            r"\providecommand{\XSolidBrush}{\ensuremath{\times}}",
        ])
        source, changed = insert_latex_preamble_snippet(
            source,
            insertion,
            ["CheckmarkBold", "XSolidBrush"],
        )
        total += int(changed)

    if needs_cjk_environment_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for legacy CJK environments under XeLaTeX",
            r"\ifcsname CJK\endcsname\else\expandafter\def\csname CJK\endcsname#1#2{}\fi",
            r"\ifcsname endCJK\endcsname\else\expandafter\def\csname endCJK\endcsname{}\fi",
            r"\ifcsname CJK*\endcsname\else\expandafter\def\csname CJK*\endcsname#1#2{}\fi",
            r"\ifcsname endCJK*\endcsname\else\expandafter\def\csname endCJK*\endcsname{}\fi",
            r"\ifcsname CJKfamily\endcsname\else\def\CJKfamily#1{}\fi",
        ])
        source, changed = insert_latex_preamble_snippet(source, insertion, ["CJK"])
        total += int(changed)

    if needs_aaai_affiliations_fallback:
        insertion = "\n".join([
            r"% paper-trans fallback for AAAI XeLaTeX affiliation branch",
            r"\makeatletter",
            r"\providecommand{\aaai@affiliations}{}",
            r"\makeatother",
        ])
        source, changed = insert_latex_preamble_snippet(
            source,
            insertion,
            ["aaai@affiliations", "affiliations"],
        )
        total += int(changed)

    return source, total


def repair_missing_math_aliases(text: str) -> Tuple[str, int]:
    """Repair a common translation typo where ``\\Imat`` becomes ``\\I``.

    A few papers define a named identity-matrix macro (usually ``\\Imat``)
    but the translated prose drops the ``mat`` suffix.  Only apply this
    conservative replacement when the target macro is actually defined and
    ``\\I`` is not, so unrelated one-letter commands are left untouched.
    """
    source = text or ""
    if _latex_command_defined(source, "I") or not _latex_command_defined(source, "Imat"):
        return source, 0
    fixed, count = re.subn(r"\\I(?![A-Za-z@])", r"\\Imat", source)
    return fixed, count


def reset_acm_baselinestretch_before_end_document(text: str) -> Tuple[str, int]:
    """Reset acmart/CIDR baselinestretch guard before final class validation."""
    source = text or ""
    if "paper-trans reset ACM baselinestretch guard" in source:
        return source, 0
    if not re.search(r"\\documentclass(?:\[[^\]]*\])?\{(?:cidr-2025|acmart)\}", source):
        return source, 0
    end_marker = r"\end{document}"
    pos = source.rfind(end_marker)
    if pos < 0:
        return source, 0
    snippet = (
        r"% paper-trans reset ACM baselinestretch guard" "\n"
        r"\makeatletter" "\n"
        r"\@ifundefined{ACM@origbaselinestretch}{}{\let\baselinestretch\ACM@origbaselinestretch}" "\n"
        r"\makeatother"
    )
    return source[:pos] + snippet + "\n" + source[pos:], 1


ZERO_ARG_COMMAND_DEF_RE = re.compile(
    r"\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand)\*?\s*"
    r"(?:\{\\([A-Za-z@]+)\}|\\([A-Za-z@]+))"
    r"(?:\[(\d+)\])?"
)

CJK_COMMAND_FOLLOW_RE = (
    r"[\u3400-\u4dbf\u4e00-\u9fff"
    r"\uff0c\u3002\uff01\uff1f\uff1b\uff1a\u3001"
    r"\uff08\uff09\u300a\u300b\u3010\u3011\u201c\u201d\u2018\u2019]"
)

CJK_CHAR_CLASS = CJK_COMMAND_FOLLOW_RE

CJK_INTER_CHAR_SPACE_RE = re.compile(
    r"(" + CJK_CHAR_CLASS + r") +(?=" + CJK_CHAR_CLASS + r")"
)

# Built-in commands in this allow-list consume no mandatory text argument.
# Keep the list deliberately narrow: this repair handles translation glue, not
# arbitrary undefined control sequences.
ZERO_ARG_LAYOUT_COMMANDS = (
    "cleardoublepage",
    "clearpage",
    "noindent",
    "small",
    "footnotesize",
    "scriptsize",
    "tiny",
    "normalsize",
    "large",
    "Large",
    "LARGE",
    "huge",
    "Huge",
    "centering",
    "raggedright",
    "smallskip",
    "medskip",
    "bigskip",
    "newline",
    "newpage",
    "hfill",
    "vfill",
    "ldots",
    "cdots",
    "slash",
    "dag",
    "ddag",
    "par",
)


def separate_builtin_layout_ascii_glue(
    text: str,
    definition_text: str = "",
) -> Tuple[str, int]:
    r"""Split built-in layout commands glued to Titlecase prose.

    For example, an LLM can turn ``\par From (A)-(C)`` into
    ``\parFrom (A)-(C)``, which TeX parses as the undefined command
    ``\parFrom``.  Only a small built-in zero-argument allow-list and a
    Titlecase ASCII word followed by prose punctuation/whitespace are accepted.
    An explicitly defined combined command always wins.
    """
    source = text or ""
    definition_source = source + "\n" + (definition_text or "")
    explicitly_defined = {
        (match.group(1) or match.group(2))
        for match in ZERO_ARG_COMMAND_DEF_RE.finditer(definition_source)
        if match.group(1) or match.group(2)
    }
    for match in re.finditer(
        r"\\(?:def|gdef|edef|xdef)\s*\\([A-Za-z@]+)\b"
        r"|\\let\s*\\([A-Za-z@]+)\b",
        definition_source,
    ):
        name = match.group(1) or match.group(2)
        if name:
            explicitly_defined.add(name)

    command_pattern = "|".join(
        re.escape(name)
        for name in sorted(ZERO_ARG_LAYOUT_COMMANDS, key=len, reverse=True)
    )
    glued_re = re.compile(
        r"\\(?P<layout>" + command_pattern + r")"
        r"(?P<word>[A-Z][a-z]{1,40})"
        r"(?=$|[\\\s()\[\],.;:!?，。；：！？\u3400-\u4dbf\u4e00-\u9fff])"
    )
    glued_cjk_re = re.compile(
        r"\\(?P<layout>" + command_pattern + r")"
        r"(?P<cjk>[\u3400-\u4dbf\u4e00-\u9fff])"
    )
    verbatim_envs = set(BASE_VERBATIM_RESTORE_ENVS)
    env_stack = []
    total = 0
    output = []

    def replace(match) -> str:
        nonlocal total
        combined = match.group("layout") + match.group("word")
        if combined in explicitly_defined:
            return match.group(0)
        total += 1
        return "\\" + match.group("layout") + " " + match.group("word")

    def replace_cjk(match) -> str:
        nonlocal total
        combined = match.group("layout") + match.group("cjk")
        if combined in explicitly_defined:
            return match.group(0)
        total += 1
        return "\\" + match.group("layout") + " " + match.group("cjk")

    for line in source.splitlines(keepends=True):
        begins = re.findall(r"\\begin\{([^{}]+)\}", line)
        protected = bool(env_stack) or any(env in verbatim_envs for env in begins)
        if protected:
            output.append(line)
        else:
            comment_at = len(line)
            for index, char in enumerate(line):
                if char != "%":
                    continue
                backslashes = 0
                cursor = index - 1
                while cursor >= 0 and line[cursor] == "\\":
                    backslashes += 1
                    cursor -= 1
                if backslashes % 2 == 0:
                    comment_at = index
                    break
            body = glued_re.sub(replace, line[:comment_at])
            body = glued_cjk_re.sub(replace_cjk, body)
            output.append(body + line[comment_at:])

        for env in begins:
            if env in verbatim_envs:
                env_stack.append(env)
        for env in re.findall(r"\\end\{([^{}]+)\}", line):
            if env not in verbatim_envs:
                continue
            if env in env_stack:
                pos = len(env_stack) - 1 - env_stack[::-1].index(env)
                del env_stack[pos:]

    return "".join(output), total


COMMON_TEXT_COMMAND_TYPO_RE = re.compile(
    r"\\tex(?P<suffix>bf|it|rm|sf|sl|up|tt|md|normal)\b(?=\s*\{)"
)
MALFORMED_PROOF_HEADING_RE = re.compile(
    r"(\\begin\{proof\}\s*\[\s*)\\proof\b",
    re.IGNORECASE,
)


def repair_common_text_command_typos(
    text: str,
    defined_commands: Iterable[str] = (),
) -> Tuple[str, int]:
    r"""Repair ``\texbf``-style omissions without touching defined macros."""
    defined = {str(name) for name in defined_commands}
    total = 0

    def replace(match) -> str:
        nonlocal total
        full_name = "tex" + match.group("suffix")
        if full_name in defined:
            return match.group(0)
        total += 1
        return r"\text" + match.group("suffix")

    result = COMMON_TEXT_COMMAND_TYPO_RE.sub(replace, text or "")
    # A splitter may detach a command suffix and the model then adds an
    # escape to it. Only rejoin a line-leading invocation when the complete
    # custom macro is defined and the detached suffix is not locally defined.
    def rejoin(match):
        nonlocal total
        prefix, suffix = match.group(2), match.group(3)
        if prefix + suffix not in defined or suffix in defined:
            return match.group(0)
        total += 1
        return match.group(1) + "\\" + prefix + suffix

    result = re.sub(
        r"(?m)^([ \t]*)\\([A-Za-z@]+)\\([A-Za-z@]+)(?=\{)",
        rejoin,
        result,
    )
    # A stray escape before the literal abbreviation creates an undefined
    # command, not a macro invocation. Preserve an explicitly owned \e.
    if "e" not in defined:
        result, count = re.subn(r"(?<!\\)\\e\.g\.(?=\\?\s|[，,）)]|$)", "e.g.", result)
        total += count
    return result, total


def repair_malformed_proof_headings(text: str) -> Tuple[str, int]:
    r"""Turn a translated ``\proof`` heading token back into plain text."""
    return MALFORMED_PROOF_HEADING_RE.subn(r"\1Proof", text or "")


def separate_custom_macro_cjk_glue(text: str, definitions: str = "") -> Tuple[str, int]:
    r"""Separate no-argument custom macros from glued CJK text/punctuation.

    Translated TeX commonly turns ``\name\ 中文`` into ``\name\中文`` or
    ``\name中文``. XeLaTeX can parse the glued part as an undefined command.
    Terminate known zero-argument custom macros with whitespace directly.
    """
    macro_names = set(re.findall(
        r"\\(?:[gex]?def)\s*\\([A-Za-z@]+)\s*(?=\{)",
        definitions + "\n" + (text or ""),
    ))
    for match in ZERO_ARG_COMMAND_DEF_RE.finditer(definitions):
        if match.group(3) in (None, "0"):
            macro_names.add(match.group(1) or match.group(2))
    definition_spans = []
    for m in ZERO_ARG_COMMAND_DEF_RE.finditer(text or ""):
        arg_count = m.group(3)
        if arg_count not in (None, "0"):
            continue
        name = m.group(1) or m.group(2)
        if not name:
            continue
        macro_names.add(name)
        definition_spans.append((m.start(), m.end()))

    if not macro_names:
        return text, 0

    def in_definition(pos: int) -> bool:
        return any(start <= pos < end for start, end in definition_spans)

    names_pat = "|".join(re.escape(n) for n in sorted(macro_names, key=len, reverse=True))
    slash_cjk_re = re.compile(r"\\(" + names_pat + r")\\(?=" + CJK_COMMAND_FOLLOW_RE + r")")
    glued_re = re.compile(r"\\(" + names_pat + r")(?![A-Za-z@{])(?=" + CJK_COMMAND_FOLLOW_RE + r"|[A-Za-z])")

    total = 0

    def replace(m) -> str:
        nonlocal total
        if in_definition(m.start()):
            return m.group(0)
        total += 1
        return "\\" + m.group(1) + " "

    new_text = slash_cjk_re.sub(replace, text)
    new_text = glued_re.sub(replace, new_text)

    new_text, stripped = strip_redundant_macro_empty_groups(new_text, macro_names)
    total += stripped
    return new_text, total


def repair_duplicated_macro_initials(text: str) -> Tuple[str, int]:
    r"""Repair undefined ``\nname`` when the defined zero-arg macro is ``\name``."""
    source = text or ""
    macro_names = {
        (match.group(1) or match.group(2))
        for match in ZERO_ARG_COMMAND_DEF_RE.finditer(source)
        if match.group(3) in (None, "0") and (match.group(1) or match.group(2))
    }
    total = 0
    for name in sorted(macro_names, key=len, reverse=True):
        duplicated = name[0] + name
        if duplicated in macro_names:
            continue
        source, count = re.subn(
            r"\\" + re.escape(duplicated) + r"(?![A-Za-z@])",
            r"\\" + name,
            source,
        )
        total += count
    return source, total


def strip_redundant_macro_empty_groups(text: str, macro_names: Set[str]) -> Tuple[str, int]:
    """Remove an empty group while retaining a TeX command terminator.

    The empty group may be the only delimiter between a zero-argument macro
    and CJK text.  Removing it without adding a replacement delimiter turns
    ``\\name{}中文`` back into the invalid control word ``\\name中文``.
    """
    if not macro_names:
        return text, 0
    names_pat = "|".join(re.escape(n) for n in sorted(macro_names, key=len, reverse=True))
    pattern = re.compile(
        r"\\(" + names_pat + r")\{\}(?=\s*"
        + CJK_CHAR_CLASS
        + r"|[，。！？；：、])"
    )

    def replace(match: re.Match[str]) -> str:
        # Keep an existing whitespace delimiter; otherwise insert one.  The
        # latter is required because CJK letters have TeX's command-letter
        # catcode and would otherwise be absorbed into the control sequence.
        delimiter = "" if match.end() < len(match.string) and match.string[match.end()].isspace() else " "
        return "\\" + match.group(1) + delimiter

    return pattern.subn(replace, text or "")


def collapse_spaced_cjk_characters(text: str) -> Tuple[str, int]:
    """Remove GPT-injected spaces between consecutive CJK characters/punctuation."""
    return CJK_INTER_CHAR_SPACE_RE.subn(r"\1", text or "")


def replace_bare_citation_commands(text: str) -> Tuple[str, int]:
    r"""Replace citations whose argument was deleted by translation.

    A fragment such as ``如\cite中所述`` is parsed as the undefined command
    ``\cite中`` by XeLaTeX.  The citation key is already gone, so the safest
    deterministic fallback is readable prose instead of inventing a key.
    Proper ``\cite{key}`` and optional-argument forms are left untouched.
    """
    pattern = re.compile(r"\\cite(?=" + CJK_COMMAND_FOLLOW_RE + r")")
    return pattern.subn("文献", text or "")


def separate_declaration_command_cjk_glue(text: str) -> Tuple[str, int]:
    r"""Terminate no-argument declarations before translated CJK prose.

    ``\\xspace`` is frequently appended to a project macro; when translation
    glues Chinese text to it, XeTeX reads one undefined control sequence such
    as ``\\xspace与``.  It has no mandatory argument, just like the legacy
    font declarations handled here.
    """
    commands = ("xspace", "em", "bf", "it", "rm", "sf", "tt")
    pattern = re.compile(r"\\(" + "|".join(commands) + r")(?=" + CJK_COMMAND_FOLLOW_RE + r")")
    return pattern.subn(lambda m: "\\" + m.group(1) + " ", text or "")


def remove_spurious_cjk_command_escapes(text: str) -> Tuple[str, int]:
    r"""Remove stray command escapes before CJK text or punctuation."""
    pattern = re.compile(r"\\+(?=" + CJK_COMMAND_FOLLOW_RE + r")")
    total = 0
    def repair(match):
        nonlocal total
        value = match.group()
        if len(value) % 2:
            total += 1
            return value[:-1]
        return value  # An even run contains valid TeX row/line breaks.
    return pattern.sub(repair, text or ""), total


def demote_cleveref_commands(text: str) -> Tuple[str, int]:
    r"""Use core LaTeX references when a template's cleveref setup is fragile."""
    pattern = re.compile(r"\\(?:c|C)ref(?:\s*\[[^\]]*\])?(?=\s*\{)")
    return pattern.subn(r"\\ref", text or "")


def split_multilabel_references(text: str) -> Tuple[str, int]:
    """Repair reference arguments using declared labels as the authority."""
    source = text or ""
    defined_labels = {
        match.group(1).strip()
        for match in re.finditer(r"\\label\{([^{}\n]+)\}", source)
        if match.group(1).strip()
    }
    pattern = re.compile(
        r"\\(?P<command>ref|eqref|autoref)\{(?P<labels>[^{}\n]*,[^{}\n]*)\}"
    )
    total = 0
    # Translation can move a reference's closing brace after a paragraph.
    # Only a unique declared label followed by CJK punctuation proves where
    # the argument ends; retain all following prose and nested commands.
    edits = []
    covered_until = -1
    for match in re.finditer(r"\\(?:ref|eqref|autoref)\s*\{", source):
        if match.start() < covered_until:
            continue
        end = _find_matching_brace(source, match.end() - 1)
        if end < 0:
            continue
        argument = source[match.end():end]
        candidates = [label for label in defined_labels
                      if argument.startswith(label) and
                      re.match(r"[），、。；：]", argument[len(label):])]
        if argument in defined_labels or len(candidates) != 1:
            continue
        label = candidates[0]
        edits.append((match.end(), end + 1, label + "}" + argument[len(label):]))
        covered_until = end + 1
    for start, end, replacement in reversed(edits):
        source = source[:start] + replacement + source[end:]
    total += len(edits)

    def replace(match) -> str:
        nonlocal total
        combined = match.group("labels").strip()
        labels = [item.strip() for item in match.group("labels").split(",")]
        if (
            len(labels) < 2
            or any(not item for item in labels)
            or combined in defined_labels
            or any(item not in defined_labels for item in labels)
        ):
            return match.group(0)
        total += 1
        command = match.group("command")
        return ", ".join(f"\\{command}{{{label}}}" for label in labels)

    return pattern.sub(replace, source), total


def disable_microtype_package_loads(text: str) -> Tuple[str, int]:
    r"""Disable local microtype loads and dependent commands without breaking hooks."""
    source = text or ""
    marker = "% paper-trans: local microtype load disabled for XeLaTeX"
    total = 0
    source, repaired = re.subn(
        r"\\AtEndOfClass\{% paper-trans: local microtype load disabled for XeLaTeX\}",
        marker,
        source,
    )
    total += repaired
    for pattern in (
        re.compile(r"\\AtEndOfClass\{\s*\\RequirePackage(?:\[[^\]]*\])?\{microtype\}\s*\}"),
        re.compile(r"\\(?:RequirePackage|usepackage)(?:\[[^\]]*\])?\{microtype\}"),
    ):
        source, count = pattern.subn(marker, source)
        total += count
    # A class may invoke microtype commands outside the package-load hook. Replacing
    # only the invocation (rather than commenting its full line) preserves any
    # surrounding AtBeginDocument/AtEndOfClass braces.
    command_patterns = (
        re.compile(r"\\SetTracking\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}\s*\{[^{}]*\}"),
        re.compile(r"\\DisableLigatures\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}"),
        re.compile(r"\\(?:UseMicrotypeSet|microtypesetup)\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}"),
    )
    for pattern in command_patterns:
        source, count = pattern.subn(r"\\relax", source)
        total += count
    if r"\textls" in source and not _latex_command_defined(source, "textls"):
        source, changed = insert_latex_preamble_snippet(
            source,
            r"% paper-trans fallback after disabling microtype"
            "\n"
            r"\providecommand{\textls}[2][]{#2}",
            ("textls",),
        )
        total += int(changed)
    return source, total


def relocate_packages_from_documentclass_options(text: str) -> Tuple[str, int]:
    r"""Move ``\usepackage`` lines accidentally inserted inside class options."""
    pattern = re.compile(
        r"(?P<head>\\documentclass\[)(?P<options>.*?)(?P<tail>\]\{[^{}]+\})",
        re.DOTALL,
    )
    total = 0

    def replace(match) -> str:
        nonlocal total
        options = match.group("options")
        packages = re.findall(r"(?m)^\s*(\\usepackage(?:\[[^\]]*\])?\{[^{}]+\})\s*$", options)
        if not packages:
            return match.group(0)
        cleaned = re.sub(r"(?m)^\s*\\usepackage(?:\[[^\]]*\])?\{[^{}]+\}\s*\n?", "", options)
        total += len(packages)
        return match.group("head") + cleaned + match.group("tail") + "\n" + "\n".join(packages)

    return pattern.sub(replace, text or "", count=1), total


def remove_pdftex_graphics_driver(text: str) -> Tuple[str, int]:
    """Remove an explicit pdfTeX graphicx driver from an XeLaTeX document."""
    pattern = re.compile(
        r"\\(?P<command>usepackage|RequirePackage)"
        r"\[(?P<options>[^\]]*)\]\{graphicx\}"
    )

    total = 0

    def replace(match) -> str:
        nonlocal total
        raw_options = [option.strip() for option in match.group("options").split(",")]
        if not any(option.lower() == "pdftex" for option in raw_options):
            return match.group(0)
        options = [
            option
            for option in raw_options
            if option.strip() and option.strip().lower() != "pdftex"
        ]
        option_text = "[" + ",".join(options) + "]" if options else ""
        total += 1
        return "\\" + match.group("command") + option_text + "{graphicx}"

    return pattern.sub(replace, text or ""), total


def fallback_sourcesans3_family(text: str) -> Tuple[str, int]:
    """Use the SourceSansPro family shipped by the slim TeX image."""
    return re.subn(r"\{SourceSans3\}", "{SourceSansPro}", text or "")


PDFTEX_PRIMITIVE_NAMES = (
    "pdfoutput",
    "pdfgentounicode",
    "pdfinfoomitdate",
    "pdftrailerid",
    "pdfsuppressptexinfo",
    "pdfminorversion",
    "pdfcompresslevel",
    "pdfobjcompresslevel",
    "pdfpagewidth",
    "pdfpageheight",
    "pdfhorigin",
    "pdfvorigin",
    "pdfmapfile",
    "pdfmapline",
    "pdfinfo",
    "pdfcatalog",
    "pdfobj",
    "pdfximage",
    "pdfrefximage",
    "pdfannot",
    "pdfsavepos",
    "pdfliteral",
    "pdfpageattr",
    "pdfinclusioncopyfonts",
)

PDFTEX_PRIMITIVE_LINE_RE = re.compile(
    r"(?m)^(?P<indent>[ \t]*)(?P<body>\\(?P<name>"
    + "|".join(re.escape(name) for name in PDFTEX_PRIMITIVE_NAMES)
    + r")\b[^\n]*)$"
)


def guard_pdftex_primitive_lines(text: str) -> Tuple[str, int]:
    """Wrap pdfTeX-only primitive lines so XeLaTeX/LuaLaTeX can skip them."""
    total = 0
    value = text or ""
    names_pattern = "|".join(
        re.escape(name) for name in PDFTEX_PRIMITIVE_NAMES
    )

    # Repair the first-generation multiline guard, which placed ``\fi``
    # immediately after the opening brace and left the payload unguarded.
    malformed_re = re.compile(
        r"(?ms)^(?P<indent>[ \t]*)\\ifdefined\\(?P<name>"
        + names_pattern
        + r")\\(?P=name)\{\s*\\fi(?P<body>.*?)^(?P=indent)\}[ \t]*$"
    )

    def repair_malformed(match) -> str:
        nonlocal total
        total += 1
        return (
            match.group("indent")
            + "\\ifdefined\\"
            + match.group("name")
            + "\\"
            + match.group("name")
            + "{"
            + match.group("body")
            + match.group("indent")
            + "}\\fi"
        )

    value = malformed_re.sub(repair_malformed, value)

    # A primitive such as ``\pdfinfo{`` commonly spans several lines.  Guard
    # the whole balanced command; wrapping only its first line leaves the
    # payload outside the conditional and causes "Missing \begin{document}".
    braced_re = re.compile(
        r"(?m)^(?P<indent>[ \t]*)\\(?P<name>"
        + names_pattern
        + r")\b[^\n{]*\{"
    )
    replacements = []
    for match in braced_re.finditer(value):
        line_start = value.rfind("\n", 0, match.start()) + 1
        if "\\ifdefined\\" + match.group("name") in value[line_start:match.start()]:
            continue
        open_index = value.find("{", match.start(), match.end())
        depth = 0
        close_index = -1
        for index in range(open_index, len(value)):
            char = value[index]
            if char == "{" and (index == 0 or value[index - 1] != "\\"):
                depth += 1
            elif char == "}" and (index == 0 or value[index - 1] != "\\"):
                depth -= 1
                if depth == 0:
                    close_index = index + 1
                    break
        if close_index < 0:
            continue
        command_start = match.start() + len(match.group("indent"))
        guarded = (
            match.group("indent")
            + "\\ifdefined\\"
            + match.group("name")
            + value[command_start:close_index]
            + "\\fi"
        )
        replacements.append((match.start(), close_index, guarded))

    for start, end, guarded in reversed(replacements):
        value = value[:start] + guarded + value[end:]
        total += 1

    def replace(m) -> str:
        nonlocal total
        line = m.group(0)
        name = m.group("name")
        if "\\ifdefined\\" + name in line:
            return line
        total += 1
        return (
            m.group("indent")
            + "\\ifdefined\\"
            + name
            + m.group("body")
            + "\\fi"
        )

    new_text = PDFTEX_PRIMITIVE_LINE_RE.sub(replace, value)
    return new_text, total


def unique_label_replacement(
    label: str,
    labels: Iterable[str],
    original_refs: Iterable[str] = (),
) -> Optional[str]:
    """Infer one conservative replacement for an undefined translated ref."""
    if "," in label:
        return None
    targets = sorted(set(labels))
    if "/" in label:
        colon_variant = label.replace("/", ":")
        if colon_variant in targets:
            return colon_variant

    candidates = [
        target for target in targets
        if target.startswith(label + "_") or target.startswith(label + "-")
    ]
    if len(candidates) == 1:
        return candidates[0]

    # Pure edit-distance guesses can silently redirect a genuinely missing ref
    # to the wrong figure/table.  Only consider fuzzy candidates that are
    # independently present as refs in the untranslated merge.tex.
    original_targets = set(original_refs)
    if not original_targets:
        return None

    namespace = label.split(":", 1)[0] if ":" in label else ""
    if not namespace:
        return None
    comparable = [
        target for target in targets
        if target.startswith(namespace + ":") and target in original_targets
    ]
    scored = sorted(
        (
            difflib.SequenceMatcher(None, label, target).ratio(),
            target,
        )
        for target in comparable
    )
    if not scored:
        return None
    best_score, best = scored[-1]
    runner_up = scored[-2][0] if len(scored) > 1 else 0.0
    if best_score >= 0.78 and best_score - runner_up >= 0.08:
        return best
    return None


CAPTION_MARKER = r"\caption{"
STRUCTURAL_CMD_IN_CAPTION_RE = re.compile(
    r"\\(section|subsection|subsubsection|paragraph|subparagraph)\*?(\s*)\{"
)


def _find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    for idx in range(open_idx, len(text)):
        ch = text[idx]
        if ch == "{" and (idx == 0 or text[idx - 1] != "\\"):
            depth += 1
        elif ch == "}" and (idx == 0 or text[idx - 1] != "\\"):
            depth -= 1
            if depth == 0:
                return idx
    return -1


def demote_structural_commands_in_captions(text: str) -> Tuple[str, int]:
    """Replace ``\\section``-class commands inside ``\\caption{...}`` with ``\\textbf``."""
    if not text:
        return text, 0

    count = 0
    result: List[str] = []
    i = 0
    while i < len(text):
        start = text.find(CAPTION_MARKER, i)
        if start < 0:
            result.append(text[i:])
            break
        result.append(text[i:start])
        open_idx = start + len(r"\caption")
        close_idx = _find_matching_brace(text, open_idx)
        if close_idx < 0:
            result.append(text[start:])
            break
        body = text[open_idx + 1:close_idx]
        new_body = body
        while True:
            m = STRUCTURAL_CMD_IN_CAPTION_RE.search(new_body)
            if not m:
                break
            arg_open = m.end() - 1
            arg_close = _find_matching_brace(new_body, arg_open)
            if arg_close < 0:
                break
            arg_content = new_body[arg_open + 1:arg_close]
            replacement = "\\textbf{" + arg_content + "}"
            new_body = new_body[:m.start()] + replacement + new_body[arg_close + 1:]
            count += 1
        result.append(CAPTION_MARKER + new_body + "}")
        i = close_idx + 1
    return "".join(result), count


INLINE_VERB_DELIMITER_CANDIDATES = ("@", "~", "/", ";", ":", "+", "=")
INLINE_VERB_COMMAND_RE = re.compile(r"\\verb\*?")


def _is_valid_inline_verb_delimiter(delim: str) -> bool:
    return bool(delim) and not delim.isspace() and not delim.isalnum() and delim != "\\"


def _choose_inline_verb_delimiter(content: str, current: str) -> Optional[str]:
    for delim in INLINE_VERB_DELIMITER_CANDIDATES:
        if delim != current and delim not in content:
            return delim
    return None


def _looks_like_broken_inline_verb(content: str, original_delim: str) -> bool:
    if original_delim not in content:
        return False
    if "\\verb" in content:
        return False
    code_like = bool(
        re.search(r"\\[?.!$]", content)
        or re.search(r"\br[\"']", content)
        or any(token in content for token in ("(?", "[", "]", "^", "*", "+"))
    )
    # The common failure shape is a regex/code literal whose original delimiter
    # appears inside the literal, making later escaped punctuation look like
    # normal LaTeX control sequences after the premature close.
    return code_like


def repair_inline_verb_delimiter_collisions(text: str) -> Tuple[str, int]:
    r"""Re-delimit inline ``\verb`` commands whose content contains the delimiter.

    GPT can preserve a regex as ``\verb|...|`` while the regex itself contains
    ``|``. TeX closes the verb at the first inner delimiter, and escaped
    punctuation such as ``\?`` or ``\!`` then becomes an undefined command. This
    repair only rewrites suspicious single-line inline verb commands and leaves
    ordinary ``\verb|foo|`` or multiple independent verb commands untouched.
    """
    if not text:
        return text, 0

    total = 0
    fixed_lines: List[str] = []

    for line in text.splitlines(keepends=True):
        newline = ""
        body = line
        if body.endswith("\n"):
            newline = "\n"
            body = body[:-1]

        result = []
        pos = 0
        changed = False
        while pos < len(body):
            m = INLINE_VERB_COMMAND_RE.search(body, pos)
            if not m:
                result.append(body[pos:])
                break

            delim_idx = m.end()
            if delim_idx >= len(body):
                result.append(body[pos:])
                break

            delim = body[delim_idx]
            if not _is_valid_inline_verb_delimiter(delim):
                result.append(body[pos:delim_idx + 1])
                pos = delim_idx + 1
                continue

            rest = body[delim_idx + 1:]
            delim_positions = [dm.start() for dm in re.finditer(re.escape(delim), rest)]
            if len(delim_positions) < 2:
                result.append(body[pos:delim_idx + 1 + (delim_positions[0] + 1 if delim_positions else 0)])
                pos = delim_idx + 1 + (delim_positions[0] + 1 if delim_positions else 0)
                continue

            last_delim = delim_positions[-1]
            content = rest[:last_delim]
            new_delim = _choose_inline_verb_delimiter(content, delim)
            if new_delim and _looks_like_broken_inline_verb(content, delim):
                result.append(body[pos:m.start()])
                result.append(body[m.start():delim_idx])
                result.append(new_delim + content + new_delim)
                pos = delim_idx + 1 + last_delim + 1
                total += 1
                changed = True
            else:
                first_delim = delim_positions[0]
                result.append(body[pos:delim_idx + 1 + first_delim + 1])
                pos = delim_idx + 1 + first_delim + 1

        fixed_lines.append(("".join(result) if changed else body) + newline)

    return "".join(fixed_lines), total
