# External package qualification (preview)

Use a trusted PyPI candidate record from external discovery and an already downloaded artifact. No installation or import is performed.

```sh
gitev-package-qualify --candidate candidate.json --artifact demo.whl --python-version 3.11 --allow-license MIT --online
```

Online opt-in sends package name and version to OSV. Offline or unavailable OSV blocks qualification. Exact declared license allowlist matching is not SPDX legal validation. Artifact hash is checked against supplied metadata, not authenticated provenance. No transitive dependency resolution, wheel compatibility check, SBOM or execution authorization. A positive result is review_only. OSV tests use fixtures.
