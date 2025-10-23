import re

from .patterns import (
    url_re,
    tooltip_span_re,
    emoji_special_re,
    NOISE_PATTERNS,
    mapping,
    pattern,
)
from .usernames import user_re

def strip_tooltips(text: str) -> str:
    return tooltip_span_re.sub(r"\1", text)

def encode_specials(s: str) -> str:
    return re.sub(pattern, lambda m: mapping[m.group()], s)

def remove_notifications(text: str) -> str:
    return user_re.sub(lambda m: f"{m.group(0)[0]}.{m.group(0)[1:]}", text)

def contains_url(text: str) -> bool:
    return bool(url_re.search(text))

def normalize_emojis(s: str) -> str:
    def repl(m):
        word = m.group(0)
        specials = "".join(sorted(set(re.findall(r"[#!]", word)), reverse=True))
        return specials + re.sub(r"[#!]", "", word)
    return emoji_special_re.sub(repl, s)

def extract_reply(text: str) -> str:
    reply = text.split('\n\n')[0].strip()
    return "\n".join(line.lstrip() for line in reply.splitlines()).strip()

def clean_author(content: str) -> str:
    return content.replace("👻", "Ghost").replace("(", "").replace(")", "")

def scrub_noise(text: str) -> str:
    """replaces urls and media links with special tokens. from training script."""
    for pat, repl in NOISE_PATTERNS.items():
        text = pat.sub(repl, text)
    return re.sub(r"!\[]\({(GIF|IMG|MP4)}\)", r"{\1}", text)
