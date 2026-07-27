# Test fixtures

Saved HTML responses used to exercise `parse_case_status()` without hitting
USCIS on every test run.

> **Heads up:** these are hand-written approximations of the USCIS response
> markup, not captures of live responses. They pin the parser against the
> structure we *believe* USCIS returns, which is enough to catch regressions in
> our own parsing logic — but it does **not** prove the parser handles the real
> page.
>
> **These cannot currently be replaced with real captures.** As of 2026-07-26,
> `egov.uscis.gov` sits behind a Cloudflare bot challenge and returns
> `403 Forbidden` with a "Just a moment..." interstitial to any plain HTTP
> client — the whole domain, not just this endpoint. Scraping it is therefore
> a dead end for this project; see the "Scraping is blocked" section in the
> root README for the options.
>
> If USCIS ever drops the challenge, capture real fixtures with:
>
> ```sh
> python tests/dry_run.py <RECEIPT_NUMBER> --save-html tests/fixtures/case_received.html
> ```
>
> Scrub any personal details (names, A-numbers, dates you'd rather not commit)
> before checking a real capture in.

| File | Represents |
| --- | --- |
| `case_received.html` | A normal in-progress case |
| `case_approved.html` | A terminal/approved status |
| `error_invalid_receipt.html` | USCIS's validation error page for a bad receipt number |
| `structure_changed.html` | A hypothetical USCIS redesign — status container missing entirely |
| `missing_title.html` | Status container present, but no `<h1>` inside it |
