# Data and publication notes

- This private repository packages the current semiconductor capstone only; Olist is excluded.
- Financial EDA cutoff is 2026-10-05; monitor snapshots after that date are separate source versions, not an updated certified panel.
- `data_manifest.json` records SHA-256 and original bytes for preserved project files. ZIP volumes preserve bulky files byte-for-byte. Small code/report copies preserve their source contents; new packaging docs and scripts are additional files.
- Local virtual environments, caches, backend API run logs, duplicate archives and the rebuildable backend SQLite index are intentionally omitted.
- Accounts and remaining entitlements: `outputs/semiconductor_eda/verification/accounts_required.md`.
- Provider market data, document mirrors and issuer material require separate rights analysis before redistribution or commercial use. Private repository visibility is not a substitute for that analysis.
- Acquisition scripts make public network requests. Respect provider terms and rate limits. Rebuilding from cached data and fetching refreshed data are different actions.
- Historical, provisional and latest files remain distinctly named. Use `*_current*` numeric outputs and the root README's named latest PPT; do not use earlier reports to certify current data.
