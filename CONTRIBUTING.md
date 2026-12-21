# Contributing to Flask-HTMLmin

Thanks for your interest in contributing!

## Development Setup

You need Python 3.11 or newer, and pip 25.1 or newer for `--group`.

```bash
git clone https://github.com/hamidfzm/Flask-HTMLmin.git
cd Flask-HTMLmin
python -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e . --group dev
```

## Development Commands

```bash
.venv/bin/pytest                                         # Tests (test.py)
.venv/bin/flake8 . --extend-exclude .venv --count --show-source --statistics    # Lint
.venv/bin/mypy --strict flask_htmlmin                    # Type check
```

CI runs the same three on Python 3.11 to 3.15.

The minifying itself is done by [fastmin](https://github.com/hamidfzm/fastmin); report wrong minified output there, with the input that shows it.

## Conventions

- **Commits and PR titles**: [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`). PRs are squash merged, so the PR title becomes the commit on `main`; CI checks the title and labels the PR for the release notes (PRs from forks are labelled by hand). A breaking change also needs `!` in the title (e.g. `feat!:`) and the `breaking` label, which is added by hand.
- **No new dependencies**: the package depends only on Flask and fastmin.
- **Tests**: a change in behaviour needs a test in `test.py`.
- **Types**: the package ships `py.typed` and is checked with `mypy --strict`; keep it passing.

## Workflow

1. Check the [GitHub Issues](https://github.com/hamidfzm/Flask-HTMLmin/issues) for open tasks, or open one first for a larger change.
2. Create a branch from `main` (e.g. `fix/streamed-responses`).
3. Make your changes and run the checks above.
4. Open a pull request using the [PR template](.github/PULL_REQUEST_TEMPLATE.md) and include `Closes #N` when it fixes an issue.

`main` only accepts changes through pull requests, with a linear history, after the title and test checks pass.

## Releases

The maintainer sets the version in `pyproject.toml` in a pull request, then runs the **Release** workflow from the Actions tab with that version. It tags `main`, publishes to PyPI with trusted publishing, and creates the GitHub release with notes generated from the merged PRs.

## Reporting Issues

- **Bugs**: use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.yml).
- **Features**: use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.yml).
- **Security**: see [SECURITY.md](SECURITY.md); do **not** open public issues for vulnerabilities.

## License

By contributing, you agree that your contributions will be licensed under the [BSD 3-Clause License](LICENSE).
