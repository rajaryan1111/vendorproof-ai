import csv
import io
import re
import subprocess
from time import monotonic

import pymupdf

from .limits import MAX_BYTES, MAX_PAGES, MAX_RASTER_PAGES
from .schema import TABLE_HEADER, TITLES, Page, Segment


class ProcessingError(Exception):
    """Only stable codes may cross the worker boundary."""


def ocr(page, language, clip=None, angle=0, timeout: float = 15):
    if not re.fullmatch("[a-zA-Z_]{2,24}(?:[+][a-zA-Z_]{2,24}){0,2}", language):
        raise ProcessingError("ocr_language_invalid")
    scale = min(2.5, 2200 / max(page.rect.width, page.rect.height, 1))
    transform = pymupdf.Matrix(scale, scale).prerotate(angle)
    pix = page.get_pixmap(
        clip=clip,
        matrix=transform,
        colorspace=pymupdf.csGRAY,
        alpha=False,
    )
    try:
        result = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", language, "--psm", "6", "tsv"],
            input=pix.tobytes("png"),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=True,
        )
    except FileNotFoundError:
        raise ProcessingError("ocr_unavailable") from None
    except subprocess.TimeoutExpired:
        raise ProcessingError("ocr_timeout") from None
    except subprocess.CalledProcessError:
        raise ProcessingError("ocr_failed") from None
    groups = {}
    for r in csv.DictReader(
        io.StringIO(result.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if r["level"] == "5" and r["text"].strip():
            groups.setdefault((r["block_num"], r["par_num"], r["line_num"]), []).append(
                r
            )
    lines = []
    for words in groups.values():
        boxes = [
            (int(w["left"]), int(w["top"]), int(w["width"]), int(w["height"]))
            for w in words
        ]
        bbox = pymupdf.Rect(
            (pix.x + min(b[0] for b in boxes)),
            (pix.y + min(b[1] for b in boxes)),
            (pix.x + max(b[0] + b[2] for b in boxes)),
            (pix.y + max(b[1] + b[3] for b in boxes)),
        )
        original = bbox * ~transform
        lines.append(
            Segment(
                text=" ".join(w["text"] for w in words),
                method="ocr",
                bbox=(original.x0, original.y0, original.x1, original.y1),
                confidence=sum(float(w["conf"]) for w in words) / len(words),
            )
        )
    return lines


def read_pages(data, language):
    pages = []
    if len(data) > MAX_BYTES:
        raise ProcessingError("unsupported_pdf")
    raster_pages = 0
    total = 0
    # Bound extra OCR work across the whole document. A known heading must corroborate rotation.
    rotation_budget = 3
    headings = {title for titles in TITLES.values() for title in titles}
    deadline = monotonic() + 65
    failures = 0

    def read_region(page, clip=None, angle=0):
        nonlocal failures
        left = deadline - monotonic()
        if left < 1 or failures >= 2:
            raise ProcessingError("ocr_budget_exhausted")
        try:
            return ocr(page, language, clip, angle, min(left, 15))
        except ProcessingError as exc:
            if str(exc) == "ocr_timeout":
                failures += 1
            raise

    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass or not 1 <= len(pdf) <= MAX_PAGES:
                raise ProcessingError("unsupported_pdf")
            for number in range(1, len(pdf) + 1):
                page = pdf.load_page(number - 1)
                extracted = page.get_text("text", sort=True)
                if not isinstance(extracted, str):
                    raise ProcessingError("pdf_read_failed")
                if any(TABLE_HEADER.fullmatch(line) for line in extracted.splitlines()):
                    # Reading-order reconstruction can erase a separator between two values.
                    # Keep literal spacing when both readings agree on every line and word.
                    literal = page.get_text("text", sort=False)
                    if isinstance(literal, str) and [
                        line.split() for line in literal.splitlines()
                    ] == [line.split() for line in extracted.splitlines()]:
                        extracted = literal
                text = extracted.strip()
                segments = (
                    [Segment(method="native", text=text, confidence=None)]
                    if text
                    else []
                )
                warning = None
                try:
                    if sum(ch.isalnum() for ch in text) < 12 or text.count(
                        "\ufffd"
                    ) > max(1, len(text) // 10):
                        if (
                            not text
                            and not page.get_contents()
                            and not page.first_annot
                        ):
                            pages.append(
                                Page(
                                    number=number,
                                    segments=[],
                                    characters=0,
                                    words=0,
                                    warning="unreadable_page",
                                )
                            )
                            continue
                        raster_pages += 1
                        if raster_pages > MAX_RASTER_PAGES:
                            raise ProcessingError("ocr_page_limit")
                        extra = read_region(page)
                        if (
                            not text
                            and extra
                            and not any(s.text.casefold() in headings for s in extra)
                            and sum(s.confidence or 0 for s in extra) / len(extra) < 75
                        ):
                            for angle in (90, 270, 180):
                                if not rotation_budget:
                                    break
                                rotation_budget -= 1
                                retry = read_region(page, angle=angle)
                                if any(s.text.casefold() in headings for s in retry):
                                    extra = retry
                                    break
                        segments += extra
                        if not extra:
                            warning = "unreadable_page" if not text else "sparse_text"
                    elif images := page.get_image_info():
                        # Preserve searchable text. OCR substantial image regions only.
                        regions = [
                            pymupdf.Rect(im["bbox"]) * page.rotation_matrix & page.rect
                            for im in images
                        ]
                        substantial = [
                            box
                            for box in regions
                            if box.get_area() > 0.12 * page.rect.get_area()
                        ]
                        if len(substantial) > 4:
                            warning = "image_region_limit"
                        elif not substantial:
                            warning = "mixed_page_native_only"
                        if substantial:
                            raster_pages += 1
                            if raster_pages > MAX_RASTER_PAGES:
                                raise ProcessingError("ocr_page_limit")
                        for box in substantial[:4]:
                            lines = read_region(page, box)
                            segments.extend(lines)
                            if not lines:
                                warning = "unreadable_image_region"
                except ProcessingError as exc:
                    if str(exc) not in {"ocr_timeout", "ocr_budget_exhausted"}:
                        raise
                    warning = str(exc)
                words = sum(len(s.text.split()) for s in segments)
                chars = sum(len(s.text) for s in segments)
                total += chars
                if total > 200000:
                    raise ProcessingError("text_limit")
                pages.append(
                    Page(
                        number=number,
                        segments=segments,
                        characters=chars,
                        words=words,
                        warning=warning,
                    )
                )
    except ProcessingError:
        raise
    except Exception as exc:
        raise ProcessingError("pdf_read_failed") from exc
    return pages
