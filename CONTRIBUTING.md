# Contributing

Bug reports, ideas, and pull requests are welcome. For a security problem, follow [SECURITY.md](SECURITY.md) instead of opening an issue.

## Before you start

- For anything bigger than a small fix, open an issue first, so we can agree on it before you spend time.
- [docs/](docs/README.md) explains the design, and the [README](README.md#setup) shows how to run the app.

## Make a change

1. Fork the repo and create a branch from `main`.
2. Write a test for backend changes. The tests need the Docker services from the setup.
3. Run the checks:

   | Where | Commands |
   | --- | --- |
   | `backend/` | `pytest`, `ruff check .`, `ruff format --check app tests alembic`, `mypy` |
   | `frontend/` | `npm run lint`, `npm run build` |

4. For a page, check it at 360, 768, and 1280 px, in the light and dark theme, and with only the keyboard.
5. Open a pull request that says what changes and why.

## Code style

- **Backend:** routers call services, and services use the models. Every database change needs an Alembic migration.
- **Frontend:** semantic HTML, BEM class names, and the colors in `tokens.css`.
- **Secrets:** they only go in `.env`, which is never committed. Tests use made-up values.
- **Commits:** short messages that say what the commit does, such as `Add login and logout`.

By contributing, you agree that your work is shared under the [MIT license](LICENSE).
