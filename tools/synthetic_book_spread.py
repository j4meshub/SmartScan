"""生成无业务数据的双页扫书样本，在本机先用生产算法验证书脊。"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from services.worker.app.book import split_book_spread


def synthetic_spread() -> bytes:
    image = Image.new("RGB", (1800, 1180), (30, 33, 37))
    d = ImageDraw.Draw(image)
    for i in (0, 1):
        x = 95 + i * 821
        d.rectangle((x, 70, x + 788, 1110), fill=(249, 248, 241))
        d.text(
            (x + 65, 175), f"SMARTSCAN TEST {i + 1}", font=ImageFont.load_default(57), fill="black"
        )
        d.line((x + 67, 270, x + 715, 270), fill="#515969", width=3)
        d.text(
            (x + 67, 319), "Synthetic book sample", font=ImageFont.load_default(39), fill="black"
        )
        for row in range(7):
            d.line(
                (x + 67, 445 + row * 60, x + 716 - (row % 3) * 48, 445 + row * 60),
                fill="#4a5562",
                width=4,
            )
        d.text(
            (x + 389, 1020), str(12 + i), font=ImageFont.load_default(54), anchor="mm", fill="black"
        )
    output = io.BytesIO()
    image.save(output, format="PNG")
    raw = output.getvalue()
    with Image.open(io.BytesIO(raw)) as saved:
        result = split_book_spread(saved, reading_order="left_to_right")
    if not result.split_detected or [page.side for page in result.pages] != ["left", "right"]:
        raise ValueError("本机双页拆分预检未通过")
    return raw


if __name__ == "__main__":
    payload = synthetic_spread()
    path = (
        Path(__file__).resolve().parents[1]
        / ".smartscan-offline-transfer"
        / "SmartScan-Book-12-13.png"
    )
    path.parent.mkdir(exist_ok=True)
    with path.open("xb") as output:
        output.write(payload)
    print(path, len(payload), hashlib.sha256(payload).hexdigest())
