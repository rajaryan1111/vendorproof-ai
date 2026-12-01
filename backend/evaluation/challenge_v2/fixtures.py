"""Render local, deterministic sample PDFs. No files or external data are needed."""

import random

import pymupdf


def make_pdf(pages):
    with pymupdf.open() as result:
        for medium, transcript in pages:
            with pymupdf.open() as draft:
                page = draft.new_page(width=540, height=720)
                if transcript:
                    page.insert_text((38, 66), transcript, fontsize=14)
                if medium in {"native", "blank"}:
                    result.insert_pdf(draft)
                    continue
                if medium == "noisy":
                    rng = random.Random(71)
                    for _ in range(100):
                        x, y = rng.randrange(36, 360), rng.randrange(50, 117)
                        page.draw_line((x, y), (x + 2, y + 1), color=(0.5,) * 3)
                scale = {"low": 0.64, "noisy": 0.8}.get(medium, 1.6)
                image = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
                angle = {"scan90": 90, "scan180": 180, "scan270": 270}.get(medium, 0)
                width, height = (720, 540) if angle in (90, 270) else (540, 720)
                out = result.new_page(width=width, height=height)
                out.insert_image(out.rect, stream=image.tobytes("png"), rotate=angle)
                if medium == "metadata90":
                    out.set_rotation(90)
        return result.tobytes(no_new_id=True)
