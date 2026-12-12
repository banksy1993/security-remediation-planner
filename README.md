# Security Remediation Planner

[![Tests](https://github.com/banksy1993/security-remediation-planner/actions/workflows/tests.yml/badge.svg)](https://github.com/banksy1993/security-remediation-planner/actions/workflows/tests.yml)

Turn supplied security findings into an explainable work queue with accountable owners, due dates, and a management report.

This offline Python CLI produces JSON and a standalone HTML report. It makes the prioritization rule visible, identifies overdue and unassigned work, and keeps resolved items outside the active queue. It uses only the Python standard library and never connects to AWS, ticketing systems, or other services.

## Company use case

After an assessment, a small security consultancy can add agreed owners, due dates, and business context to its findings and generate a consistent review agenda. The report gives a client or internal manager a visible queue plus overdue and unassigned work to discuss. Analysts still approve the order and verify closure; the tool organizes those decisions rather than making them on the company's behalf.

## Quick start

Use Python 3.11 or newer. No package installation is required.

```sh
python remediation_planner.py examples/findings.json --as-of 2026-12-12 --output-dir reports
```

Open `reports/plan.html` in a browser. Use `reports/plan.json` for downstream processing. The output directory defaults to `reports`; use a new directory to retain earlier snapshots. On Windows, use `py -3` in place of `python` if needed.

The sample is entirely synthetic and uses fictional assets and team names. Its expected summary is **4 active, 2 overdue, 1 due today, 1 unassigned active, and 1 resolved**. Download and open the [included HTML example](docs/example-output/plan.html), or inspect its [JSON plan](docs/example-output/plan.json).

Run the automated checks:

```sh
python -m unittest discover -s tests -v
```

## What decides the queue

Active findings (`open` and `in_progress`) come first, ordered by these fields, in this exact sequence:

1. Severity: `critical`, `high`, `medium`, `low`, `informational`.
2. Business criticality: `critical`, `high`, `standard`.
3. Internet exposure: `true` before `false`.
4. Earliest due date.
5. Case-sensitive finding ID, ascending, as a stable final tie-break.

Resolved findings follow, sorted by ID, with no queue position. An `in_progress` item receives the same ordering treatment as an `open` item.

This means an upcoming critical finding can appear before an overdue low-severity finding. Due status is shown separately so missed commitments stay visible. A due date equal to `--as-of` is **due today**, not overdue. Past dates are overdue by whole calendar days. Resolved records retain their supplied dates but do not count as overdue, due today, or unassigned active work.

The rule is a transparent operational starting point. It is not a validated risk score, probability of compromise, regulatory SLA, or promise that this is the right order for every organization. Analysts must review evidence, dependencies, available capacity, and urgent exceptions.

## Input contract

Provide a JSON array. Every finding must have exactly these fields:

| Field | Accepted value |
| --- | --- |
| `id` | Nonempty, unique, case-sensitive string without surrounding whitespace |
| `title` | Nonempty string |
| `asset` | Nonempty asset label |
| `severity` | `critical`, `high`, `medium`, `low`, `informational` |
| `business_criticality` | `critical`, `high`, `standard` |
| `internet_exposed` | JSON boolean `true` or `false` |
| `owner` | Nonempty string, or `null` for unassigned |
| `status` | `open`, `in_progress`, `resolved` |
| `due_date` | Valid calendar date, exactly `YYYY-MM-DD` |

See [examples/findings.json](examples/findings.json) for a full example. Dates and priority inputs must be chosen by the analyst; the program does not invent them. Unknown or missing fields, duplicate keys/IDs, blank owners, invalid dates, and incorrectly typed values are rejected.

Input values are preserved under each output record's `finding` key. Derived fields live under `planning`; the source file is never modified. Empty input is allowed and explicitly reports that no findings were supplied, without declaring the environment secure.

This schema differs from [Security Evidence Pipeline](https://github.com/banksy1993/security-evidence-pipeline): a deliberate analyst step is needed to add assets, business criticality, exposure, owners, and due dates. There is no automatic conversion or evidence verification.

## Outputs and failure behavior

`plan.json` contains the snapshot date, ordering policy, summary, limitations, original finding values, queue positions, due states, owner states, and ordering factors. `plan.html` presents the same plan with all supplied text HTML-escaped. No supplied references are fetched or turned into active links.

Validation completes before the output directory or files are created. Invalid input exits nonzero and preserves existing outputs. Each output file is replaced atomically, but the two-file set is **not** one transaction: a filesystem error can leave one updated file and one older file. Check both files after a write failure. The tool rejects an input path that resolves to either output path.

Keep real customer findings and reports outside public repositories. The ignored `private-data/` and `reports/` folders are conveniences; they are not access controls and do not remove files already committed.

## Project notes

- [Design and tradeoffs](docs/design.md)
- [Practical next improvements](docs/next_steps.md)
- [Tests](tests/test_remediation_planner.py)
- [GitHub Actions configuration](.github/workflows/tests.yml) for Python 3.11, 3.12, and 3.13

Local validation: 23 tests passed on Python 3.12.16. [GitHub Actions](https://github.com/banksy1993/security-remediation-planner/actions/runs/49012799052) passed all 23 tests and sample report generation on Python 3.11, 3.12, and 3.13.

Developed with AI assistance and checked with automated tests and synthetic data. This is a portfolio prototype; no customer deployment, verified remediation, or measured business savings are claimed.
