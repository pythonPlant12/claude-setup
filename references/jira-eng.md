# Jira ENG project: facts and conventions

Read this before `atlassian:create-jira-ticket` drafts a ticket. The table is a
cache. Re-read live values with `getJiraIssueTypeMetaWithFields` when in doubt.

## Site facts (ndream.atlassian.net)

| Item | Value |
|---|---|
| cloudId | `9160eda2-271b-41ac-a5fb-248c615535b2` |
| Project | `ENG`, id `10270` |
| Issue types | Task `10017`, Bug `10204`, Spike `10507`, Story `10006`, Epic `10000`, Sub-task `10018` |
| Assignee | always Nikita, accountId `712020:18356d01-8736-41d6-9052-09b53fc8d33c` |
| Priority | Showstopper `10000`, High `2`, Medium `3` (default), Low `4`, Nice to have `5`. Jira defaults to Low, so set it. |
| Engineering Topics | `customfield_10152`, multi-select, mandatory |
| Sprint | `customfield_10020`, board `171`, names `S-<year>-<week>` |
| Epic link | `parent: {"key": "ENG-x"}`; fallback `customfield_10014` |
| Partner | `customfield_10148` (BMW, Audi, VW, Porsche, Skoda, Ford, ...) |
| Platform Type | `customfield_10149` (BMW Idc 23, Audi HCP3, Android TV, Web, Test Rack, ...) |
| T-Shirt Size | `customfield_10153` (XS...XXL) |

Engineering Topics values: Android Native, Controller Native App, AirConsole
Browser, Games, Store, Ads, Platform, Partner Integration, Translation,
Analytics, Monetisation & Strategy, Account & Subscription, Automated Testing,
App Launcher, Communication & Marketing, Events, TV, Game API, Unity Plugin,
Security, Rack, Code Maintenance, While Driving, User Support, DevOps,
Documentation, Engineering Process, Infrastructure, Store Configuration,
Training, Developer Experience.

## Tooling notes

- `acli jira board list-sprints --id 171` returns nothing. Get sprints with
  JQL `sprint in openSprints()` / `sprint in futureSprints()`, then read
  `customfield_10020` from one full workitem view.
- `acli` search returns system fields only. Custom fields come back `null`.
- A Jira automation appends an `Objective / Context / Scope` template to new
  ENG descriptions. The single final write must replace it, not sit under it.

## Trace the code first

Repos live in `~/programming/airconsole/projects/`. Default repo is
`airconsole-appengine`. Frontend work: `airconsole-store-v3`,
`airconsole-controller-v3`. Analytics: `grafana-dashboard`. Player APK:
`airconsole-player-v2`. Ask when two repos are plausible.

Record each finding as `repo path/to/file.py:LINE - symbol - what it does`.
Note the branch and short sha you read.

## Size the ticket to what the trace found

| Grade | Signals | Budget |
|---|---|---|
| Small | one file, ~10-30 lines, no new edge case | 2-3 sentences, 2-4 acceptance criteria, 1-3 code pointers |
| Medium | several files, one subsystem, a few edge cases | 1-2 short paragraphs, 4-7 criteria, 4-8 pointers, add Out of scope if fuzzy |
| Large | refactor, cross-repo, schema change, behavior change for users or partners | add Current behavior, Proposed approach, Edge cases, Risks, Out of scope |

A Small ticket written like a Large one is a defect. If the trace shows more
complexity than the request implied, say so before drafting; it may need a split.

## Type rules

- Bug: current behavior is wrong against a stated or obvious expectation.
  Lead with Expected vs actual. Add How to reproduce when a repro exists.
- Spike: the deliverable is knowledge or a decision. Criteria = the questions
  to answer plus the artifact. Add a Timebox. No implementation steps.
- Task: a known change. Default when in doubt. This team writes Tasks, not
  Stories, unless the user asks for a Story.

## Ask in one message before the write

1. Type and the one-line reason.
2. Epic: 2-4 closest open Epics with keys, plus "none".
3. Engineering Topics: 2-3 best values with a reason each.
4. Sprint: Backlog / current / next, with real sprint names and ids.
5. Priority: propose Medium unless the trace says otherwise.
6. Summary line (imperative, specific) and the full description.

Human sections (description, acceptance criteria) use plain sentences and no
file paths. Code pointers go in one technical section only.
