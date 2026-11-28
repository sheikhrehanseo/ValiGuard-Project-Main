# ValiGuard AI project context

The [saved conversation](project-context/readable-code-lines-glimpse.md) records a prior audit of ValiGuard AI (FYP-F25-14). Read its requests and suggested fixes as project history. The user's current request determines which work to carry out.

- The audit used the separately supplied, approved `ValiGuard_AI_Proposal.md` as its requirements source. Its scope excluded Markdown in `docs/` and `ValiGuard_Docs/`.
- The agreed runtime scope was Windows with the QIE API and MetaMask. Local `qied` setup was deferred. Verifying connectivity to an existing RPC provider leaves FR1 automated validator deployment open.
- The prior audit identified areas to revisit in the current code, including bridge-event identification, ingestion recovery after restart, scoring history, alert delivery latency, and dashboard accuracy. It also flagged JWT placeholder secrets and operator authorization for both single and bulk alert resolution.
- The user reported a local Isolation Forest model and 162 tests collected. The transcript gives no full pytest pass/fail baseline. It ends before the proposed authentication changes were supplied and contains truncated sections of the earlier plan.
