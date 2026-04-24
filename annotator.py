"""
annotator.py — Annotate a PoleMaster BMP frame with WCS-projected star positions.
"""

import math
import os
from pathlib import Path
from typing import Optional

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from star_catalog import SOUTH_POLE_STARS


def _load_font(size):
    """Try a few common system font paths; fall back to PIL default."""
    candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for fp in candidates:
        try:
            return ImageFont.truetype(fp, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def _parse_wcs(wcs_path):
    keywords = {}
    try:
        with open(wcs_path, "r", encoding="ascii", errors="replace") as f:
            raw = f.read().replace("\n", "").replace("\r", "")
        # FITS headers are fixed-width 80-char records
        records = [raw[i:i+80] for i in range(0, len(raw), 80)]
        for line in records:
            if line.startswith("END") or "=" not in line[:9]:
                continue
            key = line[:8].strip()
            rest = line[9:]
            value_part = rest.split("/")[0].strip()
            try:
                keywords[key] = float(value_part)
            except ValueError:
                keywords[key] = value_part.strip().strip("'").strip()
    except OSError:
        return None
    required = {"CRVAL1", "CRVAL2", "CRPIX1", "CRPIX2", "CD1_1", "CD1_2", "CD2_1", "CD2_2"}
    if not required.issubset(keywords):
        return None
    return keywords

def _sky_to_pixel(ra_deg, dec_deg, wcs):
    ra0 = math.radians(wcs["CRVAL1"])
    dec0 = math.radians(wcs["CRVAL2"])
    ra = math.radians(ra_deg)
    dec = math.radians(dec_deg)
    cosc = math.sin(dec0)*math.sin(dec) + math.cos(dec0)*math.cos(dec)*math.cos(ra - ra0)
    if abs(cosc) < 1e-10:
        raise ValueError("Star behind projection plane")
    xi  = math.cos(dec)*math.sin(ra - ra0) / cosc
    eta = (math.cos(dec0)*math.sin(dec) - math.sin(dec0)*math.cos(dec)*math.cos(ra - ra0)) / cosc
    xi_deg  = math.degrees(xi)
    eta_deg = math.degrees(eta)
    cd11, cd12 = wcs["CD1_1"], wcs["CD1_2"]
    cd21, cd22 = wcs["CD2_1"], wcs["CD2_2"]
    det = cd11*cd22 - cd12*cd21
    if abs(det) < 1e-30:
        raise ValueError("Singular CD matrix")
    inv11 = cd22/det; inv12 = -cd12/det
    inv21 = -cd21/det; inv22 = cd11/det
    dx = inv11*xi_deg + inv12*eta_deg
    dy = inv21*xi_deg + inv22*eta_deg
    col = wcs["CRPIX1"] + dx
    row = wcs["CRPIX2"] - dy
    return col, row

ROLE_COLOURS = {"pole_star": "#FF4444", "pattern": "#44FF44", "reference": "#FFAA00"}
CIRCLE_RADIUS = {"pole_star": 18, "pattern": 12, "reference": 8}

def annotate_frame(image_path, wcs_path, output_path, roles=None):
    if not PIL_AVAILABLE:
        return {"success": False, "output_path": None, "annotated_count": 0,
                "skipped_count": 0, "message": "Pillow not installed."}
    if roles is None:
        roles = ["pole_star", "pattern", "reference"]
    wcs = _parse_wcs(wcs_path)
    if wcs is None:
        return {"success": False, "output_path": None, "annotated_count": 0,
                "skipped_count": 0, "message": f"Failed to parse WCS: {wcs_path}"}
    try:
        img = Image.open(image_path).convert("RGB")
    except OSError as e:
        return {"success": False, "output_path": None, "annotated_count": 0,
                "skipped_count": 0, "message": f"Cannot open image: {e}"}
    width, height = img.size
    draw = ImageDraw.Draw(img)
    font = _load_font(14)
    font_small = _load_font(11)
    annotated = 0; skipped = 0
    for star in [s for s in SOUTH_POLE_STARS if s["role"] in roles]:
        try:
            col, row = _sky_to_pixel(star["ra_deg"], star["dec_deg"], wcs)
        except ValueError:
            skipped += 1; continue
        margin = 30
        if not (margin <= col <= width-margin and margin <= row <= height-margin):
            skipped += 1; continue
        col, row = int(round(col)), int(round(row))
        colour = ROLE_COLOURS.get(star["role"], "#FFFFFF")
        radius = CIRCLE_RADIUS.get(star["role"], 10)
        draw.ellipse([col-radius, row-radius, col+radius, row+radius], outline=colour, width=2)
        if star["role"] == "pole_star":
            draw.line([col-radius*2, row, col+radius*2, row], fill=colour, width=1)
            draw.line([col, row-radius*2, col, row+radius*2], fill=colour, width=1)
        label = f"* {star['name']} (mag {star['magnitude']})" if star["role"] == "pole_star" else star["name"]
        draw.text((col+radius+4, row-7), label, fill=colour, font=font if star["role"]=="pole_star" else font_small)
        annotated += 1
    legend_y = 10
    draw.text((10, legend_y),      "* Pole star (Sigma Oct)", fill=ROLE_COLOURS["pole_star"], font=font_small)
    draw.text((10, legend_y + 18), "* Pattern stars",          fill=ROLE_COLOURS["pattern"],  font=font_small)
    draw.text((10, legend_y + 36), "* Reference stars",        fill=ROLE_COLOURS["reference"],font=font_small)
    try:
        img.save(output_path, "PNG")
    except OSError as e:
        return {"success": False, "output_path": None, "annotated_count": annotated,
                "skipped_count": skipped, "message": f"Cannot save: {e}"}
    return {"success": True, "output_path": output_path, "annotated_count": annotated,
            "skipped_count": skipped, "message": f"Annotated {annotated} stars on {Path(output_path).name}"}
