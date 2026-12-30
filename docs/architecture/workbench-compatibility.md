# Meowdy Workbench Compatibility Guidelines

These guidelines ensure `meowdy_brain` works cleanly with Meowdy Workbench (`mwb`) when launching both the Flask web app and the Material for MkDocs wiki alongside other local Meowdy services.

## 1. Honor `$PORT` and Bind `0.0.0.0`

- Never hardcode `:8000` or `127.0.0.1` in local launch scripts or CLI entrypoints.
- Any launch script or CLI entrypoint must read `${PORT:-8080}` (or accept `--port`) and bind `0.0.0.0` so both `localhost:<port>` and `penguin.linux.test:<port>` work.
- Avoid hardcoding `http://localhost:8000` or `http://localhost:8080` inside templates, redirects, OAuth/callback URLs, or CORS origins — use relative paths (`/api/...`, `/static/...`) or derive the origin from the incoming request.
- Note: `Procfile` retains `-b :8080` specifically for Cloud Run's no-build runner, while local and `mwb` launches honor `$PORT` / `{port}`.

## 2. Keep Dependencies in a Project-Local `.venv`

- Use `.venv` at the repo root (e.g. `~/Projects/meowdy_brain/.venv`). `meowdy-workbench` auto-detects `.venv`, sets `VIRTUAL_ENV`, and prepends `.venv/bin` to `PATH`.
- Keep setup idempotent and non-interactive (no prompts, no `sudo`) so `setup_command` works cleanly:

  ```bash
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-docs.txt
  ```

- Ensure runtime server dependencies (`flask`, `gunicorn`) in `requirements.txt` and docs dependencies (`mkdocs`, `mkdocs-material`) in `requirements-docs.txt` remain installable into the shared `.venv`.

## 3. Run in the Foreground & Shut Down Cleanly on `SIGTERM`

- Launch the server in the foreground so `mwb` streams live logs and kills the process group cleanly on Stop:

  ```bash
  python3 -m gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --threads 4 --reload --access-logfile - --error-logfile - app:app
  ```

  or for development via the Flask CLI entrypoint:

  ```bash
  python3 -u app.py --port ${PORT:-8080}
  ```

- Use `exec` in any bash wrapper script so `SIGTERM` reaches the server process directly.
- Log to stdout/stderr (unbuffered) rather than silently swallowing output.
- If a wrapper script ever backgrounds itself, honor `$PORT`, exit `0` only on success, and provide a companion stop script if needed.

## 4. Resolve Paths Relative to Repo Root & Keep Startup Idempotent

- Resolve `data/meowdybrain.db`, `.env`, `templates/`, `static/`, and `schema/` relative to the repo root or `Path(__file__)` (`mwb` launches with `cwd` set to the project root).
- Keep DB migrations/bootstrap safe to run non-interactively. Currently `meowdy_brain` initializes its SQLite schema idempotently via `init_db()` on app startup; any future migration step must likewise remain non-interactive and idempotent.

## 5. Keep `mkdocs.yml` Port-Agnostic

- Keep `mkdocs.yml` at the repo root and do not hardcode `dev_addr: 127.0.0.1:8000` or an absolute `localhost` `site_url` in `mkdocs.yml`, so `mwb` can serve docs cleanly via `mkdocs serve -a 0.0.0.0:<port>` in the `8300–8399` band without colliding with the app.

## 6. `workbench.example.json`

The repo includes `workbench.example.json` so anyone running `mwb serve` in `meowdy_brain` can immediately bring up both the Flask app and the Material for MkDocs wiki with zero port conflicts (assigned `8202` and `8301` in the `mwb` app/docs bands to avoid colliding with `8201` / `8300`):

```json
{
  "version": 1,
  "services": [
    {
      "id": "meowdy-brain",
      "name": "Meowdy Brain",
      "group": "Applications",
      "icon": "🧠",
      "type": "python",
      "port": 8202,
      "cwd": ".",
      "venv": ".venv",
      "setup_command": "python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-docs.txt",
      "command": "python3 -m gunicorn --bind 0.0.0.0:{port} --workers 1 --threads 4 --reload --access-logfile - --error-logfile - app:app"
    },
    {
      "id": "meowdy-brain-docs",
      "name": "Meowdy Brain Docs",
      "group": "Documentation",
      "icon": "📖",
      "type": "mkdocs",
      "port": 8301,
      "cwd": ".",
      "venv": ".venv"
    }
  ]
}
```
