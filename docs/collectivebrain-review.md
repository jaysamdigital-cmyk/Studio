# Collective Brain skills catalogue review (2026-12-10)

Source: https://collectivebrain.de/en/skills/ (128 skills, 8 categories, curated by Collective Brain, Hamburg). Reviewed every entry's page for its real source and licence, then vetted the agency-relevant ones like every other import (licence, scripts, network calls, injected instructions).

## Findings

- **18 "CB CUSTOM" skills** (the German-market SEO set, Figma to Code, security check, GPT/Gem converters) are hosted on collectivebrain.de with **no licence**, so they can't be redistributed in this repo. They also tell the agent to **fetch collectivebrain.de knowledge-base pages on every run** (remote text that can change at any time) and to end client deliverables with **"Created with the SEO skills by Collective Brain"**. Not adopted. Their audit structures are standard practice; useful parts are rewritten in our own words inside our skills (local SEO pack: six local pillars, scorecard, top-5 fixes by impact/effort, review strategy, citation list).
- **Community and vendor skills** come from GitHub (Emil Kowalski, Cloudflare, Addy Osmani, Vercel, Anthropic, Supabase, Microsoft, Google, Matt Pocock…). 48 agency-relevant ones with MIT/Apache licences were imported unmodified into `third_party/skills/` (see third_party/README.md, wave 4).
- Most of the rest are general software-engineering or vendor-specific tools (Azure, Lark, Expo, Turborepo, TypeScript…), not needed for agency work. Listed below so a future session can revisit them.

| Skill | Type | Licence | Source | Decision |
|---|---|---|---|---|
| planning-and-task-breakdown | COMMUNITY | MIT | https://github.com/addyosmani/agent-skills | not needed now (general dev / vendor-specific) |
| wrangler | COMMUNITY | Apache-2.0 | https://github.com/cloudflare/skills | **imported** as `wrangler` |
| typesafe-ai | COMMUNITY | MIT | https://github.com/typesafe-ai/skills | not needed now (general dev / vendor-specific) |
| firebase-hosting-basics | COMMUNITY | Apache-2.0 | https://github.com/firebase/agent-skills | not needed now (general dev / vendor-specific) |
| stripe-best-practices | COMMUNITY | MIT | https://github.com/stripe/ai | not needed now (general dev / vendor-specific) |
| skill-portieren | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| design-design-critique | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `design-critique` |
| design-accessibility-review | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `accessibility-review` |
| design-ux-copy | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `ux-copy` |
| design-research-synthesis | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `research-synthesis` |
| design-design-handoff | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `design-handoff` |
| design-design-system | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `design-system` |
| design-user-research | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `user-research` |
| anthropic-frontend-design | ANTHROPIC | - | https://github.com/anthropics/skills | **imported** as `frontend-design` |
| vercel-web-design-guidelines | COMMUNITY | - | https://github.com/vercel-labs/agent-skills | **imported** as `web-design-guidelines` |
| figma-to-code | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| theme-factory | ANTHROPIC | - | https://github.com/anthropics/skills | **imported** as `theme-factory` |
| ux-flow-wireframer | COMMUNITY | - |  | not imported: no public source/licence shown |
| emil-design-eng | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `emil-design-eng` |
| review-animations | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `review-animations` |
| apple-design | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `apple-design` |
| animation-vocabulary | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `animation-vocabulary` |
| animate | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `animate` |
| emilkowalski-prototype | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `prototype` |
| brand-voice-enforcement | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `brand-voice-enforcement` |
| brand-voice-guideline-generation | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `guideline-generation` |
| brand-voice-discover-brand | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `discover-brand` |
| marketing-brand-review | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `brand-review` |
| anthropic-brand-guidelines | ANTHROPIC | - | https://github.com/anthropics/skills | not imported: Anthropic's own brand |
| brandkit | COMMUNITY | - |  | not imported: no public source/licence shown |
| vercel-react-best-practices | COMMUNITY | - | https://github.com/vercel-labs/agent-skills | not needed now (general dev / vendor-specific) |
| website-builder | COMMUNITY | - |  | not imported: no public source/licence shown |
| ux-research-interview-kit | COMMUNITY | - |  | not imported: no public source/licence shown |
| persona-workshop-facilitator | COMMUNITY | - |  | not imported: no public source/licence shown |
| b2b-value-proposition-mapper | COMMUNITY | - |  | not imported: no public source/licence shown |
| founder-pitch-deck-coach | COMMUNITY | - |  | not imported: no public source/licence shown |
| github-actions-sparen | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| mattpocock-grilling | COMMUNITY | MIT | https://github.com/mattpocock/skills | not needed now (general dev / vendor-specific) |
| anthropic-canvas-design | ANTHROPIC | - | https://github.com/anthropics/skills | **imported** as `canvas-design` |
| anthropic-divi-edit | COMMUNITY | - |  | not imported: no public source/licence shown |
| imagegen-frontend-mobile | COMMUNITY | - |  | not imported: no public source/licence shown |
| algorithmic-art | ANTHROPIC | - | https://github.com/anthropics/skills/tree/main/skills/algorithmic-art | **imported** as `algorithmic-art` |
| anthropic-skill-creator | ANTHROPIC | - | https://github.com/anthropics/skills | already available |
| cowork-create-cowork-plugin | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | not needed now (general dev / vendor-specific) |
| cowork-cowork-plugin-customizer | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | not needed now (general dev / vendor-specific) |
| anthropic-schedule | ANTHROPIC | - | https://github.com/anthropics/skills | not needed now (general dev / vendor-specific) |
| anthropic-setup-cowork | ANTHROPIC | - | https://github.com/anthropics/skills | not needed now (general dev / vendor-specific) |
| google-ads-analyzer | COMMUNITY | - |  | not imported: no public source/licence shown |
| vopixsounds | ? | - |  | not imported: no public source/licence shown |
| claude-api | ANTHROPIC | - | https://github.com/anthropics/skills/tree/main/skills/claude-api | already available |
| mcp-builder | ANTHROPIC | - | https://github.com/anthropics/skills/tree/main/skills/mcp-builder | not needed now (general dev / vendor-specific) |
| task-observer | COMMUNITY | - | https://github.com/rebelytics/one-skill-to-rule-them-all | not needed now (general dev / vendor-specific) |
| find-skills | COMMUNITY | MIT | https://github.com/vercel-labs/skills | not needed now (general dev / vendor-specific) |
| azure-ai | COMMUNITY | MIT | https://github.com/microsoft/azure-skills | not needed now (general dev / vendor-specific) |
| gpt-zu-skill | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| gem-zu-skill | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| security-audit | COMMUNITY | MIT | https://github.com/cloudflare/security-audit-skill | not needed now (general dev / vendor-specific) |
| superpowers | COMMUNITY | MIT | https://github.com/obra/superpowers | not needed now (general dev / vendor-specific) |
| agent-browser | COMMUNITY | Apache-2.0 | https://github.com/vercel-labs/agent-browser | not needed now (general dev / vendor-specific) |
| mattpocock-tdd | COMMUNITY | MIT | https://github.com/mattpocock/skills | not needed now (general dev / vendor-specific) |
| setup-matt-pocock-skills | COMMUNITY | MIT | https://github.com/mattpocock/skills | not needed now (general dev / vendor-specific) |
| caveman | COMMUNITY | Apache-2.0 | https://github.com/juliusbrussee/caveman | not needed now (general dev / vendor-specific) |
| typescript-advanced-types | COMMUNITY | MIT | https://github.com/wshobson/agents | not needed now (general dev / vendor-specific) |
| herdrdev-herdr | COMMUNITY | Apache-2.0 | https://github.com/herdrdev/herdr | not needed now (general dev / vendor-specific) |
| playwright-cli | COMMUNITY | Apache-2.0 | https://github.com/microsoft/playwright-cli | not needed now (general dev / vendor-specific) |
| ponytail | COMMUNITY | MIT | https://github.com/dietrichgebert/ponytail | not needed now (general dev / vendor-specific) |
| turborepo | COMMUNITY | MIT | https://github.com/vercel/turborepo | not needed now (general dev / vendor-specific) |
| google-agents-cli-publish | COMMUNITY | Apache-2.0 | https://github.com/google/agents-cli | not needed now (general dev / vendor-specific) |
| supabase-postgres-best-practices | COMMUNITY | MIT | https://github.com/supabase/agent-skills | not needed now (general dev / vendor-specific) |
| accessibility | COMMUNITY | MIT | https://github.com/addyosmani/web-quality-skills | **imported** as `accessibility` |
| fastify-best-practices | COMMUNITY | MIT | https://github.com/mcollina/skills | not needed now (general dev / vendor-specific) |
| mattpocock-handoff | COMMUNITY | MIT | https://github.com/mattpocock/skills | not needed now (general dev / vendor-specific) |
| google-agents-cli-workflow | COMMUNITY | Apache-2.0 | https://github.com/google/agents-cli | not needed now (general dev / vendor-specific) |
| code-review-and-quality | COMMUNITY | MIT | https://github.com/addyosmani/agent-skills | not needed now (general dev / vendor-specific) |
| azure-validate | COMMUNITY | MIT | https://github.com/microsoft/azure-skills | not needed now (general dev / vendor-specific) |
| tailwind-design-system | COMMUNITY | MIT | https://github.com/wshobson/agents | not needed now (general dev / vendor-specific) |
| azure-storage | COMMUNITY | MIT | https://github.com/microsoft/azure-skills | not needed now (general dev / vendor-specific) |
| pick-ui-library | COMMUNITY | MIT | https://github.com/emilkowalski/skills | **imported** as `pick-ui-library` |
| lark-event | COMMUNITY | MIT | https://github.com/larksuite/cli | not needed now (general dev / vendor-specific) |
| supabase | COMMUNITY | MIT | https://github.com/supabase/agent-skills | not needed now (general dev / vendor-specific) |
| security-and-hardening | COMMUNITY | MIT | https://github.com/addyosmani/agent-skills | not needed now (general dev / vendor-specific) |
| workers-best-practices | COMMUNITY | Apache-2.0 | https://github.com/cloudflare/skills | **imported** as `workers-best-practices` |
| mattpocock-prototype | COMMUNITY | MIT | https://github.com/mattpocock/skills | not needed now (general dev / vendor-specific) |
| frontend-ui-engineering | COMMUNITY | MIT | https://github.com/addyosmani/agent-skills | not needed now (general dev / vendor-specific) |
| collectivebrain-security | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| azure-compliance | COMMUNITY | MIT | https://github.com/microsoft/azure-skills | not needed now (general dev / vendor-specific) |
| expo-dev-client | COMMUNITY | MIT | https://github.com/expo/skills | not needed now (general dev / vendor-specific) |
| browser-act-skill-forge | COMMUNITY | MIT | https://github.com/browser-act/skills | not needed now (general dev / vendor-specific) |
| web-perf | COMMUNITY | Apache-2.0 | https://github.com/cloudflare/skills | **imported** as `web-perf` |
| appinsights-instrumentation | COMMUNITY | MIT | https://github.com/microsoft/azure-skills | not needed now (general dev / vendor-specific) |
| marketing-campaign-plan | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `campaign-plan` |
| marketing-content-creation | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `content-creation` |
| marketing-email-sequence | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `email-sequence` |
| marketing-seo-audit | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | not imported: name clashes with our tested seo-audit; ideas covered |
| seo-geo-aeo-audit | COMMUNITY | - | https://github.com/SNLabat/SEO-GEO-AEO-Skill | not imported: repository has no licence (all rights reserved) |
| marketing-competitive-brief | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `competitive-brief` |
| marketing-performance-report | ANTHROPIC PLUGIN | - | https://github.com/anthropics/skills | **imported** as `performance-report` |
| ai-marketing-team | COMMUNITY | - |  | not imported: no public source/licence shown |
| keyword-strategy-planner | COMMUNITY | - |  | not imported: no public source/licence shown |
| ux-copy-refiner | COMMUNITY | - |  | not imported: no public source/licence shown |
| sales-enablement-pack | COMMUNITY | - |  | not imported: no public source/licence shown |
| doc-coauthoring | ANTHROPIC | - | https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring | not needed now (general dev / vendor-specific) |
| internal-comms | ANTHROPIC | - | https://github.com/anthropics/skills/tree/main/skills/internal-comms | not needed now (general dev / vendor-specific) |
| seo-strategie-roadmap | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| keyword-recherche-cluster | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| search-console-analyse | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| seo-wettbewerbsanalyse | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| seo-artikel-schreiben | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| onpage-optimierung | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| interne-verlinkung | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| backlink-kampagne | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| indexierungs-audit | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| schema-markup-generator | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| brand-serp-optimierung | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| local-seo-audit | CB CUSTOM | - |  | not imported: no licence, fetches CB pages at run time, adds CB credit line |
| defuddle | COMMUNITY | MIT | https://github.com/obsidianmd/obsidian-skills | not needed now (general dev / vendor-specific) |
| anthropic-pdf | ANTHROPIC | - | https://github.com/anthropics/skills | already available (Anthropic pdf skill) |
| anthropic-docx | ANTHROPIC | - | https://github.com/anthropics/skills | already available |
| anthropic-xlsx | ANTHROPIC | - | https://github.com/anthropics/skills | already available |
| anthropic-pptx | ANTHROPIC | - | https://github.com/anthropics/skills | already available |
| notion-ops-connector | COMMUNITY | - |  | not imported: no public source/licence shown |
| obsidian-markdown | COMMUNITY | MIT | https://github.com/kepano/obsidian-skills | not needed now (general dev / vendor-specific) |
| obsidian-bases | COMMUNITY | MIT | https://github.com/kepano/obsidian-skills | not needed now (general dev / vendor-specific) |
| lark-im | COMMUNITY | MIT | https://github.com/larksuite/cli | not needed now (general dev / vendor-specific) |
| gws-gmail | COMMUNITY | Apache-2.0 | https://github.com/googleworkspace/cli | not needed now (general dev / vendor-specific) |
| gws-drive | COMMUNITY | Apache-2.0 | https://github.com/googleworkspace/cli | not needed now (general dev / vendor-specific) |
| json-canvas | COMMUNITY | MIT | https://github.com/obsidianmd/obsidian-skills | not needed now (general dev / vendor-specific) |
| gws-gmail-send | COMMUNITY | Apache-2.0 | https://github.com/googleworkspace/cli | not needed now (general dev / vendor-specific) |
