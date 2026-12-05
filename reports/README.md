# SDK reports

`nhsdk bug-report "..."` appends a dated entry, with the git commit and
optionally the bot (`--bot NAME`), to `inbox.md`. Agents use it for SDK bugs
and rough edges: a helper that claimed success wrongly, a prompt the SDK
mishandled, anything that burned runs for interface rather than game reasons.
Report after finding a workaround, then keep playing.

Triage is done by a person, not automated. Read the inbox every so often,
then for each entry either fix it (and note the commit) or refuse it with the
reason, in `triage.md`, and clear the entry from the inbox. Refusals matter as
much as fixes: a helper that would make game decisions for the agent is
refused even when many agents ask for it (see `doc/nh-sdk/design.md`).

This follows RS-SDK's `bug-report.ts` and Max Bittker's practice of
harvesting reports every few weeks and writing down what was refused.
