# Design decisions

## Decision supported

The report supports a security program review: which supplied findings are in the active queue, which lack an owner, and which are past an agreed date? It does not determine whether a vulnerability exists or whether a system is secure.

## Determinism

`--as-of` is mandatory. There is no implicit current date, local timezone, network call, random value, or generated-at timestamp. Strict calendar dates eliminate timezone ambiguity for this small work-planning use case. Due dates are commitments supplied by the analyst, not calculated SLAs.

Active ordering is lexicographic: severity, business criticality, internet exposure, due date, and case-sensitive ID. Reversing input order leaves both outputs identical. The final ID tie-break prevents unexplained movement between snapshots.

## Why there is no score

A numeric score can imply a precision the available inputs do not support. Ordered factors expose the policy directly. They also expose its limits: a severe future-due issue will outrank a low-severity overdue issue. Overdue totals and row labels remain visible, and a human must resolve competing commitments.

The current policy is fixed in code so one sample has one reproducible explanation. A future configurable policy should be schema-validated, versioned, and embedded in each report.

## Source assertions and derived fields

The tool checks structure and types. It does not verify severity, business criticality, exposure, owner, dates, or status. Every original field remains under `finding`; calculated fields are under `planning`. Blank owner strings are rejected, while `null` explicitly denotes unassigned work. Resolved records remain visible but do not contribute to active queue metrics. A resolved label is not a closure attestation.

## Failure boundaries

The whole document is validated before any output is created. Unknown fields and duplicate JSON keys are rejected rather than silently discarded. Output HTML escapes supplied text, contains no JavaScript, loads no remote assets, and makes no network requests. JSON retains the original strings; downstream systems must apply their own output encoding.

Individual files use temporary files plus atomic replacement. The pair is not a transactional snapshot. Disk or permission errors may leave different generations of JSON and HTML; callers must check the exit code and both files. There is no rollback mechanism or backup history. Use a fresh output directory for each retained snapshot.

The CLI rejects source paths resolving to output paths. It does not implement an operating-system sandbox, protect against hostile concurrent filesystem changes, or impose input-size limits. Use trusted local storage and appropriately sized files.

## Validation evidence

Tests cover ordering precedence, stable ties, due-date boundaries, leap-date validation, resolved treatment, input preservation, strict types/schema, duplicate keys and IDs, empty input, HTML escaping, required snapshot dates, CLI errors, output preservation, and source/output collisions. Synthetic report generation is included in CI.

The repository was developed with AI assistance. Tests support the stated behavior; they do not prove suitability for production or validate a business's prioritization policy.
