import random
from typing import Any, Callable, List, Tuple

import numpy as np

def median_by_key(lst: List[Any], key: Callable[[Any], Any]) -> Tuple[Any, List[Any]]:
    if not lst:
        raise ValueError("median_by_key called with empty list")
    lst_sorted = sorted(lst, key=key, reverse=True)
    mid = len(lst_sorted) // 2
    median_idx = mid if len(lst_sorted) % 2 else random.choice([mid - 1, mid])
    median = lst_sorted[median_idx]
    rejects = [x for i, x in enumerate(lst_sorted) if i != median_idx]
    return median, rejects

def generate_votes(num_comments: int) -> Tuple[int, List[int]]:
    post_votes = np.random.randint(80, 150)
    last_vote = int(post_votes * np.random.uniform(0.7, 1.0))
    comment_votes = [last_vote]
    for _ in range(1, num_comments):
        comment_votes.append(max(2, int(comment_votes[-1] * np.random.uniform(0.8, 1.1))))
    comment_votes.append(int(comment_votes[-1] * np.random.uniform(1.05, 1.25)))
    return post_votes, comment_votes

def format_timedelta(seconds: int) -> str:
    if seconds < 0: return "???"
    if seconds < 60: return f"{seconds}s"
    minutes, _ = divmod(seconds, 60)
    if minutes < 60: return f"{minutes}m"
    hours, _ = divmod(minutes, 60)
    if hours < 24: return f"{hours}h"
    days, _ = divmod(hours, 24)
    if days < 365: return f"{days}d"
    years, _ = divmod(days, 365)
    return f"{years}y"

