from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from typing import Iterable

from rich import traceback

from bots.clients.drama import DramaClient
from bots.data import config

traceback.install()

# ── regexes ───────────────────────────────────────────────────────────────────
PROMPT_RE = re.compile(r"^!sd\s+(.*)$", re.IGNORECASE | re.MULTILINE)
SPAN_RE = re.compile(r"(!)(\w+)", re.UNICODE)

# ── logging ───────────────────────────────────────────────────────────────────
def setup_logger(name: str = "marseygen", level: int = logging.DEBUG) -> logging.Logger:
    log = logging.getLogger(name)
    if log.handlers:  # avoid dupes on re-import
        return log

    log.setLevel(level)
    fmt = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    log.addHandler(sh)

    log_dir = Path(config["data_dir"]) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(log_dir / "marseygen.log")
    fh.setFormatter(fmt)
    log.addHandler(fh)

    return log

logger = setup_logger()

# ── helpers ───────────────────────────────────────────────────────────────────
def extract_prompts(body: str, limit: int = 5) -> list[str]:
    """
    pull up to `limit` prompts from the body, normalizing 'marsey'→'Marsey'
    and stripping backticks.
    """
    raw = PROMPT_RE.findall(body)[:limit]
    return [
        re.sub(r"\bmarsey\b", "Marsey", p, flags=re.IGNORECASE).replace("`", "")
        for p in raw
    ]

def render_prompt(prompt: str) -> str:
    return SPAN_RE.sub(r"<span>\1</span>\2", prompt)

# ── main entry ────────────────────────────────────────────────────────────────
def run(url: str, token: str, data) -> None:
    """
    fetch new comments since `data.info['last_processed']`, plus any hand-fed
    ids in `id_queue`, generate images, and reply.

    `id_queue` is your manual backfill knob when the bot was asleep.
    """
    drama = DramaClient(url, token, logger=logger)

    last = data.info.get("last_processed")
    comments, data.info["last_processed"] = drama.fetch_new_comments(after=last)

    # id_queue = [8572610, 8601954, 8602044]
    id_queue = []
    if id_queue:
        # explicit list() so we log/handle failures deterministically
        for cid in id_queue:
            try:
                comments.append(drama.fetch_comment(cid))
            except Exception as e:  # be pragmatic
                logger.exception("failed to fetch comment %s: %s", cid, e)

    queue = [
        (comment, prompt)
        for comment in comments
        for prompt in extract_prompts(comment.get("body", ""))
    ]

    if not queue:
        logger.debug("no prompts found")
        return

    from bots.mg.generate import process_queue
    for comment, prompt_html, buffered in process_queue(queue):
        prompt_for_reply = render_prompt(prompt_html)
        image = {"file": ("image.webp", buffered, "image/webp")}
        try:
            drama.reply(comment, f"`{prompt_for_reply}`<br>[image.webp]", image)
        except Exception:
            logger.exception("failed to reply to comment %s", comment.get("id"))
