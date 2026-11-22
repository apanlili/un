# Batch 4 — historical cross-country chance-match / placebo test

## Question
Does an index value that is absent from its own country's historical series but equal to another country's historical value provide evidence that the value was copied from the other country?

## Test
For each flagged KPI/country:
1. use the publisher value at the precision visible in the current DQP finding;
2. count how many other countries' historical series contain the same value at that precision;
3. calculate the empirical probability that a randomly chosen other country's series contains that value;
4. build a country-by-country match matrix for the whole KPI;
5. run 3,000 fixed-seed random permutations of country labels and record the number of matches expected under random reassignment.

The test does not infer provenance from numerical equality. It measures how informative the equality is.

## Decision rule
- A cross-country match is never by itself evidence of copying.
- High collision prevalence closes the copy-suspicion flag.
- A rare collision may remain contextual evidence, but if a stronger source-vintage, coverage, identity or branch problem already exists, the finding is routed to that problem instead.
- No source value is changed by this test.

## Result
All 10 current copy-suspicion findings are removed as standalone data-error claims.
GCI and EGDI have no remaining cleaning-gate issue from these findings.
WPS/FII retain their independent source-vintage reviews.
LNOB retains its independent manifest/branch HOLD.
