# RC3.1 Operator Deployment Kit

Install with `./scripts/install.sh`, activate `.venv`. Use a private directory outside the repositories (`mkdir -m 700 ~/gitev-secure-state`).

```
gitev-operator-grant init-key --trust-file ~/gitev-secure-state/trust.json --operator operator
gitev-operator-grant issue --config ~/gitev-runtime/runtime.json --plan plan.json --policy executor-policy.json --suite independent-tests --roots roots.json --image "$APPROVED_IMAGE_DIGEST" --trust-file ~/gitev-secure-state/trust.json --operator operator --out execution-grant.json --approve
```
Review plan and policy independently before approving. Grants expire after 300 seconds and are single use. Start with the existing RC2.5 CLI parameters. Never mount the trust directory into candidate containers. This is a local operator workflow, not a production security boundary. Native integration remains unverified.
