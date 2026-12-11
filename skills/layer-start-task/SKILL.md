---
name: layer-start-task
description: Start a Layer task by creating or taking a Linear ticket, assigning it, moving it to In Progress, and creating its Git branch. Use when the user asks to start work on a task through Linear.
---

# Start a Layer task

Accept an existing ticket ID or draft a new ticket from the conversation. Use the connected Linear integration and the current Git repository.

## Prepare the ticket

For an existing ticket, read its team, title, description, priority, labels, and project. For a new ticket, use the requested team or default to `LayerTeam`. Read the team's workflow states, labels, and projects. Resolve `In Progress` by name.

- **Existing ticket.** Show the title and description. Offer to keep the description, enrich it by adding missing Context and DOD sections while preserving the original text, or rewrite it from the conversation. Keep the current priority, labels, and project unless the user changes them.
- **New ticket.** Draft a title under 80 characters and a description in the following format. Present the draft for the user's review.

```markdown
## Context

<problem and motivation in two to four sentences>

## DOD (Definition of Done)

- [ ] <verifiable deliverable>
```

Ask for any outstanding description, priority, label, and project choices together. Use the team's actual labels and projects. Linear priorities are Urgent (1), High (2), Normal (3), Low (4), and None (0).

Apply the approved fields, assign the issue to the current Linear user, and move it to `In Progress`. Retain its identifier and URL. If creation times out with an unknown outcome, check Linear for the new ticket before creating another one.

## Create the branch

Create the branch after the Linear update succeeds. Follow repository conventions for the base and branch prefix. The Layer default is `<user>/<TICKET-ID>/<slug>`, where `<user>` is the contributor's GitHub login. Resolve the login from the authenticated account if needed. Derive a readable lowercase ASCII kebab-case slug from the ticket title, translating or transliterating when necessary. Limit the slug to 40 characters, preferably at a word boundary.

Fetch the configured base branch from the repository remote. If the repository does not specify a base, use its remote default branch. Check the worktree and existing branches before switching. Preserve local changes and resolve their intended destination with the user if the switch would move or overwrite them. Reuse an existing task branch when it already identifies this ticket. If checked out elsewhere, report its worktree path.

For a new branch, run `git switch --no-track -c <branch> <remote>/<base>`. Report the ticket ID, title, URL, state, and branch. If a Git operation fails, report which ticket was updated so the task can resume from that point.
