# Next improvements

These are proposed work, not implemented features.

1. **Versioned policy configuration.** Allow a reviewed ordering policy while storing its exact content and version in every plan. Test that malformed configuration cannot silently change priority.
2. **Snapshot comparison.** Compare two plans to show newly opened, newly resolved, reassigned, and overdue items. Preserve the difference between supplied closure and verified remediation.
3. **Evidence handoff.** Add an explicit import workflow from Security Evidence Pipeline that requires the analyst to supply missing ownership and business context, rather than inferring it.
4. **Dependencies and capacity.** Let a reviewer document a justified override when remediation depends on another team or change window. Display both the base queue and the reason for any override.
5. **Snapshot directory publication.** Write each JSON/HTML pair into a fresh snapshot directory and update a pointer only after both outputs succeed, with tests for interrupted writes.

Before using real findings, agree on field meanings, ownership, retention, and review cadence with the team that will act on the plan. No ticketing-system integration or recurring task is configured by this repository.
