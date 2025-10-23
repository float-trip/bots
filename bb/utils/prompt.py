import random
from datetime import datetime
from typing import Dict, List, Optional

from .config import config
from .text import strip_tooltips, clean_author, scrub_noise
from .stats import generate_votes, format_timedelta
from .usernames import pretend_re, username_variant_re

def get_raw_prompt(text: str) -> Optional[str]:
    lines = text.strip().splitlines()
    if not any("!raw" in line for line in lines):
        return None
    ticks = [i for i, line in enumerate(lines) if line.strip() == "```"]
    if len(ticks) < 2:
        return None
    return "\n".join(lines[ticks[0] + 1 : ticks[1]]).strip()

def build_prompt(post: Dict, comments: List[Dict]) -> str:
    current_username = random.choice(config["fake_usernames"])
    prompt_lines = []

    post_f_up, comment_f_totals = generate_votes(len(comments))

    if raw_body := post.get("body"):
        # apply scrubbing here
        body = scrub_noise(strip_tooltips(f"\n{raw_body}"))
    else:
        body = " N/A"

    post_utc = datetime.utcnow()
    prompt_lines.extend([
        f"AUTHOR: {clean_author(post.get('author_name', 'N/A'))}",
        f"DATE: {post_utc.strftime('%Y-%m-%dT%HZ')}",
        f"HOLE: {post.get('hole', post.get('sub', 'N/A'))}",
        f"TITLE: {post.get('title', 'N/A')}",
        f"URL: {post.get('url', 'N/A')}",
        f"VOTES: +{post_f_up} / -0",
        "USER AWARDS: []",
        f"BODY:{body}",
        "COMMENTS:",
    ])

    last_item_timestamp = post_utc.timestamp()

    for depth, comment in enumerate(comments):
        author = clean_author(comment.get('author_name', 'Anonymous'))
        raw = strip_tooltips(comment.get('body', ''))
        body = scrub_noise(raw)

        match = pretend_re.search(body)
        if match and match.group(0).strip() == body.strip():
            current_username = match.group(1)
            continue
        elif match:
            body = pretend_re.sub("", body).strip()
            current_username = match.group(1)

        body = username_variant_re(config["username"]).sub(current_username, body)

        if author == config["username"]:
            author = current_username

        delta_seconds = random.randint(3 * 60, 15 * 60)
        comment_timestamp = last_item_timestamp + delta_seconds
        timedelta_str = format_timedelta(int(comment_timestamp - last_item_timestamp))
        last_item_timestamp = comment_timestamp

        comment_f_total = comment_f_totals[depth]
        comment_f_down = int(comment_f_total * random.uniform(0.0, 0.1))
        comment_f_up = comment_f_total - comment_f_down

        indent = "  " * depth
        header = f"{indent}{author} +{timedelta_str} +{comment_f_up} / -{comment_f_down}"
        prompt_lines.append(header)
        if body:
            indented_body = "\n".join(f"{indent}{line}" for line in body.splitlines())
            prompt_lines.append(indented_body)
        prompt_lines.append("")

    bot_depth = len(comments)
    delta_seconds = random.randint(2 * 60, 10 * 60)
    timedelta_str = format_timedelta(delta_seconds)
    bot_f_total = comment_f_totals[-1]
    bot_f_down = int(bot_f_total * random.uniform(0.0, 0.05))
    bot_f_up = bot_f_total - bot_f_down
    indent = "  " * bot_depth
    final_header = f"{indent}{current_username} +{timedelta_str} +{bot_f_up} / -{bot_f_down}"
    prompt_lines.append(final_header)

    prompt = "\n".join(prompt_lines)
    prompt = prompt.replace('\r\n', '\n').replace('\r', '\n')
    return prompt
