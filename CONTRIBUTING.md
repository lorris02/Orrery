# Want to work on Orrery?

Go for it. Bug reports, ideas and code all help.

If you found a security problem, don't open an issue. Follow [SECURITY.md](SECURITY.md) so it can get fixed before everyone knows about it.

## Just reporting a bug

[Open an issue](https://github.com/lorriscdz/orrery/issues/new) and tell me what you did, what happened and what you thought would happen. A screenshot helps a lot. Issues are public, so leave out your email and anything private.

## Changing the code

Small fix? Just send it. For something bigger, open an issue first so we can talk about it. I don't want you to spend a weekend on something I can't merge.

1. Fork the repo and make a branch from `main`.
2. Get the app running. The steps are in the [README](README.md#run-it-yourself).
3. Make your change. If it's in the backend, add a test for it.
4. Run the checks, because GitHub runs them too:

   ```powershell
   # in backend/, with Docker running
   pytest
   ruff check .
   ruff format --check app tests alembic
   mypy

   # in frontend/
   npm run lint
   npm run build
   ```

5. Changed a page? Look at it at 360, 768 and 1280 px, in light and dark. Then put the mouse away and try it with only the keyboard.
6. Open a pull request and say what you changed and why.

## How the code is set up

In the backend, routers call services and services use the models. If you change a table, add an Alembic migration.

In the frontend, class names follow BEM and colors come from `tokens.css`. Don't write a color straight into a component, it will probably look wrong in the other theme.

Secrets go in `.env` and never in a commit. Tests use fake values.

Whatever you send is shared under the same [MIT license](LICENSE) as the rest.
