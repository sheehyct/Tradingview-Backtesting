# docs/ Index -- tradingview-backtesting

| Document | Purpose | Read when |
|----------|---------|-----------|
| `ATLAS_Timeframe_Continuity_Charter.md` | The governing design charter (reasoning + guardrails). Read Section 0 first. | Every session; before any design/build |
| `HANDOFF.md` | Session-by-session state log (newest at top) | Session start |
| `SANDBOX_ACCOUNTS.md` | What runs on MyFundedPerps Sandbox 1 to 9: strategy names, rules, state on 2026-12-27, the phone app's table, health checks | Before touching a sandbox program; when reading or labelling an account |
| `../CLAUDE.md` | Workspace development rules (inherits the spine) | Every session |
| `../.session_startup_prompt.md` | Current mission + next priorities | Session start |
| `guides/TRADINGVIEW_MCP_SETUP.md` | TradingView MCP wiring + gotchas for this workspace | Setting up / debugging the MCP |
| `guides/STRATEGY_DEEP_DIVE_REVIEW_PROMPT_2026-09-05.md` | Whole-program deep-dive review brief for an external frontier model (dossier, file map, STRAT-faithfulness checklist, recommendation card format); output goes to `reviews/deep-dive-2026-09-05-astra.md` | Delivering or folding the 2026-09-05 deep-dive review |

## External references (vbt-workspace)

| Document | Why |
|----------|-----|
| `vectorbt-workspace/docs/guides/TRADINGVIEW_MCP_INSTALL.md` | Master TradingView MCP install guide (install steps, MSIX launch, pine-editor overwrite trap, upstream re-sync) |
| `C:\Strat_Trading_Bot\CLAUDE.md` | Spine rules inherited by all sibling projects |
| `~/.claude/skills/strat-methodology/` | STRAT methodology authority (MANDATORY before detection logic) |
