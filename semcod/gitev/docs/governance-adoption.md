# Adoption preparation (not adopted)

Use a reviewed published full SHA from wellmanifest/new-project. Install goal and wellman in an isolated environment. Run `./adopt-governance.sh` for preview and `./adopt-governance.sh --apply` for actual adoption. Do not create managed files or ticket numbers manually. Use the adopted ticket generator, approved intent and canonical worktree tooling before implementation. The worktrees README currently does not establish a normative layout; resolve the pinned contract before creating worktrees. No publication or execution authority is granted by this preparation.

Docker example is offline analysis only. Create repos and reports directories and grant UID 10001 write access to reports. Local Ollama integration in Docker is deferred; native CLI retains loopback Ollama. Base image tag is a development default, not an attested digest. Existing organization mode fetches and merges cached repositories; use local mode for read-only analysis.
