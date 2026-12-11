---
name: layer-commit
description: Create focused local Git commits when the user asks to commit changes. Preserve unrelated work and resolve hook failures.
---

# Commit changes

1. Inspect `git status --short`, `git diff` and `git diff --cached`. Read relevant untracked files before staging them. Use recent commits as a reference for message style.
2. Select changes covered by the request. Keep a feature and its tests together. Split independent changes into separate commits when each can be reviewed on its own. Exclude credentials and private keys.
3. Stage explicit paths with `git add -- <paths>`, or select individual hunks when a file contains unrelated edits. Check the staged diff. Preserve any unrelated changes that were already staged. If they belong to different paths, `git commit --only -- <paths>` can isolate whole files. This form commits their working-tree contents, so use it only if every change to those paths belongs in the commit. If the intended hunks cannot be isolated safely, ask which changes to include.
4. Commit with a concise English message describing the purpose. Omit co-author trailers. Keep hooks and configured signing enabled. If a hook fails, inspect the output and any edits it made. Fix the issue within scope, review and restage the affected changes, and retry the commit. Report any blocking failure that requires changes outside scope.
5. Inspect the resulting commits and final `git status --short`. Report commit hashes, subjects and any remaining changes.
