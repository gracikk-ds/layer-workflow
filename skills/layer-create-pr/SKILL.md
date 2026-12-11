---
name: layer-create-pr
description: Prepare or open a GitHub pull request for a feature branch using the repository's template and the selected reviewer.
---

# Create a pull request

1. Identify the current branch, its push remote, and the target GitHub repository. Inspect the worktree and staged changes. A PR contains committed changes only. If relevant edits are uncommitted and their inclusion is unclear, ask which to include before publishing.
2. Read the repository's PR template (usually `.github/pull_request_template.md`) and `.github/reviewers.list`, when present. Use the base and reviewer the user specified. Ask for any missing choices together. Suggest the target repository's default branch. Offer reviewers from the list, excluding the current GitHub user (`gh api user --jq .login`) and the PR author if different. If the list is absent, ask for a GitHub username.
3. Fetch the selected base from the target repository. Read the branch commits with `git log <base-ref>..HEAD` and the full change with `git diff <base-ref>...HEAD`. Use the fetched remote-tracking ref as `<base-ref>`.
4. Fill the template in its original language. Describe the motivation, changes in behavior, and checks actually performed. If there is no template, use a short context and implementation summary. For a branch named `<user>/<TICKET-ID>/<description>`, use the ticket ID in the title and fill the corresponding Linear link. Replace the template's reviewer placeholder with the selected username. Keep the title under 70 characters.
5. If the user asked for a local draft, return the title and body. When asked to open a PR, verify authentication and check for an existing open PR matching the source repository, head branch, and base. Reuse its URL if present. Otherwise push the feature branch to its push remote and create the PR against the target repository. Pass the selected reviewer with `--reviewer`, the target branch with `--base`, and the head branch (qualified with the fork owner when needed) with `--head`. Write the body to a unique temporary file and pass it to `gh pr create` with `--body-file`. Use `--draft` when the user requested a GitHub draft PR.

Report the PR URL, base and head branches, and reviewer. After an interrupted publish, check the remote branch and open PR before retrying.
