---
name: layer-lint
description: Format and lint selected Python files with Ruff. Use after editing Python or when the user asks to check changed Python files.
---

# Lint Python changes

Use the explicit file list when supplied. Keep existing `.py` files and report any requested paths you skipped. When no paths are supplied, combine staged, unstaged and untracked paths from the repository root:

```bash
git diff --name-only --diff-filter=ACMRT -z
git diff --cached --name-only --diff-filter=ACMRT -z
git ls-files --others --exclude-standard -z
```

Read each stream as NUL-delimited paths, keep existing Python files and deduplicate. If none remain, report that and stop.

Invoke the installed `ruff` executable directly. Use the repository's Ruff configuration. If Ruff is unavailable, report the missing executable. Pass each selected path as a separate argument after `--` in the following commands:

```bash
ruff format -- <files>
ruff check --fix -- <files>
```

Read remaining diagnostics in context and fix them within the selected files, preserving behavior. Follow the repository's rules on narrow suppressions when a framework requires a specific signature. Report a diagnostic if it cannot be resolved within scope.

After manual edits, run `ruff format` again on the same files. Verify the final state with `ruff check` and `ruff format --check` on those paths. Report the files checked, fixes made and any unresolved diagnostics.
