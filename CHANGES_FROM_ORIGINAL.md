# Changes from the original `D:\polemaster_mcp\` source

Minor sanitisation for public release. Nothing functionally material has changed — the MCP behaviour is identical.

## Files added (new)

- `README.md` — project description, prerequisites, install, usage, troubleshooting.
- `LICENSE` — MIT.
- `.gitignore` — Python + plate-solve artefacts + sample frames.
- `claude_desktop_config.example.json` — ready-to-copy MCP config with `env` block.
- `CHANGES_FROM_ORIGINAL.md` — this file.

## Files modified

### `requirements.txt`
- **Was:** full `pip freeze` output (~80 transitive dependencies pinned).
- **Now:** two direct dependencies only (`fastmcp<3.0.0`, `Pillow`). pip resolves the rest. This makes the repo portable across Python versions and easier for contributors to install.

### `annotator.py`
Two small changes:

1. **Docstring header:** the original had a stray `?` where an em-dash had been mangled by a prior encoding round-trip. Fixed to `—`.
2. **Font loading made cross-platform:** the original hardcoded `C:/Windows/Fonts/arial.ttf` with a PIL-default fallback. Replaced with a `_load_font()` helper that tries common Windows / Linux / macOS font paths before falling back to the PIL default. Pure quality-of-life for non-Windows users; behaviour on your AstroNUC is unchanged.

## Files copied unchanged

- `polemaster_mcp.py` — already used env vars (`ASTAP_PATH`, `POLEMASTER_FRAMES`) with sensible defaults. No hardcoded secrets. No changes needed.
- `star_catalog.py` — static catalogue data. No changes needed.

## Files deliberately excluded

- `__pycache__/` — gitignored.
- `annotator.py.bak` — deleted pre-publish (an old working copy, not needed).
- `.venv/` — gitignored (users create their own).
