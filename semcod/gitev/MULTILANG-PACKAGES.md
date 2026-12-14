# Multi-language package discovery

Use `gitev-multilang-discover --ecosystem npm --name @scope/lib --online`.
Cargo and Composer are supported; Composer requires an explicit version.
Metadata only: no installation, vulnerability verification or authorization.
Tests use fixtures, not live registries. Composer compressed metadata is not expanded;
records missing identity fail closed. Cargo dependencies are not retrieved.
