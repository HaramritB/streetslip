# StreetSlip development

At the start of every Amp, Codex or Claude Code session, read AGENTS.md, CLAUDE.md, PROJECT_STATUS.md, NEXT_TASKS.md, ARCHITECTURE.md, ASSET_MANIFEST.csv and README.md. Run `git status -sb` and inspect open changes before editing. The checkout is shared. Only one agent should own a file at a time.

Work on the first unchecked task or the user's requested milestone. Keep physics in the shared C# core. Use existing licensed vehicle geometry and record sources, modifications and distribution limits in the manifest. Purchases, paid generation and publication require owner authorization.

Record the current task, changed files, verification and next command in PROJECT_STATUS.md and NEXT_TASKS.md after each working slice, especially before tool-heavy work or a provider switch. If interrupted, preserve the working tree. The next session should inspect the diff before resuming. Commit verified local milestones. Use the same checkout and handoff files across providers.
