# Contributing to JEIP

## Commit Format

All commits follow [Conventional Commits](https://www.conventionalcommits.org/). Every commit message must use one of the prefixes below.

| Prefix       | When to use                                      | Example                                           |
|:-------------|:-------------------------------------------------|:--------------------------------------------------|
| `feat:`      | New user-facing functionality                    | `feat: add issue quality scoring endpoint`        |
| `fix:`       | Bug fix                                          | `fix: handle null sprint field in scorer`         |
| `chore:`     | Maintenance that doesn't change behaviour        | `chore: upgrade FastAPI to 0.115`                 |
| `docs:`      | Documentation only                               | `docs: add architecture diagram`                  |
| `test:`      | Adding or updating tests                         | `test: add edge cases for embedding service`      |
| `refactor:`  | Code restructuring without behaviour change      | `refactor: extract cache logic into CacheProvider`|

### Rules

- Use the imperative mood: "add feature" not "added feature".
- Keep the subject line under 72 characters.
- Reference the component in scope when useful: `feat(backend): add health endpoint`.

## Running Tests

```bash
# Backend unit tests
cd backend
pip install -e ".[dev]"
pytest tests/ -v

# Frontend tests
cd forge-app
npm test
```

## Running the Evaluation Suite

The evaluation suite runs our quality scoring and anti-gaming gates against a golden dataset of 65 benchmark tickets.

```bash
# Run only fast unit tests (excluding benchmarks)
cd backend
pytest -m "not benchmark"

# Run the full evaluation suite (benchmarks)
cd backend
pytest -m benchmark
```

### Expected Output & Verification

A passing evaluation suite ensures all good tickets score above threshold (>=70), bad tickets are correctly flagged below threshold (<=44), and gaming tickets are structurally blocked below the critical threshold (<=54).

Example output of a passing benchmark execution:
```text
=== 8 passed, 19 deselected, 64 warnings in 4.12s ===
```


## Branch Naming Convention

| Pattern              | Purpose                              | Example                          |
|:---------------------|:-------------------------------------|:---------------------------------|
| `feat/<description>` | Feature branches                     | `feat/issue-scoring-endpoint`    |
| `fix/<description>`  | Bug fix branches                     | `fix/null-sprint-handling`       |
| `chore/<description>`| Maintenance branches                 | `chore/upgrade-dependencies`     |
| `docs/<description>` | Documentation branches               | `docs/api-reference`             |

Always branch from `main`. Rebase before merging.
