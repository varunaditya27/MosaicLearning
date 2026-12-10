<div align="center">

# Contributing

How to propose a change to Mosaic Learning.

</div>

1. Run the stack with [`docs/RUNNING.md`](docs/RUNNING.md) and run the tests of the unit you change (the commands are listed there).
2. Read [`AGENTS.md`](AGENTS.md). It sets what each unit owns, what may not be invented, and the privacy rules for minors' data. A change that crosses a unit, or touches `contracts/`, is raised as an issue first.
3. Work on a short-lived branch and open one pull request per concern. A change to `contracts/` is always its own pull request, with a line in `contracts/CHANGELOG.md`.
4. Keep the unit's doc true. If behaviour changed, the doc changes in the same pull request.
5. Use only fictional data in code, tests, prompts and screenshots. Never commit NCERT text or PDFs, `.env` files, or audio of real people.
6. Commit messages are one short imperative line.
