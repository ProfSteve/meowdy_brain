# Agent & Contributor Guidelines — `meowdy_brain`

When making changes to `meowdy_brain`, keep compatibility with **Meowdy Workbench (`mwb`)**. Full details live in `docs/architecture/workbench-compatibility.md`, and the example service manifest is in `workbench.example.json`.

## Key Rules

- **Honor `$PORT` / `--port` and bind `0.0.0.0`**: Never hardcode `:8000` or `127.0.0.1` in launch scripts, CLI entrypoints, templates, redirects, callbacks, or CORS origins. Use relative paths (`/api/...`, `/static/...`) or derive origins from the request.
- **Preserve `Procfile` for Cloud Run**: `Procfile` keeps `-b :8080` for Cloud Run's no-build runner. Do not break it when adjusting local/workbench launch flows.
- **Use a project-local `.venv`**: Keep dependencies installable idempotently and non-interactively without `sudo` via:
  `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-docs.txt`
- **Run foreground processes cleanly**: Launch servers in the foreground (using `exec` in bash wrappers) and log unbuffered to stdout/stderr so `mwb` streams logs and handles `SIGTERM` cleanly.
- **Resolve paths relative to repo root & keep startup idempotent**: Resolve `data/meowdybrain.db`, `.env`, `templates/`, `static/`, and `schema/` via repo root / `Path(__file__)`, and keep DB initialization/migrations idempotent and non-interactive.
- **Keep `mkdocs.yml` port-agnostic**: Do not add `dev_addr` (e.g. `127.0.0.1:8000`) or an absolute `localhost` `site_url` to `mkdocs.yml`. Also avoid relative links inside `docs/` that point outside `docs/` so `mkdocs build --strict` continues to pass.
