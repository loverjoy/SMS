# AGENTS.md

## Cursor Cloud specific instructions

### Products in this repo

| Product | Entry point | External services |
|---------|-------------|-------------------|
| **Ghana School Management System** (documented in `README.md`) | `python3 school_management_system.py --demo` | None — stdlib only; persists to JSON (default `demo_school_data.json` in demo mode) |
| **Flask + Supabase todos sample** | `python3 app.py` | Supabase project with `public.todos` (`name` column); `SUPABASE_URL` and `SUPABASE_KEY` in `.env` or environment |

These are independent; the school SMS does not use `app.py`.

### Running the school SMS (primary dev loop)

From repo root:

```bash
python3 school_management_system.py --demo
```

The demo exercises core behavior: teachers, students, streams, assessments, report cards, search, and statistics. It appends sample records to `demo_school_data.json` on each run (file grows over time).

### Running the Flask sample

1. Ensure dependencies are installed (see VM update script — not declared in a repo `requirements.txt`).
2. Create `.env` with `SUPABASE_URL` and `SUPABASE_KEY` (anon or service role key with read access to `todos`).
3. Start: `python3 app.py` — serves on `http://127.0.0.1:5000/` with `debug=True`.

If `SUPABASE_URL` / `SUPABASE_KEY` are unset, `create_client` receives `None` and requests will fail.

### Lint / test / build

- **Lint:** No ESLint/Ruff/flake8 config in repo. Use `python3 -m py_compile school_management_system.py app.py` for a quick syntax check.
- **Tests:** No test suite or CI config committed.
- **Build:** No build step; interpret “run” as executing the demo CLI or the Flask dev server.

### PATH note

`pip install --user` places CLI tools under `~/.local/bin`. Python imports work without PATH changes; only needed if invoking `flask` directly from the shell.
