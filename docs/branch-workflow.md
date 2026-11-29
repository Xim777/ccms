# Milestone Branch Workflow

Keep `main` stable. Work on one milestone branch at a time.

## For each milestone
1. Update local `main` and create `milestone-N-short-name` from the latest `main`.
2. Tell the project assistant the exact branch name before remote implementation begins.
3. Implement and commit only relevant milestone changes on that branch.
4. Pull the remote branch locally and run relevant checks/tests. Do not claim validation until the output is reviewed.
5. Review the diff, update milestone and known-issue documentation, and confirm exit criteria.
6. Ask for explicit approval before opening/merging the PR. Merge only after local verification and approval.
7. Confirm merged `main` locally before deleting milestone branches.

## If a defect appears
- Fix milestone-related defects on the active branch.
- For an unrelated urgent fix, create a separate `fix/...` branch from `main`, validate and merge it, then update the milestone branch as needed.
- Never force-push or commit experimental/broken work to `main`.
- Do not delete a milestone branch before its merge has been confirmed.

## Active milestone
See [MILESTONES.md](../MILESTONES.md) for the current branch and exit criteria.
