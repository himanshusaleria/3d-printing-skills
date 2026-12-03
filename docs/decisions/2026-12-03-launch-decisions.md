# Launch decisions (2026-12-03)

- **Name: repo `3d-printing-skills`, plugin `3d-printing`** → "claude-…" names are reserved for Anthropic by the plugin validator, and the name should say the job. "Claude Code" stays in the H1, description and topics, where search finds it. Cost if wrong: weaker match for the exact search "claude 3d printing" (about 170 a month); fix with topics and the README title.
- **Six skills, shaped around what people search** → print-doctor targets "3d printing problems" (about 4,400 a month) and "first layer problems" (about 1,000); design-for-print targets "openscad ai" / "text to cad"; the rest are the tools behind them. Cost if wrong: unused skills; the stars and issues will tell.
- **bambu-lan is read-only** (no start, heat or AMS writes, unlike the private workspace) → a public tool near a hot printer should not be able to start or heat it. Cost if wrong: power users ask for it; add later behind an explicit flag.
- **The PDF-to-relief and lamp-designer tools are not in v1; only their design rules are** → they're tied to one-off models and need more work to be general. Cost if wrong: less wow in the repo.
- **Lessons marked "seen" vs "general"** → honesty is the trust signal against forum noise. Cost if wrong: none.
- **MIT licence; uv inline-script dependencies; no icon yet** → the least setup for users; an icon only matters for a plugin-directory listing. Cost if wrong: add an icon before submitting to the directory.
