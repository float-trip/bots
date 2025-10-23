import re
from typing import Any, Dict

# --- regexes & patterns ---
url_re = re.compile(r"http[s]?://(?:[a-zA-Z0-9$-_@.&+!*(),]|(?:%[0-9a-fA-F]{2}))+")
tooltip_span_re = re.compile(r'<span data-bs-toggle="tooltip" title=".*?">(.*?)</span>', re.DOTALL)
emoji_re = re.compile(r":[!#@a-zA-Z0-9_]+:")
valid_username_re = re.compile(r"[\w\-]{3,25}")
md_img_re = re.compile(r"!\[.*?\]\(.*?\)")
emoji_special_re = re.compile(r"(?<=:)[a-zA-Z@#!]*[#!][a-zA-Z@#!]*(?=:)")

# ported from training code for consistency.
NOISE_PATTERNS: Dict[re.Pattern[str], Any] = {
    re.compile(r"!\[\]\(/images/[^)]+\.gif\)"): "{GIF}",
    re.compile(r"!\[\]\(/images/[^)]+\.webp\)"): "{IMG}",
    re.compile(r"https?://i\.rdrama\.net/images/\d+\.webp"): "{IMG}",
    re.compile(r"https?://(?:\w+\.)?rdrama\.net/[^)\s#]+\.mp4"): "{MP4}",
    re.compile(r"!\[\]\(https://media\.tenor\.com/images/[a-f0-9]+/tenor\.gif\)"): "![]({GIF})",
    re.compile(r"https://media\.tenor\.com/images/[a-f0-9]+/tenor\.gif"): "{GIF}",
    re.compile(r"https?://\S*\.?giphy\.com/[^)\s#]+"): "{GIF}",
    re.compile(r"https?://(?:c|media)\.tenor\.com/([\w-]+)/([\w-]+)\.gif"): lambda m: f"{{TENOR: {m.group(2)}}}",
    re.compile(r"https?://[^)\s#]+\.(?:jpe?g|png|webp)(?:\?[^)\s#]*)?"): "{IMG}",
    re.compile(r"https?://(?:\w+\.)?youtube\.com/[^)\s#]+"): "{YOUTUBE}",
    re.compile(r"https?://youtu\.be/[^)\s#]+"): "{YOUTUBE}",
    re.compile(
        r"https?://(?:old\.|www\.)?reddit\.com/r/([^/]+)/comments/[^/]+/([\w-]*)[^)\s#]*"
    ): lambda m: f"{{REDDIT: r/{m.group(1)} {m.group(2) or ''}}}".strip(),
    re.compile(
        r"https?://(?:\w+\.)?(?:x\.com|twitter\.com|nitter\.[^/]+)/([^/]+)/status/\d+(?:\?[^)\s#]*)?"
    ): lambda m: f"{{TWEET: {m.group(1)}}}",
}

mapping = {
    '"': '＂', '“': '＂', '”': '＂', '<': '&lt;', '>': '&gt;', '.': '&#46;',
    '/': '&#47;', "\n": " ", ":": "∶", "!": "︕", "@": "＠", "#": "＃",
}
pattern = '[' + re.escape(''.join(mapping.keys())) + ']'
