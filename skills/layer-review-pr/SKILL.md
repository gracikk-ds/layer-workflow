---
name: layer-review-pr
description: Review a GitHub pull request for concrete production bugs. Return findings locally or publish a single GitHub review with verified inline comments when requested.
---

# Review a pull request

Resolve the PR number or URL to its target repository, title, URL, and head SHA. Use that repository explicitly for subsequent requests, including when reviewing a fork. For a published review, check all pages of existing reviews for headings beginning with `Layer Code Review`, `Claude Code Review`, or `Codex Code Review`. If one already exists, report the count. Ask whether to publish a new review unless the user already requested a repeat.

Read the complete diff at the recorded head and the surrounding code. Follow the repository's review instructions. Keep findings that identify a defect introduced by the change and a concrete input, state, or execution path that triggers an incorrect result, failure, race, data loss, or security issue. Check the relevant callers and assumptions before reporting it. Omit cosmetic changes, linter feedback, and speculative concerns.

Return the findings locally for a review-only request. When the user asks to post the review on GitHub:

1. Check that the head SHA still matches. If it moved, inspect the new changes and revalidate the findings and line numbers.
2. For each finding, explain the trigger, observed or expected failure, and its consequence. Anchor it to a new-side line inside a diff hunk using the current path, line number, and `side: RIGHT`. Prefix inline comments with `🔴 **Bug**:`. Use a suggestion block only for an exact replacement. Put findings without a valid anchor in the review body.
3. Create one review with event `COMMENT`, the reviewed SHA as `commit_id`, and heading `## Layer Code Review: <PR title>`. Summarize the findings in the body. If none qualify, retain the heading and state that no critical issues were found.
4. Serialize the review payload to a unique temporary JSON file and submit it with `gh api repos/<owner>/<repo>/pulls/<number>/reviews --method POST --input <file>`. If the result is uncertain, check existing reviews before retrying.

Report the review URL or PR URL and the number of inline and general findings. Approval and change-request decisions belong to the reviewers.
