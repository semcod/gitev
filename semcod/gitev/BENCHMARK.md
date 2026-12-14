# Organization benchmark v0.30

Run `gitev-benchmark --root ~/github --org semcod --days 90 --all-refs > report.json`.
The scanner is read-only and reuses the existing Git history analyzer. Windows
are anchored to the newest observed commit across the scanned organization.
Only local repositories with a .git entry are scanned. HEAD is the default;
--all-refs includes locally available refs. Merge commits are excluded.
History completeness refers only to the scanned local inventory and shallow
status, not completeness of the remote organization. Python function changes
use AST fingerprints; other supported languages have file-level counts only.
Rename continuity, parser failures, and dependency qualification are limitations
of the existing scanner. No extraction is authorized by this report.
