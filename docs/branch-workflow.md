# Milestone Branch Workflow

Keep `main` stable. Work on one milestone branch at a time.

## For each milestone
1. Start from the latest `main` and create a branch named `milestone-N-short-name`.
2. Commit only changes relevant to that milestone. Keep commits small and descriptive.
3. Pull the branch locally and run the relevant checks/tests. Do not merge code that has not been run.
4. Review the diff, update milestone/known-issue documentation, and confirm the milestone exit criteria.
5. Merge the branch into `main` (prefer a pull request so the diff and checks are visible).
6. Confirm `main` contains the merged work, then delete the completed milestone branch.
7. Create the next milestone branch from the updated `main`.

## If a defect appears
- Keep the defect fix on the active milestone branch.
- If it is an unrelated urgent fix, create a separate `fix/...` branch from `main`, validate and merge it, then rebase or update the milestone branch from the new `main` as appropriate.
- Never force-push or commit experimental/broken work to `main`.
- Do not delete a milestone branch before its merge has been confirmed.

## Current branch
`milestone-1-dataset-audit` — M1 audit script and findings report. Merge only after the local audit script runs successfully and its output is checked.
