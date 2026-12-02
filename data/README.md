# Frozen data and measurement conventions

The frozen CSV inputs are included as text resources for local and Colab
execution. The owner confirmed the required distribution rights on
1 December 2026. Credentials, live API access and ZIP downloads are unnecessary.
The original CSV bytes and metadata are preserved; their download-time
redistribution notes refer to the earlier local-only snapshot.

`manifest.json` and the same-stem `.meta.json` sidecars record provider,
retrieval time, token-free URLs, transformations, fields and SHA-256 checksums.
`returnlab.notebooks.verify_inputs()` checks the panel and all native inputs.

- Equities/ETFs use EODHD `adjusted_close` (splits/dividends); raw OHLC is
  retained for session reconciliation. Do not add dividends twice.
- EURUSD is USD per EUR spot, without interest-rate carry or funding.
- Bitcoin is USD spot with its native calendar retained; joint comparisons
  sample benchmark equity dates and do not imply synchronous executable quotes.
- No missing levels are forward-filled. Separate sample starts distinguish
  the long benchmark from the common cross-asset grid.
- The vendor history is a frozen current-vintage download, not point-in-time
  history. Later adjustments or corrections can change a fresh download.

To study new data, create a new snapshot path, preserve the old files, update
`config.json` and register the new hashes/provenance. Do not overwrite or
silently relabel these frozen inputs. The examples describe historical data,
not deployable trading strategies or guarantees about future outcomes.
