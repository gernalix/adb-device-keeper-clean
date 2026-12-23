# ADB Device Keeper

This repository owns the Fedora keeper and its deployment and verification scripts.
Start with README.md and project-capsule.yaml. Keep configuration, host bindings,
serials, transport addresses, logs and pairing keys outside Git. Maintain the
existing redacted Git identity for both author and committer.

Keep local checks offline on Fedora. The protected main branch also requires
the GitHub Actions job `deterministic` on the exact candidate commit. Use
synthetic fixtures only, read-only permissions and SHA-pinned actions.
Use `bash tests/test_keeper.sh` for synthetic keeper and recovery tests and
`python3 -B -m unittest discover -s tests -p test_ci_routing.py` for routing.
Use the capsule's isolated full check for changes to either boundary.

Develop in a separate worktree. Coordinate overlapping paths, serialize
integration on main and keep other writers' work intact. Do not change NV.txt
for ordinary commits. Verify the canonical remote SHA after a fast-forward.

Keep offline validation independent of live operations. Do not deploy, restart
the unit, change connectivity or interact with a device during verification.
Before any separately authorized physical session, follow the identity gate and
consent rules in README.md. Stop when identity or consent is uncertain.
Never automate unlocking or retain an unlock secret.
