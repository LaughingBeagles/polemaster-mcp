"""
polemaster_mcp.py — PoleMaster plate-solve helper MCP server.
Tools: pm_check_setup, pm_solve_frame, pm_annotate_frame, pm_get_pattern_stars
"""

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

ASTAP_EXE = os.environ.get("ASTAP_PATH", r"C:\Program Files\astap\astap.exe")
ASTAP_DIR = str(Path(ASTAP_EXE).parent)
FRAMES_DIR = os.environ.get("POLEMASTER_FRAMES", r"D:\PoleMaster_Frames")

mcp = FastMCP("polemaster_mcp")

# ── Tool 1: pm_check_setup ──────────────────────────────────────────────────

@mcp.tool(name="pm_check_setup", annotations={"readOnlyHint": True, "destructiveHint": False})
def pm_check_setup() -> str:
    """Verify ASTAP executable, star databases, and PoleMaster frames directory."""
    lines = ["=== PoleMaster MCP Setup Check ===", ""]
    astap_path = Path(ASTAP_EXE)
    if astap_path.exists():
        lines.append(f"[OK] ASTAP found: {ASTAP_EXE}")
        try:
            r = subprocess.run([ASTAP_EXE, "-h"], capture_output=True, text=True, timeout=10)
            out = (r.stdout + r.stderr)[:300]
            vline = next((l for l in out.splitlines() if "astap" in l.lower()), None)
            if vline:
                lines.append(f"     Version: {vline.strip()}")
        except Exception as e:
            lines.append(f"     (Version query failed: {e})")
    else:
        lines.append(f"[FAIL] ASTAP not found: {ASTAP_EXE}")
    lines.append("")
    astap_dir = Path(ASTAP_DIR)
    found_wide = False
    for label, pattern in [("W08 (wide-field)", "w08*"), ("G17 (narrow-field)", "g17*"), ("G05 (wide-field alt)", "g05*")]:
        files = list(astap_dir.glob(pattern))
        status = f"[OK] {label}: {len(files)} file(s)" if files else f"[--] {label}: not found"
        lines.append(status)
        if files and ("W08" in label or "G05" in label):
            found_wide = True
    if not found_wide:
        lines.append("\n[WARN] No wide-field database found — PoleMaster plate solving needs W08 or G05.")
    lines.append("")
    frames = Path(FRAMES_DIR)
    if frames.exists():
        bmp_count = len(list(frames.glob("*.bmp"))) + len(list(frames.glob("*.BMP")))
        lines.append(f"[OK] Frames directory: {FRAMES_DIR} ({bmp_count} BMP files)")
    else:
        try:
            frames.mkdir(parents=True, exist_ok=True)
            lines.append(f"[OK] Frames directory created: {FRAMES_DIR}")
        except Exception as e:
            lines.append(f"[FAIL] Cannot create frames directory: {e}")
    lines.append("\nSetup check complete.")
    return "\n".join(lines)

# ── Tool 2: pm_solve_frame ──────────────────────────────────────────────────

@mcp.tool(name="pm_solve_frame", annotations={"readOnlyHint": True, "destructiveHint": False})
def pm_solve_frame(
    file_path: str,
    ra_hint: float = 21.147,
    dec_hint: float = -89.0,
    fov_hint: float = 11.0,
    search_radius: float = 15.0,
) -> str:
    """
    Plate-solve a PoleMaster BMP frame using ASTAP CLI.
    Writes a .wcs sidecar file alongside the image. Call pm_annotate_frame after.

    Args:
        file_path: Full path to the PoleMaster BMP.
        ra_hint: RA hint in decimal hours (default 21.147 = Sigma Oct direction).
        dec_hint: Dec hint in degrees (default -89).
        fov_hint: FOV in degrees (default 11 for PoleMaster).
        search_radius: ASTAP search radius in degrees (default 15).
    """
    fp = Path(file_path)
    if not fp.exists():
        return json.dumps({"success": False, "message": f"File not found: {file_path}"}, indent=2)
    spd = 90.0 + dec_hint
    cmd = [ASTAP_EXE, "-f", str(fp), "-ra", str(ra_hint), "-spd", str(round(spd, 4)),
           "-r", str(search_radius), "-fov", str(fov_hint), "-z", "0", "-wcs", "-log"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return json.dumps({"success": False, "message": "ASTAP timed out (120s). Try larger search_radius."}, indent=2)
    except FileNotFoundError:
        return json.dumps({"success": False, "message": f"ASTAP not found: {ASTAP_EXE}. Run pm_check_setup."}, indent=2)
    wcs_path = fp.with_suffix(".wcs")
    ini_path = fp.with_suffix(".ini")
    solved = False
    wcs_keywords = {}
    if ini_path.exists():
        ini_text = ini_path.read_text(errors="replace")
        solved = "PLTSOLVD= T" in ini_text or "PLTSOLVD=T" in ini_text
    if wcs_path.exists():
        with open(wcs_path, errors="replace") as wf:
            for line in wf:
                if "=" in line:
                    k, _, rest = line.partition("=")
                    wcs_keywords[k.strip()] = rest.split("/")[0].strip()
        if wcs_keywords.get("PLTSOLVD", "").strip().startswith("T"):
            solved = True
    if not solved:
        debug = (result.stdout + result.stderr).strip().splitlines()[-20:]
        return json.dumps({"success": False, "message": "Plate solve FAILED.",
                           "astap_output": "\n".join(debug),
                           "hint": "Check W08 installed (pm_check_setup), image focus, or increase search_radius."}, indent=2)
    def _f(k):
        try: return float(wcs_keywords.get(k, ""))
        except: return None
    crval1 = _f("CRVAL1"); crval2 = _f("CRVAL2")
    cd11 = _f("CD1_1"); cd12 = _f("CD1_2")
    scale = round(math.sqrt(cd11**2 + cd12**2) * 3600, 3) if cd11 and cd12 else None
    rotation = round(math.degrees(math.atan2(cd12, cd11)), 2) if cd11 and cd12 else None
    return json.dumps({"success": True, "file_path": str(fp), "wcs_path": str(wcs_path),
                       "centre_ra_deg": round(crval1, 6) if crval1 else None,
                       "centre_dec_deg": round(crval2, 6) if crval2 else None,
                       "image_scale_arcsec_per_pixel": scale, "rotation_deg": rotation,
                       "message": "Solve SUCCESS. Now call pm_annotate_frame."}, indent=2)

# ── Tool 3: pm_annotate_frame ───────────────────────────────────────────────

@mcp.tool(name="pm_annotate_frame", annotations={"readOnlyHint": False, "destructiveHint": False})
def pm_annotate_frame(image_path: str, output_path: Optional[str] = None,
                      roles: Optional[str] = "pole_star,pattern,reference") -> str:
    """
    Annotate a plate-solved PoleMaster frame with Sigma Octantis and pattern stars.
    Requires the .wcs sidecar from pm_solve_frame. Writes an annotated PNG.

    Args:
        image_path: Path to original PoleMaster BMP (.wcs must be alongside it).
        output_path: Output PNG path (default: <stem>_annotated.png in same dir).
        roles: Comma-separated roles: pole_star, pattern, reference (default: all).
    """
    ip = Path(image_path)
    if not ip.exists():
        return json.dumps({"success": False, "message": f"Image not found: {image_path}"}, indent=2)
    wcs_path = str(ip.with_suffix(".wcs"))
    if not Path(wcs_path).exists():
        return json.dumps({"success": False,
                           "message": f"WCS not found: {wcs_path}\nRun pm_solve_frame first."}, indent=2)
    if output_path is None:
        output_path = str(ip.parent / (ip.stem + "_annotated.png"))
    role_list = [r.strip() for r in (roles or "pole_star,pattern,reference").split(",")]
    sys.path.insert(0, str(Path(__file__).parent))
    from annotator import annotate_frame
    result = annotate_frame(str(ip), wcs_path, output_path, role_list)
    return json.dumps(result, indent=2)

# ── Tool 4: pm_get_pattern_stars ────────────────────────────────────────────

@mcp.tool(name="pm_get_pattern_stars", annotations={"readOnlyHint": True, "destructiveHint": False})
def pm_get_pattern_stars(roles: Optional[str] = "pole_star,pattern",
                         max_magnitude: float = 7.0) -> str:
    """
    Return catalog data for stars near the South Celestial Pole.

    Args:
        roles: Comma-separated roles (pole_star, pattern, reference). Default: pole_star,pattern.
        max_magnitude: Only return stars brighter than this. Default 7.0.
    """
    sys.path.insert(0, str(Path(__file__).parent))
    from star_catalog import SOUTH_POLE_STARS
    role_list = [r.strip() for r in (roles or "pole_star,pattern").split(",")]
    stars = sorted([s for s in SOUTH_POLE_STARS if s["role"] in role_list and s["magnitude"] <= max_magnitude],
                   key=lambda s: s["magnitude"])
    def hms(deg):
        h = deg/15; hh = int(h); m = int((h-hh)*60); s = ((h-hh)*60-m)*60
        return f"{hh:02d}h {m:02d}m {s:05.2f}s"
    def dms(deg):
        sgn = "-" if deg < 0 else "+"; d = abs(deg); dd = int(d)
        m = int((d-dd)*60); s = ((d-dd)*60-m)*60
        return f"{sgn}{dd:02d}d {m:02d}m {s:05.2f}s"
    return json.dumps({"count": len(stars), "filter": {"roles": role_list, "max_magnitude": max_magnitude},
                       "stars": [{"name": s["name"], "ra_deg": s["ra_deg"], "dec_deg": s["dec_deg"],
                                  "ra_hms": hms(s["ra_deg"]), "dec_dms": dms(s["dec_deg"]),
                                  "magnitude": s["magnitude"], "role": s["role"], "notes": s["notes"]}
                                 for s in stars]}, indent=2)

if __name__ == "__main__":
    mcp.run(transport="stdio")