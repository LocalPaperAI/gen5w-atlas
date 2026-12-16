#!/usr/bin/env python3
"""Validate gen5w-atlas catalogs, internal markdown links, AGENTS.md length, and repo hygiene."""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

FORBIDDEN_EXTS = {
    ".elf", ".so", ".o", ".a", ".bin", ".dmp", ".core",
    ".pcap", ".pcapng", ".mp4", ".png", ".jpg", ".jpeg",
    ".wav", ".pcm", ".itz", ".db", ".sqlite", ".sqlite3", ".qml",
}

SENSITIVE_PATTERNS = [
    (re.compile(r"\bKMH[A-Z0-9]{14}\b"), "Potential Hyundai VIN (KMH...)"),
    (re.compile(r"\bKNA[A-Z0-9]{14}\b"), "Potential Kia VIN (KNA...)"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "Private key block"),
]

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


def check_yaml_files() -> list[str]:
    errors: list[str] = []
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None

    for path in sorted((ROOT / "catalogs").glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            errors.append(f"Empty catalog: {path.relative_to(ROOT)}")
            continue
        if yaml is not None:
            try:
                data = yaml.safe_load(text)
                if not isinstance(data, dict):
                    errors.append(f"{path.relative_to(ROOT)}: top-level YAML must be a mapping")
            except Exception as exc:
                errors.append(f"{path.relative_to(ROOT)}: YAML parse error: {exc}")
        else:
            # Minimal fallback check if PyYAML is absent
            if "\t" in text:
                errors.append(f"{path.relative_to(ROOT)}: contains literal tab characters")
    return errors


def check_links_and_agents() -> list[str]:
    errors: list[str] = []
    agents = ROOT / "AGENTS.md"
    if not agents.exists():
        errors.append("Missing AGENTS.md")
    else:
        lines = agents.read_text(encoding="utf-8").splitlines()
        if len(lines) > 150:
            errors.append(f"AGENTS.md has {len(lines)} lines (limit <= 150)")

    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                errors.append(
                    f"Broken link in {md.relative_to(ROOT)}: '{target}' -> {resolved}"
                )
    return errors


def check_hygiene() -> list[str]:
    errors: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if path.suffix.lower() in FORBIDDEN_EXTS:
            errors.append(f"Forbidden file type in repo: {rel}")
            continue
        # Check for ELF magic
        try:
            head = path.read_bytes()[:4]
            if head == b"\x7fELF":
                errors.append(f"ELF binary detected in repo: {rel}")
                continue
        except OSError:
            continue
        # Scan text for sensitive identifiers
        if path.suffix.lower() in {".md", ".yaml", ".yml", ".json", ".sh", ".py", ".txt"}:
            if path.name == "validate-catalogs.py":
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            for pat, label in SENSITIVE_PATTERNS:
                if pat.search(content):
                    errors.append(f"{label} detected in {rel}")
    return errors


def main() -> int:
    errors: list[str] = []
    errors.extend(check_yaml_files())
    errors.extend(check_links_and_agents())
    errors.extend(check_hygiene())

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    md_count = len([p for p in ROOT.rglob("*.md") if ".git" not in p.parts])
    yaml_count = len(list((ROOT / "catalogs").glob("*.yaml")))
    print(f"OK: {md_count} markdown docs, {yaml_count} YAML catalogs validated; zero hygiene or link issues.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
