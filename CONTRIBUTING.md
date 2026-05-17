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

```bash
# Score the benchmark dataset and produce a quality report
cd backend
python -m pytest benchmark/ --benchmark
```

## Branch Naming Convention

| Pattern              | Purpose                              | Example                          |
|:---------------------|:-------------------------------------|:---------------------------------|
| `feat/<description>` | Feature branches                     | `feat/issue-scoring-endpoint`    |
| `fix/<description>`  | Bug fix branches                     | `fix/null-sprint-handling`       |
| `chore/<description>`| Maintenance branches                 | `chore/upgrade-dependencies`     |
| `docs/<description>` | Documentation branches               | `docs/api-reference`             |

Always branch from `main`. Rebase before merging.
