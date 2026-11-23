---
argument-hint: <JIRA_TASK_ID>
description: Analyze a JIRA task, decide if valid, implement it, and open a PR
allowed-tools: Bash, Read, Edit, Write, Grep, Glob, Task, mcp__claude_ai_Atlassian__getJiraIssue, mcp__claude_ai_Atlassian__addCommentToJiraIssue, mcp__claude_ai_Atlassian__searchJiraIssuesUsingJql, mcp__claude_ai_Atlassian__getJiraIssueRemoteIssueLinks, mcp__claude_ai_Atlassian__atlassianUserInfo, mcp__claude_ai_Atlassian__getAccessibleAtlassianResources, mcp__claude_ai_Atlassian__getTransitionsForJiraIssue, mcp__claude_ai_Atlassian__transitionJiraIssue
---

# Work on JIRA task: $1

Work end-to-end on JIRA task **$1**. Follow phases in order. Stop and report if a
gate fails.

## Phase 0 — Fetch & gather full context (do this BEFORE anything else)
Before proceeding with any work on the task, gather ALL the context. Do not skim.
1. Fetch the issue with `getJiraIssue` (key `$1`). Read title, description,
   acceptance criteria, comments, linked issues, status. If it needs a cloudId,
   resolve it via `getAccessibleAtlassianResources`. Follow linked/blocking issues
   if they matter to the task.
2. Map the task onto the codebase for real. Use Grep/Glob/Task to locate every
   file, path, function, and call site the task touches. Read them. Understand how
   the affected code works today and how it is used, so the change is grounded in
   reality rather than the ticket's assumptions.
3. Build an explicit picture of: what the task asks, where in the code it lands,
   what the current behavior is, and what would have to change.

## Phase 1 — Sanity & readiness gate
Load the `find-gaps` skill and run its gap analysis here (investigate, list
gaps, classify, ask). Its open questions feed the decisions below.
With the full context in hand, decide whether the ticket still makes sense and
whether you have enough instruction to proceed. Decide ONE of:
- **Outdated / already done / doesn't make sense** → call `addCommentToJiraIssue`
  explaining *why* (cite specific files/lines/PRs as evidence). Then STOP and
  report. Do not write code.
- **Valid but missing context** → call `addCommentToJiraIssue` asking the specific
  questions you need answered. Then STOP and report. Do not guess.
- **Valid but has open decisions** → if the task is doable but there are real
  choices to be made (approach, trade-offs, ambiguous scope, more than one
  reasonable implementation), do NOT start coding. Surface the decisions to the
  user here in chat — lay out the options with your recommendation — and discuss
  them together first. Only continue once the direction is agreed.
- **Valid, clear, and no open decisions** → continue to Phase 2.

Do not make any code change until this gate is cleared: the ticket must make
sense, you must have enough instruction, and any decisions must be agreed with the
user.

## Phase 2 — Workspace & branch
1. Move the JIRA task to **In Progress**: look up transitions with
   `getTransitionsForJiraIssue` (key `$1`), then `transitionJiraIssue` to the
   "In Progress" transition. Skip if already In Progress; if no such transition
   exists, note it and continue.
2. Create a fresh git worktree for this task (do NOT work in the main checkout).
   Branch name: `nikita/<jira-id>` lowercased, e.g. task `ENG-1914` ->
   `nikita/eng-1914`. Always branch from an up-to-date `origin/master`, then
   immediately `cd` into the worktree:
   ```bash
   git fetch origin
   ID=$(echo "$1" | tr '[:upper:]' '[:lower:]')
   git worktree add -b "nikita/$ID" "../worktrees/$ID" origin/master
   cd "../worktrees/$ID"
   ```
3. **Stay inside the worktree for every remaining phase** (run all `git`, lint,
   test, and `gh` commands with the worktree as the working directory — use
   absolute paths or keep the shell `cd`'d here, do not bounce back to the main
   checkout). This is also what makes the status bar follow the task: the OMC HUD
   derives `branch:` and `(wt:...)` live from `git` in the session's working
   directory, and Claude Code's native `PR #...` line reads the same branch. There
   is no value to "push" to the status bar; keeping the session in this worktree
   is what updates it (allow up to ~30s for the HUD's git cache to refresh).

## Phase 3 — Implement
1. Implement the solution in the worktree. Match existing coding standards,
   patterns, and file layout. REUSE existing code — shared components, custom
   styling utilities, helpers — instead of duplicating.
2. Keep the change scoped to what the task asks.

## Phase 4 — Verify (gate)
Run and make green before committing. Detect the commands from the repo
(package.json scripts, Makefile, CI config). Typically:
- Lint
- Unit tests
- Integration tests

If anything fails, fix it. Do not proceed to Phase 5 with red checks. Run long
suites in the background.

## Phase 5 — Commit
Create small, logical commits — one concern per commit (do NOT squash everything
into one; this overrides the single-commit behavior of `/commit-push-pr`). Follow
the repo's existing commit style, like the `commit-commands` plugin's `/commit`
does. Skip files with secrets (`.env`, `credentials.json`). Write normal
(non-caveman) commit messages. End each with:
```
Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
```

## Phase 6 — Push & pull request
1. Ensure the branch is up-to-date with master before pushing:
   ```bash
   git fetch origin
   git rebase origin/master   # use the repo's actual default branch if not master
   ```
   Resolve any conflicts, then re-run lint/tests (Phase 4) if the rebase pulled in
   non-trivial changes. Do not push with a stale branch or unresolved conflicts.
2. Push: `git push -u origin "nikita/$ID"` (add `--force-with-lease` if the rebase
   rewrote history).
2. Create the PR using the **`create-pr` skill** (the main/default PR skill). It
   defines the required title format, body template (Description / Type of Change
   / Jira link / Testing / Checklist), and the assignee + reviewer routing by
   area. Follow it exactly:
   - Title: `$1: <concise title>`.
   - Description: the gist, direction, and why of the change (digestible, not a
     replay of every commit). Small change -> a sentence or one bullet; larger
     change -> a few high-signal bullets. Review all branch commits to understand
     scope, but summarize.
   - Fill Testing with the lint/unit/integration results from Phase 4.
   - Assignee `nikita-n-dream`. Open as a draft PR. Do NOT add reviewers.
3. Link back on JIRA: `addCommentToJiraIssue` with the PR URL.
4. Move the JIRA task to **In Review**: `getTransitionsForJiraIssue` (key `$1`),
   then `transitionJiraIssue` to the "In Review" transition. If no such
   transition exists, note it and continue.

## Phase 7 — Pipeline gate (CI must be green)
The PR is not done until CI is green. CI runs on Jenkins but reports back to
GitHub as commit statuses/checks, so read it via `gh`.
1. Wait for CI to finish, then read the status rollup:
   ```bash
   gh pr checks <pr>                 # human-readable pass/fail per check
   gh pr view <pr> --json statusCheckRollup \
     -q '.statusCheckRollup[] | "\(.name // .context)\t\(.conclusion // .state)\t\(.targetUrl // .detailsUrl)"'
   ```
   Checks are often still `pending`/`in_progress` right after the push — re-poll
   (e.g. `gh pr checks <pr> --watch`, or sleep + re-run) until every check has a
   terminal state. Do not evaluate the gate while checks are still running.
2. **All green → gate passes.** Continue to Report.
3. **Any check failed** → investigate before doing anything else:
   - Get the failing check's URL from the rollup (Jenkins job URL) and read its
     log. Try `curl -sSL "<jenkins-job-url>/consoleText"`. Jenkins may require
     auth (redirects to a login page) — if so, ask the user to paste the failing
     stage output or provide a Jenkins token/cookie; do not guess blind.
   - Also reproduce locally in the worktree: run the full-repo lint + unit +
     integration suites (not just the touched package) to surface the same
     failure.
   - **If the failure is caused by this change** → fix it in the worktree, re-run
     Phase 4, commit (Phase 5 style), push, and return to Phase 7 step 1. Repeat
     until green.
   - **If, after reading the logs, you genuinely believe the change is correct**
     and the failure is unrelated/pre-existing/flaky (e.g. the same failure exists
     on `origin/master`, or an infra/deploy step unrelated to the diff) → post a
     comment on the PR with `gh pr comment <pr> --body "..."` that states: which
     check failed, the evidence you gathered from the logs, and why you conclude
     it is not caused by this PR. Then note it in the Report. Never silently
     ignore a red check.

## Report
Print: chosen path (outdated / needs-info / implemented), branch, worktree path,
test results, PR URL, and the final CI status (green, or which check is red plus
the action taken — fixed / commented as unrelated / blocked on user).

### Manual test guide
After all work is done, also give me a brief step-by-step guide to manually test
the change myself. Rules:
- Keep it short — a few numbered steps I can follow quickly, not a wall of text.
- Only about the code / endpoint that changed. Do NOT include dev-server startup,
  build, or environment-setup instructions (assume the app is already running).
- Name the concrete entry point to exercise (endpoint + method + path, function,
  page/route, or CLI command), with a sample request/args and what to look at
  (response field, log line, UI element).
- Contrast behavior: **Before** — how this exact step behaved prior to our change;
  **After** — how it behaves now. Make the difference the thing I verify.
