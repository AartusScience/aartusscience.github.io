# ASRB maintenance

For site changes, work on an asrb-health-* branch or open a pull request to main. Check the ASRB health run before merging. Direct main pushes run checks alongside Pages and can deploy before failures appear. Inspect the Actions job log for page names and failed checks. Live checks use Toronto dates with a grace period until 05:00 for the quiz.

Keep the Report a bug email link in each listed page footer. Use only the public page address. Omit visitor data and URL parameters. Triage reports privately and avoid publishing sender information.

* P0 — Service unavailable or serious security issue. Contain the problem first.
* P1 — Essential feature broken. Prioritize a fix or revert.
* P2 — Layout or compatibility problem.
* P3 — Cosmetic issue.

For a regression, identify the last successful deployment, revert only the offending change on a new branch, run the checks, and verify Pages after merging. Preserve later research publications and unrelated edits. Daily Five is a separate deployment.

## Recovery

ASRB health checks prepare limited fixes on a temporary checkout. On main only, if anything changed and the local checks and Chrome tests passed, a separate job reproduces the exact tested tree, pushes a new commit and requests a Pages rebuild. Live checks run after the repair. Conflicting commits stop publication. Review any failed Actions run, including errors after a recovery push.

Automatic edits are limited to missing sitemap entries for recognized public pages, numerical evidence catalog labels on Explore and Mysteries, and restoring a missing referenced saturn.webp from the immediately preceding commit. Treat intentional removals by updating references and canonical metadata. Never regenerate user data or quiz answers.

To approve a rollback, review the latest main commit diff and its parent deployment first. In Actions, select ASRB health, Run workflow, main. Enter the current full 40-character SHA in approve_revert only to explicitly undo that entire single public content commit. Leave blank for routine checks. Merge commits, workflow and configuration changes require manual review. The revert is a new commit. Nothing rewrites history. Rollbacks can remove newly published pages, so confirm the complete diff. This is separate from the quiz host.

## Analytics-safe live checks

Use a dedicated maintenance browser/profile where possible. Before opening live science pages, visit https://aartusscience.org/privacy/?asrb-maintenance=on and confirm the maintenance/test exclusion is active. It persists in that browser on this origin, independently of the visitor opt-out. For direct entry to a live science page, append `asrb-maintenance=on` before the URL fragment. If the preference cannot be saved, do not continue live browser testing; use localhost or block the counter requests.

To end maintenance mode deliberately, open https://aartusscience.org/privacy/?asrb-maintenance=off and confirm it is inactive. This never clears the ordinary visitor opt-out. The legacy `asrb-traffic=off` link still opts the browser out as before; previously excluded browsers stay excluded until they explicitly choose Allow analytics on the privacy page. There is no homepage control, popup, account or visitor ID. Repeat setup for new profiles or after clearing site data. Automated tests must use mocked requests or localhost, not real analytics requests.
