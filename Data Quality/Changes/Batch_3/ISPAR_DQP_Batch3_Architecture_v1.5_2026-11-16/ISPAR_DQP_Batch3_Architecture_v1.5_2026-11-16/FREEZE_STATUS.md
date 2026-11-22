# Architecture Freeze Status — v1.5
Date: 16 November 2026

v1.5 is v1.4 with the four changes and two corrections listed at the top of README.md, and the manifest of the files in force on 16 November 2026. The text below describes the v1.4 baseline.

STATUS: FROZEN ARCHITECTURAL BASELINE

The shared ISPAR/DQP architecture is frozen at v1.4 for Batch 3 integration. v1.4 has the code of v1.3 and a manifest that names the Clean folder files for 14 index-editions. v1.3 retains the v1.2 pre-check bridge and approved comparison-factor design, and corrects the interpretation of isolated cross-country numerical equalities: they are INFO-only collision diagnostics. Systematic row/country displacement remains REVIEW.

This freeze covers:
- shared manifest contract;
- compiled governance-rule consumption;
- executable rule projection;
- cleaning-gate status contract;
- ValidatedInputBundle;
- input provenance / fingerprints;
- propagation graph;
- DQP/UCE/Generator common boundary;
- frozen-vintage vs latest-ISPAR-DB diagnostic comparison;
- generic normalization utilities.

This freeze does NOT mean:
- every DQP vintage has been reconciled;
- every REVIEW/HOLD is closed;
- Batch 4 or Batch 5 is complete.

Future data corrections and new vintage rows are normal data/configuration changes.
A change to the frozen architecture itself requires an explicit architecture revision.

## v1.4 closed-rule propagation repair — 11 November 2026
The executable gate now consumes previously approved geographic/missing-value decisions rather than rediscovering them as active findings:
- GCI 2024 LAO cross-country equality remains diagnostic only and non-blocking;
- WPF 2026 applies the approved identities Liechtenstein=LIE, Cyprus=CYP and Northern Cyprus=XNC at ingestion;
- IDI 2024 treats raw `n.a.` as an approved missing token and accepts historical `ANT` as Netherlands Antilles without collapsing it to successor territories.
Targeted reruns on the real WPF and IDI files pass. These are propagation fixes, not new methodological decisions.
