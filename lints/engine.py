#!/usr/bin/env python3
"""The beautiful-desktop-gpui policy engine: a stdlib-only scanner over Rust
sources that enforces the GPUI rules clippy cannot see
(PLAYBOOK_DESKTOP_GPUI.md).

Each rule restates one playbook requirement, carries the section it comes
from, and is exercised by fixtures under lints/fixtures/<rule>/:

    lints/fixtures/<rule>/failing   must fire the rule (a finding with its id)
    lints/fixtures/<rule>/passing   must be silent for the rule

`python3 lints/engine.py --selftest` runs the matrix and prints the
rule-by-rule table; it exits non-zero when an expected rule does not fire.
The same scanner backs scripts/check-examples.py, which validates the Rust
example blocks in the docs. Every rule maps 1:1 to a section of
PLAYBOOK_DESKTOP_GPUI.md.

The rules are text heuristics over Rust source, not a type checker. They
fire on the pattern the playbook forbids and stay quiet on the pattern it
prescribes; they do not prove the surrounding code is correct. The limits
are documented in lints/README.md.

Stdlib only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ENGINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_DIR.parent


@dataclass(frozen=True)
class Finding:
    rule: str          # the rule id this finding belongs to
    message: str       # what failed
    path: str          # the file the finding came from
    line: int          # 1-based line, 1 when not tied to a line


@dataclass
class Rule:
    """One playbook requirement the engine enforces."""

    id: str                      # stable rule id, e.g. "entity-lease-misuse"
    section: str                 # the playbook section it restates
    summary: str                 # one line for the rule table


RULES = [
    Rule(
        id="foreground-thread-blocking",
        section="DESKTOP_GPUI §4.2",
        summary="blocking work runs in a background task, not on the foreground thread",
    ),
    Rule(
        id="entity-lease-misuse",
        section="DESKTOP_GPUI §4.1, §21",
        summary="a background task holds a WeakEntity, and an entity is never mutated re-entrantly",
    ),
    Rule(
        id="blocking-io-in-ui-thread",
        section="DESKTOP_GPUI §4.1, §21",
        summary="render() reads precomputed state; it performs no I/O and no SQL",
    ),
    Rule(
        id="unsafe-gpu-resource-leak",
        section="DESKTOP_GPUI §13.2, §15.2",
        summary="unsafe code is confined to platform/ with a SAFETY invariant, and GPU handles are dropped",
    ),
    Rule(
        id="secrets-outside-keychain",
        section="DESKTOP_GPUI §9.2, §13.1",
        summary="tokens live in the OS keyring; they are never written to disk or logged",
    ),
    Rule(
        id="unsigned-update-manifest",
        section="DESKTOP_GPUI §16.2, Appendix E",
        summary="an update is applied only after signature, digest and version checks",
    ),
    Rule(
        id="deep-link-validation",
        section="DESKTOP_GPUI §8.2, Appendix C",
        summary="a deep link is checked against a scheme allowlist and an id format",
    ),
    Rule(
        id="single-instance-enforcement",
        section="DESKTOP_GPUI §8.2, §11.2",
        summary="a second launch forwards its arguments to the running instance and exits",
    ),
    Rule(
        id="platform-adapter-leak",
        section="DESKTOP_GPUI §1.2, §12",
        summary="OS-specific mechanics live in a platform adapter, not in a core module",
    ),
    Rule(
        id="no-panic-production",
        section="DESKTOP_GPUI §13.2, §21",
        summary="no unwrap(), expect(), panic! or unreachable! in production paths",
    ),
    Rule(
        id="layer-boundary",
        section="DESKTOP_GPUI §5.1, §5.2",
        summary="the domain stays pure and the view layer never bypasses the use cases",
    ),
    Rule(
        id="ui-status-complete",
        section="DESKTOP_GPUI §5.3, Appendix B",
        summary="the UiStatus set covers every state the view has to render",
    ),
]

RULE_BY_ID: Dict[str, Rule] = {rule.id: rule for rule in RULES}

RUST_SUFFIXES = (".rs",)

# The GPUI states a ViewModel has to be able to render (PLAYBOOK_DESKTOP_GPUI.md §5.3).
REQUIRED_UI_STATUS = (
    "Loading",
    "Ready",
    "Empty",
    "Forbidden",
    "NotFound",
    "Offline",
    "Error",
    "PolicyBlocked",
)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def _line_of(text: str, index: int) -> int:
    return text[:index].count("\n") + 1


def _raw_string_at(text: str, index: int) -> bool:
    """True when a raw string literal starts at `index` (r"..." or r#"..."#)."""
    if index and (text[index - 1].isalnum() or text[index - 1] == "_"):
        return False
    cursor = index + 1
    while cursor < len(text) and text[cursor] == "#":
        cursor += 1
    return cursor < len(text) and text[cursor] == '"'


def _skip_raw_string(text: str, index: int) -> int:
    """Return the offset just past the raw string literal starting at `index`."""
    cursor = index + 1
    hashes = 0
    while cursor < len(text) and text[cursor] == "#":
        hashes += 1
        cursor += 1
    cursor += 1  # the opening quote
    closing = '"' + "#" * hashes
    end = text.find(closing, cursor)
    return len(text) if end < 0 else end + len(closing)


def _strip_comments(text: str) -> str:
    """Blank out comments, preserving length and line structure.

    A doc comment that names the rule it violates must not satisfy the check
    it describes, and a comment that quotes a forbidden pattern must not trip
    it either. Comment characters become spaces, so an offset into the result
    is also an offset into the original. Rust block comments nest, so their
    depth is tracked. String and char literals are left untouched.
    """
    out = list(text)
    index = 0
    size = len(text)
    while index < size:
        char = text[index]
        if text.startswith("//", index):
            while index < size and text[index] != "\n":
                out[index] = " "
                index += 1
            continue
        if text.startswith("/*", index):
            depth = 0
            while index < size:
                if text.startswith("/*", index):
                    depth += 1
                    out[index] = out[index + 1] = " "
                    index += 2
                    continue
                if text.startswith("*/", index):
                    depth -= 1
                    out[index] = out[index + 1] = " "
                    index += 2
                    if depth == 0:
                        break
                    continue
                if text[index] != "\n":
                    out[index] = " "
                index += 1
            continue
        if char == "r" and _raw_string_at(text, index):
            index = _skip_raw_string(text, index)
            continue
        if char == '"':
            index += 1
            while index < size:
                if text[index] == "\\":
                    index += 2
                    continue
                if text[index] == '"':
                    index += 1
                    break
                index += 1
            continue
        if char == "'":
            end = index + 1
            if end < size and text[end] == "\\":
                end += 1
                while end < size and text[end] != "'":
                    end += 1
            elif end + 1 < size and text[end + 1] == "'":
                end += 1
            else:
                index += 1
                continue
            index = end + 1
            continue
        index += 1
    return "".join(out)


def _block_range(code: str, index: int) -> Optional[Tuple[int, int]]:
    """Return the (start, end) offsets of the `{...}` block that opens after
    `index`, or None when there is no block."""
    start = code.find("{", index)
    if start < 0:
        return None
    depth = 0
    for position in range(start, len(code)):
        if code[position] == "{":
            depth += 1
        elif code[position] == "}":
            depth -= 1
            if depth == 0:
                return (start, position)
    return (start, len(code))


def _window(code: str, start: int, end: int, size: int = 240) -> str:
    return code[start:min(len(code), start + size)]


def _lines_of(text: str) -> List[str]:
    return text.split("\n")


# --------------------------------------------------------------------------
# rules
# --------------------------------------------------------------------------

BLOCKING_CALL = re.compile(
    r"(?:std::)?fs::(?:read_to_string|read|write|remove_file|metadata)\b"
    r"|std::thread::sleep|reqwest::blocking|\.blocking\(\)"
)


def _foreground_thread_blocking(text: str, code: str, rel: str) -> List[Finding]:
    """Blocking work belongs in cx.background_spawn, not on the foreground thread."""
    if "background_spawn" in code or "spawn_blocking" in code:
        return []
    if "impl Render" in code:
        return []  # I/O inside render is the blocking-io-in-ui-thread rule
    match = BLOCKING_CALL.search(code)
    if match is None:
        return []
    return [
        Finding(
            "foreground-thread-blocking",
            "blocking work runs on the foreground thread; dispatch it with "
            "cx.background_spawn and return the result through cx.update",
            rel,
            _line_of(text, match.start()),
        )
    ]


def _entity_lease_misuse(text: str, code: str, rel: str) -> List[Finding]:
    """A long-lived task holds a WeakEntity, and an entity is not mutated re-entrantly."""
    findings: List[Finding] = []
    strong = re.compile(r"(?<!Weak)(?<!weak)Entity\s*<")
    for match in re.finditer(r"background_spawn|cx\.spawn", code):
        start = max(0, match.start() - 240)
        window = code[start: match.end() + 240]
        hit = strong.search(window)
        if hit is None:
            continue
        findings.append(
            Finding(
                "entity-lease-misuse",
                "a strong Entity is captured by a background task; hold a "
                "WeakEntity so the view can be dropped cleanly",
                rel,
                _line_of(text, match.start()),
            )
        )
        break
    for match in re.finditer(r"\w+\.update\s*\(", code):
        span = _block_range(code, match.end())
        if span is None:
            continue
        inner = code[span[0]: span[1]]
        if re.search(r"\w+\.update\s*\(", inner) is None:
            continue
        findings.append(
            Finding(
                "entity-lease-misuse",
                "an entity is mutated re-entrantly inside its own update "
                "closure; GPUI panics on a double borrow",
                rel,
                _line_of(text, match.start()),
            )
        )
        break
    return findings


def _blocking_io_in_ui_thread(text: str, code: str, rel: str) -> List[Finding]:
    """render() must read precomputed state, never the disk, the network or SQL."""
    findings: List[Finding] = []
    for match in re.finditer(r"impl\s+Render\s+for", code):
        span = _block_range(code, match.end())
        if span is None:
            continue
        block = code[span[0]: span[1]]
        hit = re.search(
            r"std::fs::|fs::read|fs::write|reqwest|rusqlite|sqlx::|SELECT\s|INSERT\s",
            block,
        )
        if hit is None:
            continue
        findings.append(
            Finding(
                "blocking-io-in-ui-thread",
                "render() performs I/O or SQL; render only precomputed ViewModel "
                "state and dispatches typed actions",
                rel,
                _line_of(text, span[0] + hit.start()),
            )
        )
        break
    return findings


def _unsafe_gpu_resource_leak(text: str, code: str, rel: str) -> List[Finding]:
    """unsafe is confined to platform/ with a SAFETY invariant; GPU handles are dropped."""
    findings: List[Finding] = []
    lines = _lines_of(text)
    for match in re.finditer(r"\bunsafe\s*\{|\bunsafe\s+fn\b", code):
        if "platform" in Path(rel).parts:
            continue
        line = code[: match.start()].count("\n")
        before = lines[max(0, line - 6): line]
        if match.group(0).endswith("{"):
            documented = any(re.search(r"^\s*//+\s*SAFETY\b", entry) for entry in before)
            what = "unsafe block"
        else:
            documented = any(re.search(r"#\s*Safety\b", entry) for entry in before)
            what = "unsafe fn"
        if documented:
            continue
        findings.append(
            Finding(
                "unsafe-gpu-resource-leak",
                "%s outside platform/ without a SAFETY invariant comment" % what,
                rel,
                _line_of(text, match.start()),
            )
        )
        break
    handle = re.compile(
        r"create_texture|TextureHandle\s*::\s*new|Surface\s*::\s*new|load_texture|"
        r"Texture\s*::\s*new|GpuTexture\s*::\s*new"
    )
    hit = handle.search(code)
    if hit is not None and "drop(" not in code:
        findings.append(
            Finding(
                "unsafe-gpu-resource-leak",
                "a GPU handle is allocated with no explicit drop path; the owner "
                "entity must release it",
                rel,
                _line_of(text, hit.start()),
            )
        )
    return findings


SECRET_WORD = re.compile(
    r"token|secret|password|api[_-]?key|credential|passphrase", re.I
)
LOG_MACRO = re.compile(r"\b(?:tracing::)?(?:info|warn|error|debug|trace)!\s*\(")
WRITE_CALL = re.compile(
    r"fs::write|File::create|to_writer|to_string_pretty|write_config|config_writer"
)


def _secrets_outside_keychain(text: str, code: str, rel: str) -> List[Finding]:
    """A secret is stored in the OS keyring and never written or logged."""
    findings: List[Finding] = []
    for pattern, what in ((LOG_MACRO, "logged"), (WRITE_CALL, "written to disk")):
        for match in pattern.finditer(code):
            window = _window(code, match.end(), match.end(), 200)
            if SECRET_WORD.search(window) is None:
                continue
            findings.append(
                Finding(
                    "secrets-outside-keychain",
                    "a secret is %s; keep it in the OS keyring through "
                    "SecretStorePort and never persist or log it" % what,
                    rel,
                    _line_of(text, match.start()),
                )
            )
            break
    return findings


def _unsigned_update_manifest(text: str, code: str, rel: str) -> List[Finding]:
    """An update is applied only after signature, digest and version checks."""
    apply_pattern = re.compile(
        r"apply_update|download_update|install_update|replace_binary|"
        r"stage_update|update_artifact"
    )
    hit = apply_pattern.search(code)
    if hit is None:
        return []
    signature = re.search(r"verify_signature|VerifyingKey|ed25519|Ed25519", code)
    digest = re.search(r"sha256|Sha256|sha_256", code)
    version = re.search(r"min_supported_version|is_newer_than|version\s*>=", code)
    missing = []
    if signature is None:
        missing.append("signature")
    if digest is None:
        missing.append("digest")
    if version is None:
        missing.append("version")
    if not missing:
        return []
    return [
        Finding(
            "unsigned-update-manifest",
            "the update is applied without a %s check; verify the Ed25519 "
            "manifest signature, the SHA-256 digest and the version first"
            % " / ".join(missing),
            rel,
            _line_of(text, hit.start()),
        )
    ]


def _deep_link_validation(text: str, code: str, rel: str) -> List[Finding]:
    """A deep link is untrusted input: scheme allowlist plus id format."""
    handler = re.compile(
        r"deep_?link|handle_url|on_url|open_url|handle_scheme|custom_protocol", re.I
    )
    hit = handler.search(code)
    if hit is None:
        return []
    guarded = re.search(
        r"ALLOWED_SCHEMES|allowed_schemes|allowlist|allow_list|is_safe_id|"
        r"scheme\(\)\s*==|matches!\(\s*url\.scheme",
        code,
    )
    if guarded is not None:
        return []
    return [
        Finding(
            "deep-link-validation",
            "a deep link is accepted without a scheme allowlist or an id "
            "format check; parse it strictly and validate every segment",
            rel,
            _line_of(text, hit.start()),
        )
    ]


def _single_instance_enforcement(text: str, code: str, rel: str) -> List[Finding]:
    """A second launch forwards its arguments to the running instance and exits."""
    launch = re.search(r"std::env::args|env::args_os", code)
    if launch is None:
        return []
    guarded = re.search(
        r"try_lock|lock_exclusive|single_instance|file_lock|LockFile|"
        r"forward_to_primary|send_to_primary|primary_instance",
        code,
    )
    if guarded is not None:
        return []
    return [
        Finding(
            "single-instance-enforcement",
            "a launch path reads its arguments without taking the single-instance "
            "lock; forward the URI to the running instance and exit",
            rel,
            _line_of(text, launch.start()),
        )
    ]


def _platform_adapter_leak(text: str, code: str, rel: str) -> List[Finding]:
    """OS-specific mechanics live in a platform adapter, not in a core module."""
    if "platform" in Path(rel).parts:
        return []
    if re.search(r"\btrait\s+\w*(Platform|Os|System)\w*\b", code):
        return []  # the OS mechanics sit behind an adapter trait
    pattern = re.compile(
        r"cfg\s*\(\s*target_os|std::os::windows|std::os::unix|std::os::macos|"
        r"CommandExt"
    )
    hit = pattern.search(code)
    if hit is None:
        return []
    return [
        Finding(
            "platform-adapter-leak",
            "OS-specific mechanics appear outside a platform adapter; "
            "cfg(target_os) belongs in platform/",
            rel,
            _line_of(text, hit.start()),
        )
    ]


def _no_panic_production(text: str, code: str, rel: str) -> List[Finding]:
    """Production paths propagate typed errors instead of panicking."""
    test_boundary = code.find("#[cfg(test)]")
    findings: List[Finding] = []
    pattern = re.compile(
        r"\.unwrap\s*\(\s*\)|\.expect\s*\(|\bpanic\s*!|\bunreachable\s*!|\btodo\s*!"
    )
    for match in pattern.finditer(code):
        if test_boundary >= 0 and match.start() >= test_boundary:
            continue  # test-only code may assert
        findings.append(
            Finding(
                "no-panic-production",
                "a panicking call in a production path; propagate the error with ? "
                "and surface it as UiStatus::Error",
                rel,
                _line_of(text, match.start()),
            )
        )
        break
    return findings


def _layer_boundary(text: str, code: str, rel: str) -> List[Finding]:
    """The domain stays pure, and the view layer never bypasses the use cases."""
    findings: List[Finding] = []
    imports = set(re.findall(r"\buse\s+(?:crate::)?([a-z_][a-z0-9_]*)::", code))
    domain_parts = {"domain", "core_domain"}
    forbidden_in_domain = {"gpui", "reqwest", "tokio", "rusqlite", "sqlx", "keyring"}
    if domain_parts & set(Path(rel).parts):
        for name in sorted(forbidden_in_domain & imports):
            hit = re.search(r"\buse\s+(?:crate::)?%s::" % re.escape(name), code)
            findings.append(
                Finding(
                    "layer-boundary",
                    "the domain imports %s; the domain layer depends on std, "
                    "thiserror and serde only" % name,
                    rel,
                    _line_of(text, hit.start() if hit else 0),
                )
            )
    if "gpui" in imports:
        bypass = sorted(imports & {"rusqlite", "sqlx", "reqwest"})
        for name in bypass:
            hit = re.search(r"\buse\s+(?:crate::)?%s::" % re.escape(name), code)
            findings.append(
                Finding(
                    "layer-boundary",
                    "the view layer imports %s; a view calls a use case and "
                    "never talks to the database or the API directly" % name,
                    rel,
                    _line_of(text, hit.start() if hit else 0),
                )
            )
    return findings


def _ui_status_complete(text: str, code: str, rel: str) -> List[Finding]:
    """The UiStatus enum covers every state the view has to render."""
    match = re.search(r"enum\s+UiStatus\b", code)
    if match is None:
        return []
    span = _block_range(code, match.end())
    if span is None:
        return []
    block = code[span[0]: span[1]]
    variants = set()
    for line in block.split("\n"):
        hit = re.match(r"\s*([A-Z][A-Za-z0-9_]*)\s*(\{|,|$)", line)
        if hit:
            variants.add(hit.group(1))
    missing = [name for name in REQUIRED_UI_STATUS if name not in variants]
    if not missing:
        return []
    return [
        Finding(
            "ui-status-complete",
            "UiStatus is missing %s; the view must be able to render every state"
            % ", ".join(missing),
            rel,
            _line_of(text, match.start()),
        )
    ]


RULE_SCANNERS = {
    "foreground-thread-blocking": _foreground_thread_blocking,
    "entity-lease-misuse": _entity_lease_misuse,
    "blocking-io-in-ui-thread": _blocking_io_in_ui_thread,
    "unsafe-gpu-resource-leak": _unsafe_gpu_resource_leak,
    "secrets-outside-keychain": _secrets_outside_keychain,
    "unsigned-update-manifest": _unsigned_update_manifest,
    "deep-link-validation": _deep_link_validation,
    "single-instance-enforcement": _single_instance_enforcement,
    "platform-adapter-leak": _platform_adapter_leak,
    "no-panic-production": _no_panic_production,
    "layer-boundary": _layer_boundary,
    "ui-status-complete": _ui_status_complete,
}


def scan_text(text: str, rel: str) -> List[Finding]:
    """Scan one Rust source text (one fixture file or one example block)."""
    code = _strip_comments(text)
    findings: List[Finding] = []
    for rule in RULES:
        findings.extend(RULE_SCANNERS[rule.id](text, code, rel))
    return findings


def _fixture_rel(label: str, path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return "%s/%s" % (label, path.name)


def _rust_file(path: Path) -> bool:
    return path.suffix in RUST_SUFFIXES


def scan_paths(paths: Sequence[Path], rel_label: str = "scan") -> List[Finding]:
    findings: List[Finding] = []
    for path in sorted(paths):
        if not path.is_file() or not _rust_file(path):
            continue
        rel = _fixture_rel(rel_label, path)
        findings.extend(scan_text(path.read_text(encoding="utf-8"), rel))
    return findings


def scan_path(path: Path, rel_label: str = "scan") -> List[Finding]:
    """Scan a file or a directory. Directories only read Rust sources."""
    if path.is_dir():
        return scan_paths([p for p in sorted(path.rglob("*")) if p.is_file()], rel_label)
    if not _rust_file(path):
        return []
    return scan_paths([path], rel_label)


def selftest(fixtures_root: Path) -> Tuple[List[str], List[str]]:
    """Run the fixture matrix. Return (table lines, failure messages)."""
    rows: List[Dict[str, str]] = []
    failures: List[str] = []
    for rule in RULES:
        for label, must_fire in (("failing", True), ("passing", False)):
            directory = fixtures_root / rule.id / label
            if not directory.is_dir():
                rows.append(
                    {"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"}
                )
                failures.append("%s/%s: fixtures missing" % (rule.id, label))
                continue
            findings = scan_path(directory, rule.id)
            hit = any(f.rule == rule.id for f in findings)
            if must_fire and not hit:
                rows.append(
                    {"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"}
                )
                failures.append("%s/%s: rule did not fire" % (rule.id, label))
            elif not must_fire and hit:
                rows.append(
                    {"rule": rule.id, "section": rule.section, "fixture": label, "status": "FIRED ON PASSING"}
                )
                failures.append("%s/%s: rule fired on the passing fixture" % (rule.id, label))
            else:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "ok"})
    w_rule = max([10] + [len(r["rule"]) for r in rows])
    w_section = max([7] + [len(r["section"]) for r in rows])
    w_fixture = max([7] + [len(r["fixture"]) for r in rows])
    lines = [
        "%s  %s  %s  status" % ("rule".ljust(w_rule), "section".ljust(w_section), "fixture".ljust(w_fixture)),
        "%s  %s  %s  ------" % ("-" * w_rule, "-" * w_section, "-" * w_fixture),
    ]
    lines.extend(
        "%s  %s  %s  %s"
        % (r["rule"].ljust(w_rule), r["section"].ljust(w_section), r["fixture"].ljust(w_fixture), r["status"])
        for r in rows
    )
    return lines, failures


def format_finding(f: Finding) -> str:
    return "%s:%d: [%s] %s" % (f.path, f.line or 1, f.rule, f.message)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="beautiful-desktop-gpui policy engine")
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to scan")
    parser.add_argument("--selftest", action="store_true", help="run the fixture matrix")
    args = parser.parse_args(argv)
    if args.selftest:
        lines, failures = selftest(REPO_ROOT / "lints" / "fixtures")
        sys.stdout.write("\n".join(lines) + "\n")
        if failures:
            for failure in failures:
                sys.stderr.write("check-lints: %s\n" % failure)
            return 1
        sys.stdout.write("\n%d rules fire on failing and stay silent on passing\n" % len(RULES))
        return 0
    findings: List[Finding] = []
    files: List[Path] = []
    for path in args.paths:
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file()))
        else:
            files.append(path)
    for path in files:
        findings.extend(scan_path(path))
    for f in findings:
        sys.stdout.write(format_finding(f) + "\n")
    sys.stdout.write("\n%d findings across %d files\n" % (len(findings), len(files)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
