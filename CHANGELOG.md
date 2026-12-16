# Changelog

## Unreleased

- `reprojob kaggle collect` and `kaggle verify` warn when the job exited 0 but the kernel did not match the lock, or exact checks differed without being enforced. The new `--strict` option turns these warnings into exit `3`.
- A lockfile without a `lock.packages` list now checks every pinned package, so `matches_lock` no longer passes on the Python version alone. This can turn `matches_lock` from true to false for existing configs.
- `lock.packages` without `lock.file` is now a config error (before, the packages were silently not checked).

## 0.1.0 (2026-12-07)

- Run declarative jobs in isolated working directories and record Git, environment, input, and output provenance.
- Fetch Git data branches by resolved commit and verify the mounted files against content inventories.
- Build deterministic offline Kaggle bundles and verify asynchronous results against submission receipts.
- Verify dataset checksums and licence files before publishing to private Hugging Face or Kaggle datasets.
