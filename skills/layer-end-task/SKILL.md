---
name: layer-end-task
description: Finish a Layer task with an existing pull request. Summarize the work on its Linear ticket, attach the PR, and move the ticket to In Review.
---

# Finish a Layer task

Use the supplied PR URL or number, or resolve the PR for the current branch. Read the PR title, URL, author, base and head branches, commits, files, and diff from GitHub. Use the selected PR as the source even when the checkout points to another branch.

## Identify the ticket

Use the supplied ticket ID or extract it from the second segment of `<user>/<TICKET-ID>/<slug>` in the PR head branch. Match the ID case-insensitively. If the association is ambiguous, ask which ticket to update. Read the ticket, existing comments, attached links, and available states for its team before writing. Resolve `In Review` by name.

## Write the report

Summarize the contributor's work using the PR, ticket, and conversation. Include the motivation, measurements, and trade-offs that a later reader could not easily recover from the diff. Attribute shared work accurately. Choose the dominant category from Infrastructure, Model Architecture, Data Pipeline, Training, Metrics/Validation, DevEx/Tooling, Ops/CI, Bug Fix, or Docs. For a bug fix, include its area if known.

```markdown
## <PR title>

**PR:** <URL> | **Date:** <today, YYYY-MM-DD>
**Category:** <category>

### What
<what changed, in one or two sentences>

### Impact
<measured outcome or concrete qualitative effect>

### Technical Decisions
<reason for a consequential choice, when documented>

### Scope
<effect across components or teams, when applicable>
```

Omit optional sections when they add no information. Leave file lists and commit-by-commit history in the PR.

## Update Linear

1. Post the report as a ticket comment. If a structured report with What and Impact already exists for the same PR URL, reuse it. Post a supplementary comment only if the user requests one and there is new information.
2. Attach the PR URL with its title if it is missing. Preserve existing links.
3. Move the ticket to `In Review` if that state exists and the ticket still awaits review. Preserve completed or canceled states. If the team has no `In Review` state, report that the transition was skipped.

Verify the comment, link, and state. After a partial failure, re-read the ticket and complete only the missing updates. Report the ticket ID, PR URL, and updates that succeeded.
