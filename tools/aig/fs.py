"""Guard for commands that delete and recreate an output directory."""

from __future__ import annotations

import shutil
from pathlib import Path

# Inside the repository, generated output may only go below these (git-ignored) folders.
OUTPUT_ROOTS = ("build", "dist")


def recreate(repo: Path, output: Path, marker: str) -> str | None:
    """Empty `output` and mark it as generated. Returns a reason instead when that would be unsafe."""
    repo, output = repo.resolve(), output.resolve()
    if repo.is_relative_to(output):
        return f"{output} contains the repository"
    if output.is_relative_to(repo):
        parts = output.relative_to(repo).parts
        if len(parts) < 2 or parts[0] not in OUTPUT_ROOTS:
            allowed = " or ".join(f"{root}/" for root in OUTPUT_ROOTS)
            return f"{output} is inside the repository but not in a folder below {allowed}"
    if output.exists() and (not output.is_dir() or (any(output.iterdir()) and not (output / marker).is_file())):
        return f"{output} exists and was not created by this command"
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    (output / marker).write_text("Generated. Do not edit; this directory is recreated on every run.\n", encoding="utf-8")
    return None
