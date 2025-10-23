import random
import re
from typing import Dict, List

from rapidfuzz import fuzz as rf_fuzz

from bots.bb.maxsubstring import longest_common_substring
from .patterns import md_img_re, url_re
from .text import strip_tooltips

def reply_length(reply: str) -> int:
    reply = md_img_re.sub("", reply)
    reply = url_re.sub("", reply)
    lines = [line for line in reply.splitlines() if not line.lstrip().startswith((">", "\\>"))]
    return len("\n".join(lines).strip())

def _normalize_reply(s: str) -> str:
    return strip_tooltips(s).strip().lower()

def is_low_quality(reply: str, _post: Dict, comments: List[Dict]) -> bool:
    for comment in comments:
        if rf_fuzz.ratio(_normalize_reply(reply), _normalize_reply(comment["body"])) > 90:
            return True
    try:
        lcs = next(iter(longest_common_substring(reply)), "")
    except Exception:
        return True
    if len(lcs) >= 100 or reply_length(reply) < 10:
        return True
    # 1/40 chance to allow pings, otherwise block them
    if re.findall(r"!\w+", reply) and random.randint(1, 40) != 1:
        return True
    if any(x in reply for x in ("!slots", "!jannies", "!everyone")):
        return True
    return False
