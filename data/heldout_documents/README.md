# Held-out documentation (D-009)

13 official pages from five providers the pilot never used (Census, Treasury TIC + Fiscal Data, Eurostat, Alpha Vantage), snapshotted 2026-12-18. The ECB API overview returned an error and is missing.

**Rule: nobody reads these when writing rules, prompts or few-shot examples.** They are opened only to build the E6 documentation-disjoint split. `tests/test_heldout_guard.py` fails if any code under `src/` refers to this folder.

Known useful structure (from the fetch report, not from reading these files into rules): Treasury TIC changed its release time from ~9:00 to 16:00 ET on 2014-09-16 (a natural policy-version case); Census releases at 8:30 or 10:00 ET; Eurostat discloses limited pre-release access; Alpha Vantage separates realtime and 15-minute-delayed entitlements (a recipient-tier case).
