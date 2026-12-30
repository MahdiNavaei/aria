# Vendored Projects

The ARIA-owned `aria_extensions/` adapters in these directories are tracked. Upstream project checkouts are local-only, ignored by Git, and are fetched by `scripts/vendor-clone.sh` at immutable commit IDs. The bootstrap preserves the adapter directories and refuses to replace a different existing snapshot. The supply-chain contract lists only those four bootstrap-managed sources; optional MCP servers are separate integrations and are not claimed as materialized vendor snapshots here.

## Pinned upstream sources

| Project | Upstream | Pinned commit | Upstream license | Integration status |
|---------|----------|---------------|------------------|--------------------|
| browser-use | https://github.com/browser-use/browser-use | `fb2d8d0d31b2ad1203c291c9f304a53e833d360f` | MIT | Adapter compatibility needs runtime verification |
| skyvern | https://github.com/Skyvern-AI/skyvern | `0990e348aca02953e1dfda2ff53955d389cd27c3` | AGPL-3.0 | Adapter compatibility and distribution boundary need legal/runtime review |
| aihawk | https://github.com/feder-cr/Jobs_Applier_AI_Agent | `a0ed6e1d30ec79c73b411659baf17ccd4a1dc3c7` | MIT | Upstream was renamed and redesigned; legacy adapter compatibility is unverified |
| openadapt | https://github.com/OpenAdaptAI/OpenAdapt | `95c0ba7a15e104c825a052d463ea8da2732aa46b` | MIT | Adapter compatibility needs runtime verification |

The SHA pins make bootstrap repeatable; they do not establish integration compatibility or release approval. Skyvern's AGPL-3.0 code must remain outside any ARIA distribution unless its interaction and licensing obligations are reviewed. No upstream checkout is included in this repository.

## Updating

1. Review the upstream source and license at the proposed immutable commit.
2. Update the pin in `scripts/vendor-clone.sh` and this table together.
3. Run the bootstrap from a fresh checkout and confirm each `aria_extensions/` file remains intact.
4. Run the vendor integration checks against local fixtures before claiming support.
