# Project status (2026-12-25)

See [VERIFICATION.md](VERIFICATION.md) for what was and was not tested.

## Known limitations
- One document is processed at a time; upload files one by one.
- Only largest-gap revenue-expense questions are calculated directly, from one table. A table missing its last rows cannot be detected.
- Run a single backend process.
- No user accounts; intended for local use only.

## Not supported
- Questions about images or charts: the current source has no visual pipeline.

## Future scope
Visual question answering, cross-document comparison, background processing.
