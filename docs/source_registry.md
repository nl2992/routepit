# Source registry

Machine-readable registry: `data/source_registry.yaml`. Each route and policy names the snapshotted documents that ground it (`data/raw_documents/manifest.jsonl`).

| Family | Routes | Recipients | View modes | Status |
|---|---|---|---|---|
| SEC EDGAR | website, data.sec.gov API, PDS feed | public, subscriber | current | website + PDS grounded; API latency to read |
| BLS | website, API v1, API v2 | public, registered_api_user | current | partial: "within seconds" not grounded |
| BEA | website, secure prerelease | public, authorised_prerelease | current | grounded |
| FRED/ALFRED | API, website | registered_api_user, public | current, real_time_period, vintage | grounded (API) |
| USGS | Water Data API | public | current | partial: telemetry latency not grounded |

Pilot allocation follows what is grounded: SEC (website vs PDS vs acceptance; policy versions 2025 and 2027), BEA (public vs prerelease, access vs permission), FRED/ALFRED (view mode and vintage). BLS and USGS cases are used only where the grounded fields suffice (API tiers, provisional vs approved).
