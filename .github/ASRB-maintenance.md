# ASRB maintenance

For site changes, work on an asrb-health-* branch or open a pull request to main. Check the ASRB health run before merging. Direct main pushes run checks alongside Pages and can deploy before failures appear. Inspect the Actions job log for page names and failed checks. Live checks use Toronto dates with a grace period until 05:00 for the quiz.

Keep the Report a bug email link in each listed page footer. Use only the public page address. Omit visitor data and URL parameters. Triage reports privately and avoid publishing sender information.

* P0 — Service unavailable or serious security issue. Contain the problem first.
* P1 — Essential feature broken. Prioritize a fix or revert.
* P2 — Layout or compatibility problem.
* P3 — Cosmetic issue.

For a regression, identify the last successful deployment, revert only the offending change on a new branch, run the checks, and verify Pages after merging. Preserve later research publications and unrelated edits. Daily Five is a separate deployment.
