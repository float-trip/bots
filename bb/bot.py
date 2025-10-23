import logging
import random
import sys
import time

from bots.bb import utils
from bots.bb.model import Model
from bots.clients.drama import DramaClient
from bots.data import bussyboy_data as data
from bots.data import config
from rich import traceback

traceback.install()


logger = logging.getLogger("bussyboy")
logger.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(formatter)
logger.addHandler(handler)

file_handler = logging.FileHandler(f"{config['data_dir']}/logs/bussyboy.log")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

drama_client = DramaClient("https://rdrama.net", config["bussyboy"]["token"], logger=logger)

queue = []


def queue_comment(comment, reply=False):
    try:
        post, thread = drama_client.fetch_context(comment)
    except Exception as err:
        logger.error(f"Error when fetching context: {err}")
        return

    queue.append(
        {
            "comment": comment,
            "post": post,
            "thread": thread,
            "reply": reply,
        }
    )


def queue_random_comments(num_comments):
    comments, data.info["last_processed"] = drama_client.fetch_new_comments(
        after=data.info["last_processed"], limit=num_comments * 25
    )

    comments = [
        c
        for c in comments
        if "author_name" in c
        and c["author_name"] not in [config["bussyboy"]["username"], "👻"]
        and c["author_id"] not in config["bussyboy"]["ignore_user_ids"]
        and c["post_id"] != 0
        and not c["is_bot"]
    ]

    if len(comments) == 0:
        logger.warn("No comments found.")
        return

    random.shuffle(comments)
    start_size = len(queue)
    for comment in comments:
        if len(queue) - start_size >= num_comments:
            break
        queue_comment(comment)


def _should_reject(reply: str, is_raw: bool, context: dict) -> tuple[bool, bool]:
    """
    returns (should_reject, keep_for_tooltip).
    """
    if not reply:
        print("retrying: reply empty after processing.")
        return True, True
    if not is_raw and utils.is_low_quality(reply, context["post"], context["thread"]):
        print("retrying: low quality reply.")
        return True, False
    if any(tag in reply for tag in ("{IMG}", "{YOUTUBE}", "{MP4}")):
        print("retrying: contains url placeholder.")
        return True, True
    return False, False

def generate(model, context):
    """generates a reply"""
    print(f"generating reply for https://rdrama.net/comment/{context['thread'][-1]['id']}")

    is_raw = False
    if raw_prompt := utils.get_raw_prompt(context["thread"][-1]["body"]):
        prompt = raw_prompt
        is_raw = True
    else:
        prompt = utils.build_prompt(context["post"], context["thread"])

    good_replies = []
    bad_replies = []
    while len(good_replies) < config["bussyboy"]["num_candidates"]:
        gen_text = model.generate(prompt, stop_at_newline_pair=not is_raw)

        reply = f"```\n{gen_text.strip()}\n```" if is_raw else utils.extract_reply(gen_text)
        print(f"candidate reply:\n{reply}")
        reply = utils.format_reply(reply)

        should_reject, keep_for_tooltip = _should_reject(reply, is_raw, context)
        if should_reject:
            if keep_for_tooltip:
                bad_replies.append(reply)
        else:
            print("accepting reply.")
            good_replies.append(reply)

    all_attempts = good_replies + bad_replies

    if not good_replies:
        print("WARNING: no valid candidates generated. returning empty body.")
        body = ""
    elif is_raw:
        good_replies.sort(key=len, reverse=True)
        body = "\n\n---\n\n".join(good_replies[:3])
    else:
        median, leftovers = utils.median_by_key(good_replies, key=utils.reply_length)
        tooltips = bad_replies + leftovers
        body = utils.decorate_with_tooltips(median, tooltips)

    return {"prompt": prompt, "body": body, "candidates": all_attempts}

def run():
    logger.info("Running Bussy-boy.")

    id_queue = []

    for comment_id in id_queue:
        comment = drama_client.fetch_comment(comment_id)
        queue_comment(comment, reply=True)

    for notif in drama_client.fetch_notifications():
        if not notif["is_bot"] and notif["author_id"] not in config["bussyboy"]["ignore_user_ids"]:
            queue_comment(notif, reply=True)

    time_since_run = time.time() - data.info["last_run"]
    if time_since_run > 3600 / config["bussyboy"]["runs_per_hour"]:
        queue_random_comments(config["bussyboy"]["comments_per_run"])
        data.info["last_run"] = time.time()

    if queue:
        model = Model()
        for context in queue:
            gen_data = generate(model, context)
            drama_client.reply(context["comment"], gen_data["body"])
        del model
        time.sleep(2)
