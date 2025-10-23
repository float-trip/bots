import re
from typing import List

from .patterns import emoji_re
from .text import remove_notifications, encode_specials

def decorate_with_tooltips(main_reply: str, rejected_candidates: List[str]) -> str:
    rejected_candidates = sorted(rejected_candidates, key=len, reverse=True)
    reject_iter = iter(rejected_candidates)
    out = []
    idx = 0
    for match in emoji_re.finditer(main_reply):
        start, end = match.span()
        out.append(_decorate_chunk(main_reply[idx:start], reject_iter))
        out.append(match.group())
        idx = end
    out.append(_decorate_chunk(main_reply[idx:], reject_iter))
    return "".join(out)

def _decorate_chunk(text: str, reject_iter) -> str:
    tokens = re.findall(r"\S+|\s+", text, re.UNICODE)
    out = []
    for token in tokens:
        if token.strip():
            try:
                reject = remove_notifications(next(reject_iter)).strip()
                reject = encode_specials(reject)
                out.append(
                    f'<span data-bs-toggle="tooltip" title="{reject}">{token}</span>'
                )
            except StopIteration:
                out.append(token)
        else:
            out.append(token)
    return "".join(out)
