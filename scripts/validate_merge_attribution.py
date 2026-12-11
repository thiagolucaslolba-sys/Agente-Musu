"""Offline guard for prospective D-019 merge-attribution records."""

from pathlib import Path
import re
import sys

CANONICAL_ATTRIBUTION = (
    "AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago"
)
MARKER = (
    "<!-- D-019 attribution guard: entries appended after this marker "
    "must use canonical merge attribution. -->"
)
GUARDED_PATHS = (
    "CENTRAL/MEMORY.md",
    "CENTRAL/QUEUE.md",
    "CENTRAL/LOG.md",
)
MERGE_CLAIM = re.compile(
    r"(?i)(?:AUTHORIZE_MERGE|"
    r"autoriz(?:ação|acao).{0,60}merge|"
    r"merge.{0,60}autoriz(?:ação|acao)|"
    r"autoriz(?:ação|acao)\\s+direta\\s+de\\s+Thiago|"
    r"Thiago.{0,80}(?:autorizou|autoriza))"
)


def validate_texts(files):
    """Return validation errors for content appended after each D-019 marker."""
    errors = []
    for path in GUARDED_PATHS:
        content = files.get(path)
        if content is None:
            errors.append(f"{path}: arquivo não fornecido.")
            continue
        if content.count(MARKER) != 1:
            errors.append(f"{path}: marcador prospectivo ausente ou duplicado.")
            continue
        prospective = content.split(MARKER, 1)[1]
        for block in re.split(r"\n\s*\n", prospective):
            if MERGE_CLAIM.search(block) and CANONICAL_ATTRIBUTION not in block:
                first_line = next(
                    (line.strip() for line in block.splitlines() if line.strip()),
                    "(bloco sem texto)",
                )
                errors.append(
                    f"{path}: atribuição de merge sem a frase canônica. "
                    f"Trecho: {first_line[:180]} "
                    f"Frase esperada: {CANONICAL_ATTRIBUTION}"
                )
    return errors


def main():
    root = Path(__file__).resolve().parents[1]
    files = {
        path: (root / path).read_text(encoding="utf-8")
        for path in GUARDED_PATHS
    }
    errors = validate_texts(files)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Atribuição de merge D-019 validada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
