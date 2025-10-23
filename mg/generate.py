# image_pipeline.py — terse+pythonic grid generator w/ rmbg-2.0

from __future__ import annotations

import base64, os, re, signal, subprocess, time
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from typing import Iterable

import requests, torch
from PIL import Image
from rich import traceback
from torchvision import transforms
from transformers import AutoModelForImageSegmentation

traceback.install()

# ── cfg ────────────────────────────────────────────────────────────────────────
HOST, PORT = "IP_HERE", 7860
WEBUI_DIR = Path("/home/CHANGE_ME/stable-diffusion-webui")
IMAGE_SIZE = (1024, 1024)
BATCHES, BATCH_SIZE = 3, 3
SD_ARGS = ["--api", "--nowebui", "--opt-sdp-attention", f"--port={PORT}"]

# ── webui lifecycle ───────────────────────────────────────────────────────────
@contextmanager
def webui(folder: Path = WEBUI_DIR, port: int = PORT) -> Iterable[None]:
    """automatic1111 spun up as a pg-isolated subprocess."""
    proc = subprocess.Popen(
        ["bash", "webui.sh", *SD_ARGS],
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        preexec_fn=os.setsid,
    )
    try:
        _await_webui(port=port)
        yield
    finally:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        proc.wait()

def _await_webui(host: str = HOST, port: int = PORT, timeout: int = 180) -> None:
    url, t0 = f"http://{host}:{port}/docs", time.time()
    while time.time() - t0 < timeout:
        try:
            if requests.get(url, timeout=5).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(2)
    raise TimeoutError("webui tardy >180 s")

# ── rmbg model ────────────────────────────────────────────────────────────────
torch.set_float32_matmul_precision("high")
_BG = AutoModelForImageSegmentation.from_pretrained(
    "briaai/RMBG-2.0", trust_remote_code=True
).cuda().eval()
_TF = transforms.Compose(
    [
        transforms.Resize(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)

def strip_bg(img: Image.Image) -> Image.Image:
    with torch.no_grad():
        mask = _BG(_TF(img).unsqueeze(0).cuda())[-1].sigmoid()[0, 0].cpu()
    alpha = transforms.ToPILImage()(mask).resize(img.size)
    out = img.convert("RGBA")
    out.putalpha(alpha)
    return out

# ── misc utils ────────────────────────────────────────────────────────────────
def grid(imgs: list[Image.Image], rows: int, cols: int) -> Image.Image:
    if len(imgs) != rows * cols:
        raise ValueError(f"need {rows*cols} images, got {len(imgs)}")
    w, h = max(i.width for i in imgs), max(i.height for i in imgs)
    canvas = Image.new("RGBA", (w * cols, h * rows))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        canvas.paste(im, (c * w, r * h), im)
    return canvas

def _promptsafe(txt: str) -> str:
    return re.sub(r"(!)(\w+)", r"<span>\1</span>\2", txt)

# ── public api ────────────────────────────────────────────────────────────────
def process_queue(
    queue: list[tuple[dict, str]],
    host: str = HOST,
    port: int = PORT,
    folder: Path = WEBUI_DIR,
) -> Iterable[tuple[dict, str, BytesIO]]:
    """yield (comment, html_prompt, webp_buffer) for each item."""
    for comment, prompt in queue:
        with webui(folder, port):
            imgs_b64: list[str] = []
            for _ in range(BATCHES):
                resp = requests.post(
                    f"http://{host}:{port}/sdapi/v1/txt2img",
                    json={
                        "prompt": prompt,
                        "steps": 60,
                        "width": IMAGE_SIZE[0],
                        "height": IMAGE_SIZE[1],
                        "cfg_scale": 7,
                        "sampler_name": "Euler a",
                        "batch_size": BATCH_SIZE,
                    },
                    timeout=300,
                )
                resp.raise_for_status()
                imgs_b64 += resp.json().get("images", [])

            if len(imgs_b64) != BATCHES * BATCH_SIZE:
                raise RuntimeError("webui ghosted some images 🤨")

            imgs = [strip_bg(Image.open(BytesIO(base64.b64decode(b)))) for b in imgs_b64]
            buff = BytesIO(); grid(imgs, BATCHES, BATCH_SIZE).save(buff, "WEBP"); buff.seek(0)
            yield comment, _promptsafe(prompt), buff
