"""Loads agent system prompts from the repo-root `prompts/` directory — the
single source of truth for prompt text, kept separate from node code so
prompts can be reviewed/versioned/evaluated independently (see
prompts/README.md and prompts/evaluation/). Cached after first read since
prompt files don't change within a running process."""

from functools import lru_cache
from pathlib import Path

_PROMPTS_ROOT = Path(__file__).resolve().parents[3] / "prompts" / "agents"


@lru_cache
def load_prompt(name: str) -> str:
    path = _PROMPTS_ROOT / f"{name}.md"
    return path.read_text(encoding="utf-8").strip()
