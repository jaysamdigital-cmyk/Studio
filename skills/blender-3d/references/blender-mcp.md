# Blender MCP (live control of a desktop Blender)

Project: https://github.com/ahujasid/blender-mcp (PyPI: `mcp-for-blender`, formerly `blender-mcp`). Licence **GPL-3.0**: fine to use as a tool; don't copy its code into our proprietary deliverables.
Evaluated 2026-12-09 from its README.

## Install (on a partner's workstation, not the cloud)
1. Install uv (official installer, not `pip install uv`).
2. `uvx mcp-for-blender install-addon` → in Blender: Edit → Preferences → Add-ons → enable **MCP for Blender** → in the 3D view sidebar (N) click *Connect*.
3. Register with Claude Code, with telemetry off and safe mode on:
   ```bash
   claude mcp add blender --env DISABLE_TELEMETRY=true --env BLENDER_MCP_SAFE_MODE=1 -- uvx mcp-for-blender
   ```
4. Only one MCP client may connect at a time (Claude Desktop *or* Claude Code).

## What it gives Claude
Scene inspection, object/material creation, viewport screenshots, `execute_blender_code` (arbitrary bpy), Poly Haven assets (CC0 HDRIs/textures/models), Sketchfab and Poly Pizza downloads, optional AI 3D generation (Hyper3D Rodin, Meshy, Tripo, Hunyuan3D; these need keys or the vendor's paid "premium" tier).

## Risk notes
- `execute_blender_code` runs any Python on the host machine. **Keep `BLENDER_MCP_SAFE_MODE=1`**, which blocks file/network/process access in generated code, and save the .blend before sessions.
- Anonymous usage telemetry is on by default; `DISABLE_TELEMETRY=true` switches it off. Never opt in to content telemetry for client work (it would upload prompts, screenshots and scene data).
- Check licences of downloaded Sketchfab models per asset (many are CC-BY, need credit, or are non-commercial).

## When to use which
- Exploratory art direction with a person watching: MCP.
- Reproducible deliverables, batch work, or no GUI: headless `blender_studio.py` (also works in cloud sessions).
- A good hybrid: explore with MCP, then ask Claude to turn the final scene into a headless script saved in the client project.
