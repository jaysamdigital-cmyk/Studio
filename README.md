# Studio: agency skills for Claude Code

A private library of tested Claude Code skills for running a full-service creative and digital marketing agency: 3D, motion, video, audio, design, web, Cloudflare, SEO, ads, analytics, social, lead generation and business operations.

Each skill is a folder under `skills/` with a `SKILL.md` (what it does and when Claude should use it), scripts, templates and references. Everything uses free/open-source tools unless noted.

## Install
**As a plugin marketplace** (inside Claude Code; needs GitHub access to this private repo):
```
/plugin install studio-creative --marketplace jaysamdigital-cmyk/studio
/plugin install studio-design --marketplace jaysamdigital-cmyk/studio
/plugin install studio-web --marketplace jaysamdigital-cmyk/studio
/plugin install studio-marketing --marketplace jaysamdigital-cmyk/studio
/plugin install studio-business --marketplace jaysamdigital-cmyk/studio
/plugin install studio-motion-library --marketplace jaysamdigital-cmyk/studio
```
On older Claude Code: `/plugin marketplace add jaysamdigital-cmyk/studio` first, then `/plugin install studio-creative@studio`.

**Or symlink into your skills folder** after cloning:
```bash
git clone https://github.com/jaysamdigital-cmyk/Studio.git && cd Studio
bash scripts/install.sh                 # ~/.claude/skills, all projects
bash scripts/install.sh --project ../client-site   # one project only
bash scripts/check-deps.sh              # what's installed / missing (installs nothing)
bash tests/run_all.sh                   # smoke-test every skill (add --full for renders)
```

## Where things are
| File | Purpose |
|---|---|
| [CATALOG.md](CATALOG.md) | Every skill: what it does, status, test status, dependencies |
| [PROGRESS.md](PROGRESS.md) | Session log and tracker: what was done, what's next |
| [BACKLOG.md](BACKLOG.md) | Research backlog, prioritised |
| [CLAUDE.md](CLAUDE.md) | Agency rules Claude follows in every session |
| [third_party/README.md](third_party/README.md) | 31 vetted MIT motion, After Effects, shader and three.js skills |
| [docs/ecosystem.md](docs/ecosystem.md) | External repos, MCP servers and tools with licence/security evaluation |
| `.claude-plugin/marketplace.json` | Plugin grouping |

## Related repo
[JasonLP1994/Motion-Studio](https://github.com/JasonLP1994/Motion-Studio) is the motion department for larger Remotion jobs. See docs/ecosystem.md for its licence warning (`mia-motion-graphics` must not be copied).
