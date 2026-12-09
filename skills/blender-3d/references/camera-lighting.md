# Camera and lighting for product and brand work (Blender)

Studio reference written for this library (techniques are standard cinematography; numbers are starting points, then judge the render).

## Lenses (35 mm-equivalent focal length)
| Lens | Use | Notes |
|---|---|---|
| 18–24 mm | Environments, architecture, "big" hero reveals | Distorts close objects: keep products away from frame edges |
| 35 mm | Context shots, product in a scene | Natural, slightly wide |
| 50 mm | Default product and logo | Little distortion; our scripts default here |
| 85–105 mm | Packshots, cosmetics, bottles, jewellery | Flattering, compresses background; move the camera back |
| 135 mm+ | Details, macro feel, background compression | Shallow DoF looks expensive; needs distance |

## Framing
- Rule of thirds or dead centre (symmetry for luxury/tech logos). Leave lead room in the direction of motion.
- Camera height: slightly above the product's centre for packaging (shows the top), at eye level for bottles, low angle for "heroic".
- Keep 9:16 crops in mind: frame wide enough that a 9:16 and 1:1 crop still hold the product (safe zones from motion-craft).
- Horizon level unless the tilt is the idea.

## Camera moves (one per shot)
| Move | Feel | Blender | Timing |
|---|---|---|---|
| Slow push-in (dolly) | Focus, importance | animate camera along view axis 5–15% | 3–6 s, ease in-out |
| Orbit / turntable | Show the whole product | parent to an empty, rotate 30–360° | 360° in 6–10 s for loops (linear); partial orbits ease |
| Pedestal (up/down) | Reveal | camera Z, target constant | 2–4 s |
| Rack focus | Shift attention | animate DoF focus distance | 0.6–1.2 s |
| Whip | Energy, transition | fast rotation + motion blur | 6–10 frames |
Avoid stacking moves (orbit + zoom + tilt reads as amateur). Add subtle noise to handheld only when the brief is documentary.

## Depth of field
Enable on the camera, focus object = product, f-stop 2.8–5.6 for packshots (Cycles is physically based: smaller scenes need lower f-stops to show blur). Check the whole product label is sharp.

## Lighting setups
| Setup | Recipe | Use |
|---|---|---|
| Three-point (default in `bl_common.three_point_lights`) | Key 45° side/above, fill opposite at ~30–50% of key, rim behind for edge | General product and logo |
| Softbox packshot | Large area lights (size 2–4 m) left and right, top light; white/grey world | E-commerce, cosmetics: soft even highlights |
| Strip lights for glossy | Tall thin area lights beside the object, black world | Bottles, phones, cars: clean long reflections define the shape |
| Rim-only / dark | Two strong rims, no fill, black background | Dramatic tech/luxury, logo stings |
| HDRI | World texture from a CC0 HDRI (Poly Haven), rotate for highlight placement; add a key area light for control | Realistic reflections, outdoor/indoor context |
| Volumetric beams | World/volume scatter density 0.01–0.05 + spot light | Mood, concerts, gaming |

Colour temperature: warm key (3200–4500 K look, `#ffd9b0`), cool rim (`#b0d0ff`) for separation; or brand accent as rim (our scripts' `--accent`).
Light power in Blender is in watts and scale-dependent: if the render is too dark, check scene scale before cranking power.

## Materials that read well on camera
- Real-world roughness rarely 0: glass 0.0–0.05, plastic 0.3–0.5, brushed metal 0.25–0.4, paper 0.7+.
- Add bevels (our `demo_object` uses 0.06): perfectly sharp edges look CG.
- Use real PBR sets (`fetch_ambientcg.py`, CC0) over flat colours for surfaces and floors.

## Render checklist
- Cycles samples 64–256 with OIDN denoise; 1080p preview at 25% resolution first.
- Motion blur on for moving shots (shutter 0.5).
- Colour management: AgX (Blender 4+) "Base" or "Punchy"; don't clip whites on the logo.
- Look at the frame (contact sheet), score it, fix anything under 8/10 (motion-craft).
