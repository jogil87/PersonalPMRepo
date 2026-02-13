# Datasets — How to Add Useful Data

This folder is where all **meetings**, **product artifacts**, **research**, and **strategy** data live. The Product Strategist and other agents read and write here.

## Quick reference: where to put what

| What you have | Put it here | Format |
|---------------|--------------|--------|
| Customer/internal meeting notes or transcripts | `meetings/Customers/{CustomerName}/YYYY/` or `meetings/Internal/Product/YYYY/` | Markdown with YAML frontmatter (see below) |
| PRDs, backlog, roadmap | `product/` (agent creates these from workflows) | Markdown |
| Articles, reports, URLs you want in strategy/research | `research/sources/{topic}/` | Markdown with frontmatter (see `research/README.md`) |
| Support / help center knowledge bases | `research/sources/support-kb/` | Same format; use for product docs and KB indexes |
| **Granola notes / transcripts** | `meetings/Customers/...` or `meetings/Internal/...` | Same as meetings; see `meetings/GRANOLA-IMPORT.md` and optional `granola_url` / `granola_folder` in frontmatter |
| **Microsoft 365 (Teams/Outlook)** | `meetings/Customers/...` or `meetings/Internal/...` | When M365 connector is enabled in Claude Code; see `meetings/MICROSOFT-365-CONNECTOR.md` |
| Strategy session outputs | `strategy/sessions/`, `strategy/memos/` | Markdown (agent-generated) |

---

## 1. Meetings (highest impact for Product Strategist)

**Paths the agent scans:**

- **Customer meetings:** `meetings/Customers/{CustomerName}/YYYY/*.md`  
  Example: `meetings/Customers/Acme Corp/2025/2025-01-15_quarterly-check-in.md`
- **Internal product meetings:** `meetings/Internal/Product/YYYY/*.md`

**Required format:** Each file is a single meeting. Start with YAML frontmatter, then sections.

**Ways to get data in:**

1. **Copy-paste:** Create a `.md` file per meeting, use the template in `meetings/MEETING-TEMPLATE.md`, fill frontmatter + AI Summary + Action Items + Full Transcript.
2. **Microsoft 365 (Claude Code):** If the M365 connector is enabled in your Claude account, ask Claude Code to pull meetings from Teams/Outlook and write them to `meetings/` in the standard format — see `meetings/MICROSOFT-365-CONNECTOR.md`.
3. **Export from tools:** If you use Otter, Zoom, Fireflies, etc., export as text or use their transcript export, then paste into the transcript section and add the frontmatter and section headers.
4. **Bulk import:** If you have many transcripts (e.g. CSV with date, customer, transcript), you can run a small script to generate one `.md` file per row — see “Bulk import” in `meetings/README.md`.

See **`meetings/README.md`** for the exact schema and a full example.

---

## 2. Product (backlog, roadmap, PRDs)

- **Backlog / roadmap:** Created when you run “Process meetings into PRD proposals” or “Update the roadmap.” You can also add a starter `product/backlog.md` or `product/roadmap.md` with a few items if you want.
- **PRDs:** Created by the “Create a PRD” workflow; they go under `product/prds/YYYY/`.
- **Templates:** `product/templates/prd-template.md` is already in the repo; use it as the PRD structure.

No special “import” needed — the agent writes here when you run product workflows. Add seed data only if you already have a backlog/roadmap in another doc (paste or convert to markdown and put in `backlog.md` / `roadmap.md`).

---

## 3. Research (for Strategy Consultant + context)

**Path:** `research/sources/{topic}/`  
**Topics** (use these folder names): `competitive-analysis`, `pricing-strategy`, `market-positioning`, `product-strategy`, `customer-segmentation`, `growth-strategy`.

**Ways to get data in:**

1. **URLs:** Ask the Research Analyst (or Product Strategist in research mode): “Process [URL] as a pricing-strategy source.” It will fetch, normalize, and save under `research/sources/pricing-strategy/`.
2. **Manual:** Create a `.md` file per source. Use the format in `research/README.md` (frontmatter + Key Insights + Key Quotes + Strategic Applications).
3. **PDFs / docs:** Paste or convert content into the same markdown structure and save under the right topic folder.

See **`research/README.md`** for the source document format.

---

## 4. Strategy (sessions and memos)

- **Sessions:** Outputs go to `strategy/sessions/YYYY/MM-DD_topic/` when you run a strategy session.
- **Memos:** Go to `strategy/memos/YYYY/`.

Usually no manual dataset drop here — you run “Start a strategy session on…” and the agent writes these. You can add pre-existing context (e.g. past memos) by dropping markdown files in the same structure if needed.

---

## Checklist: “A bunch of useful dataset”

- [ ] **Meetings:** Add 5–10+ meeting files in `meetings/Customers/...` or `meetings/Internal/Product/...` using the meeting schema (see `meetings/README.md`).
- [ ] **Product:** Optionally add a starting `product/backlog.md` or `product/roadmap.md`; otherwise let the agent create them from meetings.
- [ ] **Research:** Add a few sources under `research/sources/{topic}/` (manually or via “Process [URL] as a … source”).
- [ ] **Strategy:** Run a strategy session; the agent will create session/memo files.

**Most impact:** Filling **meetings** first gives the Product Strategist real signal for PRD proposals, backlog, and QBR briefs.
