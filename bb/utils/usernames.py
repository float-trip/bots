import re
from typing import Optional

from .config import config
from .patterns import valid_username_re

users = [
    "aevan", "avean", "capy", "the rodent", "carp", "clit", "pizzashill", "joan",
    "pewkie", "homocracy", "donger", "soren", "marseyismywaifu", "mimw", "heymoon",
    "chiobu", "august", "marco", "bard", "coom", "vance"
]
user_re = re.compile(r"|".join(map(re.escape, users)), re.IGNORECASE)

def _username_variant_pattern(name: str) -> str:
    # insert splits at camelCase, then tolerate -, _, or space between tokens
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', name)
    parts = [p for p in re.split(r'[^a-z0-9]+', s.lower()) if p]
    return r'[-_\s]*'.join(map(re.escape, parts))

def username_variant_re(name: str) -> re.Pattern[str]:
    return re.compile(_username_variant_pattern(name), re.I)

pretend_re = re.compile(
    rf"@{_username_variant_pattern(config['username'])}\s+reply\s+as\s+@?([\w-]+)",
    re.I
)
_fake_alt = "|".join(_username_variant_pattern(n) for n in config.get("fake_usernames", []))
_fake_variants_re: Optional[re.Pattern[str]] = re.compile(_fake_alt, re.I) if _fake_alt else None

def format_reply(text: str) -> str:
    if _fake_variants_re:
        text = _fake_variants_re.sub(config["username"], text)
    text = username_variant_re(config["username"]).sub(config["username"], text)
    text = re.sub(rf"({valid_username_re.pattern}) \+$", "", text, flags=re.A)
    return text.strip()
