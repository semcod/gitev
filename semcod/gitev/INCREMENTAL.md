# Incremental history preview

`gitev-benchmark --root ~/github --org semcod --all-refs --cache /tmp/gitev-history.sqlite`

Cache stores commit events, keyed by repository path, scanner version and commit SHA. Every run enumerates reachable non-merge commits; abandoned commits remain cached but do not enter the report. Shallow repositories and replacement refs bypass cache. Use a trusted local database, exclusive repository access during scans, and delete cache when changing Git configuration or scanner semantics. This is not a blob-level cache or parallel scanner. No remote fetch or repository modification is performed.
