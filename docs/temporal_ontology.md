# Temporal ontology (draft v0)

Distinct clocks. None of them is collapsed into another.

| Clock | Meaning | Example |
|---|---|---|
| `reference_period` | What the data describes | Q3 2026; CPI for Nov 2026 |
| `observation_time` | When a measurement was taken | USGS gauge reading at 14:15 local |
| `source_publication` | Source's own release/acceptance stamp | EDGAR acceptance datetime |
| `scheduled_release` | Pre-announced release time | BLS calendar 08:30 ET |
| `route_availability` | First time accessible via route r to recipient p | SEC website availability (not recorded by SEC) |
| `provider_receipt` | When a downstream provider received it | vendor feed ingestion |
| `local_receipt` | When our system fetched it | crawler first-seen |
| `validation_complete` | When processing/approval finished | USGS provisional → approved |
| `supersession` | When a newer version replaced it | 10-K/A acceptance; ALFRED new vintage |
| `policy_effective` | When a distribution policy took effect | PDS process change date |

## Evidence states for a time value
| State | Representation | Can prove `A`? |
|---|---|---|
| `exact` | instant + precision (second/minute/day) | yes, at stated precision |
| `interval` | `(lower, upper]`, e.g. last-absent / first-seen | yes outside the interval |
| `scheduled` | announced instant | lower bound only, unless guaranteed |
| `typical` | latency distribution text, no guarantee | no |
| `unknown` | null + reason | no |

## Precision
Date-only values are intervals spanning the whole day in the source timezone, never midnight UTC. Original timezone and precision are stored alongside a normalised UTC value.

## Policy versioning
Each policy statement has `effective_from`, `effective_to` (nullable) and an evidence span from a pinned, hashed document snapshot. The resolver selects the version in force at `t`.
