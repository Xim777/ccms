# Milestone Branch Workflow

The planned engineering milestones M0–M8 are complete and integrated into `main`. No milestone is currently active.

For future maintenance or extensions:
1. Update local `main` and create a focused branch from it.
2. Implement only the relevant change on that branch.
3. Pull the branch locally and run relevant checks; report the actual results.
4. Review code and documentation changes.
5. Obtain explicit approval before merging.
6. Confirm the merge on `main` before deleting the branch.

For defects, use a focused `fix/<short-description>` branch. Do not force-push or commit unverified experimental work directly to `main`.

The original milestone plan and completion record are in [MILESTONES.md](../MILESTONES.md).
