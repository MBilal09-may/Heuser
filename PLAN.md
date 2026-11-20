# Implementation Plan — Django Hub & Static Wrapper

> **Workspace root:** `d:\CS_CRP\`  
> **Django project lives in:** `d:\CS_CRP\Homework_9\`  
> **Siblings (untouched):** `d:\CS_CRP\Homework_6\` (Game — `index.html`, `style.css`, `script.js`) and `d:\CS_CRP\Homework_8\` (Portfolio — `index.html`, `style.css`, `script.js`, `profile-photo.jpg`)

---

## Phase 0 — Groundwork & Verification

Before writing a single line of project code, confirm the runtime environment.

| Step | Action | Why |
|------|--------|-----|
| 0.1 | Check Python version (`python --version`) | Spec requires 3.11+ |
| 0.2 | Check if Django 5.x is available via pip | Avoid installing wrong version |
| 0.3 | Confirm `d:\CS_CRP\Homework_6\` → `index.html` exists | Spec §5.1 says discover dynamically |
| 0.4 | Confirm `d:\CS_CRP\Homework_8\` → `index.html` exists | Same |
| 0.5 | Obtain a TMDB API key (Bearer Token or query-param key) | Needed for `/api` local testing |

> **Note:** Both `Homework_6` and `Homework_8` have confirmed `index.html` as their primary HTML file. The dynamic discovery logic must still glob for `*.html` at runtime rather than hardcode the name.

---

## Phase 1 — Project Scaffolding

All files created in `d:\CS_CRP\Homework_9\`.

```
Homework_9/
├── hub_project/          ← Django config package
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/                 ← Main Django app
│   ├── __init__.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│       └── core/
│           ├── home.html
│           └── api_movies.html
├── manage.py
├── requirements.txt
├── render.yaml
└── PLAN.md               ← This file
```

### Steps

**1.1 — Create Django project skeleton**  
Run `django-admin startproject hub_project .` inside `Homework_9\`.  
This generates `manage.py`, `hub_project/__init__.py`, `hub_project/settings.py`, `hub_project/urls.py`, `hub_project/wsgi.py`.

**1.2 — Create the `core` app**  
Run `python manage.py startapp core` inside `Homework_9\`.  
Then manually add `core/urls.py` and `core/templates/core/` directory.

**1.3 — Write `requirements.txt`**
```
Django>=5.0,<6.0
gunicorn>=21.2.0
whitenoise>=6.6.0
requests>=2.31.0
```

**1.4 — Install dependencies**  
`pip install -r requirements.txt`

---

## Phase 2 — `settings.py` Configuration

This is the most critical file. Every wrong setting causes cascading failures.

### 2.1 — Secret & Debug settings
```python
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"
ALLOWED_HOSTS = [".onrender.com", "localhost", "127.0.0.1"]
```

### 2.2 — Installed Apps
Add `"whitenoise.runserver_nostatic"` **before** `"django.contrib.staticfiles"`, and `"core"` at the end.

### 2.3 — Middleware order
```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",   # ← immediately after SecurityMiddleware
    ...
]
```

### 2.4 — Templates
```python
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [
        BASE_DIR / "core" / "templates",
        BASE_DIR.parent / "Homework_6",   # so Django can open index.html as a file
        BASE_DIR.parent / "Homework_8",
    ],
    "APP_DIRS": True,
    ...
}]
```

> **Important:** `BASE_DIR` is `Homework_9/`. The sibling folders are one level up: `BASE_DIR.parent` = `d:\CS_CRP\`.

### 2.5 — Static files

Both `Homework_6` and `Homework_8` have files with the same names (`style.css`, `script.js`).  
To prevent collisions during `collectstatic`, use **namespaced directory tuples**:

```python
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [
    ("game", BASE_DIR.parent / "Homework_6"),       # → /static/game/
    ("portfolio", BASE_DIR.parent / "Homework_8"),  # → /static/portfolio/
]
```

This maps assets to `/static/game/style.css` and `/static/portfolio/style.css` with zero collision risk.

### 2.6 — TMDB key
```python
TMDB_API_KEY = os.environ.get("TMDB_API_KEY")
```

---

## Phase 3 — URL Routing

### `hub_project/urls.py`
Single `include("core.urls")` — no prefix needed since all routes are top-level.

### `core/urls.py`

| URL pattern | View | Name |
|-------------|------|------|
| `""` (empty) | `home_view` | `"home"` |
| `"portfolio/"` | `portfolio_view` | `"portfolio"` |
| `"game/"` | `game_view` | `"game"` |
| `"api/"` | `api_view` | `"api"` |

---

## Phase 4 — Views (`core/views.py`)

### 4.1 — `home_view`
Simple: `return render(request, "core/home.html")`.

### 4.2 — `portfolio_view`
1. Glob `BASE_DIR.parent / "Homework_8" / "*.html"` → take first result.
2. Read file contents as a string.
3. Rewrite relative asset paths (see Phase 7 table).
4. Inject the floating **"← Home"** button HTML snippet immediately before `</body>`.
5. Return `HttpResponse(modified_html, content_type="text/html")`.

### 4.3 — `game_view`
Same pattern as `portfolio_view` but reads from `Homework_6/` and rewrites paths to `/static/game/...`.  
The injected button must **not** intercept keyboard/mouse events — use `pointer-events: none` on the wrapper and only `auto` on the anchor itself, plus `z-index: 9999`.

### 4.4 — `api_view`
1. Read `TMDB_API_KEY` from `settings.TMDB_API_KEY`.
2. **If key is missing:** render `api_movies.html` with `error="Bureau Error 401: Missing Security Clearance"`.
3. **If key present:** determine auth mode by key length:
   - Length > 100 chars → Bearer Token (`Authorization: Bearer <key>`)
   - Shorter → query param (`?api_key=<key>`)
4. Call `https://api.themoviedb.org/3/trending/movie/week`.
5. On `requests.RequestException` or non-200 response → render styled "Bureau Error" page (no Django 500 crash).
6. On success → transform each movie object into context dict (see threat rating logic below).
7. Render `api_movies.html` with `movies` context list.

**Threat Rating Logic:**

| `vote_average` | Bureaucratic Label |
|----------------|--------------------|
| ≥ 8.5 | `LEVEL {x}: MANDATORY POPCORN CONSUMPTION` |
| 7.0 – 8.4 | `LEVEL {x}: HIGHLY RECOMMENDED BY THE BUREAU` |
| 5.0 – 6.9 | `LEVEL {x}: CLEARED FOR CIVILIAN VIEWING` |
| < 5.0 | `LEVEL {x}: PROCEED WITH EXTREME SKEPTICISM` |

**Movie context fields per item:**
- `case_file_id` → `f"#BOCA-{movie['id']}"`
- `title`, `release_date` → passed through
- `threat_rating` → derived from `vote_average` using above table
- `hype_index` → `f"{movie['popularity']:.1f} Citizen Commotion Units"`
- `overview` → passed through

---

## Phase 5 — Templates

### 5.1 — `core/home.html`

**Design language:** No `<header>`, `<nav>`, `<footer>`. All CSS inline in `<style>`.

| Property | Value |
|----------|-------|
| Background | `#003e1f` (Deep Forest Green) |
| Card surface | `#d0fef5` (Mint Ice) |
| Hover / accent | `#d7263d` (Crimson Pop) |
| Muted text | `#8b8982` (Warm Stone) |
| Font stack | `ui-monospace, 'Cascadia Code', 'Source Code Pro', Menlo, Consolas, monospace` |

**Layout:** Centered hero `<div>` with:
- Hub title / tagline
- Three action cards / buttons:
  1. **Play Game** → `/game`
  2. **View Portfolio** → `/portfolio`
  3. **Cinema Dossier (API)** → `/api`
- Cards have CSS `:hover` effect (background shifts to `#d7263d`, text to `#d0fef5`)

### 5.2 — `core/api_movies.html`

**Theme:** "Official Bureau of Cinematic Affairs — Classified Motion Picture Audit"

**Structure per movie card:**
```
┌─────────────────────────────────────────────┐
│  CASE FILE #BOCA-{id}            [STAMP]    │
│  OFFICIAL TITLE: {title}                    │
│  RELEASE DATE: {release_date}               │
│  THREAT RATING: {threat_rating}             │
│  PUBLIC HYPE INDEX: {hype_index}            │
│  ┌─────────────────────────────────────┐   │
│  │ DECLASSIFIED SYNOPSIS               │   │
│  │ {overview}       [APPROVED badge]   │   │
│  └─────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

- Uses only Django template tags (`{% for %}`, `{{ var }}`), no JS framework
- Prominent `← Return to Headquarters (/)` button at top and bottom
- **Error state:** If `error` context variable is set, show full-page styled "Bureau Error" card instead of movie list

---

## Phase 6 — Floating Button Injection

Done inside the view with a string replace — no middleware needed.

```python
RETURN_BUTTON_HTML = """
<a href="/"
   style="position:fixed;bottom:20px;right:20px;z-index:9999;
          background:#d7263d;color:#d0fef5;
          padding:10px 18px;border-radius:6px;
          text-decoration:none;font-family:monospace;
          font-weight:bold;box-shadow:0 2px 8px rgba(0,0,0,.4);">
  &#8592; Home
</a>
"""

html = html.replace("</body>", RETURN_BUTTON_HTML + "</body>", 1)
```

The `count=1` argument on `.replace()` ensures only the final `</body>` is replaced even if the string appears elsewhere in the document.

---

## Phase 7 — Static Asset Path Rewriting

Because `Homework_6` and `Homework_8` HTML files use **relative paths** (e.g., `href="style.css"`), serving them through Django would break those paths. The views rewrite them before serving using `re.sub()`.

**Rewrite regex pattern:**
```python
re.sub(r'(src|href)="(?!http|/|data:)([^"]+)"', rewrite_fn, html)
```
Where `rewrite_fn` prepends the correct `/static/<prefix>/` to the matched filename.

### Rewrite table for `game_view` (Homework_6 → `/static/game/`):

| Original | Rewritten |
|----------|-----------|
| `href="style.css"` | `href="/static/game/style.css"` |
| `src="script.js"` | `src="/static/game/script.js"` |
| `src="*.png"` / `src="*.jpg"` | `src="/static/game/{filename}"` |

### Rewrite table for `portfolio_view` (Homework_8 → `/static/portfolio/`):

| Original | Rewritten |
|----------|-----------|
| `href="style.css"` | `href="/static/portfolio/style.css"` |
| `src="script.js"` | `src="/static/portfolio/script.js"` |
| `src="profile-photo.jpg"` | `src="/static/portfolio/profile-photo.jpg"` |

---

## Phase 8 — Render Deployment Config

### `render.yaml`
```yaml
services:
  - type: web
    name: django-hub
    runtime: python
    buildCommand: "pip install -r requirements.txt && python manage.py collectstatic --noinput"
    startCommand: "gunicorn hub_project.wsgi:application"
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.9
      - key: SECRET_KEY
        generateValue: true
      - key: DEBUG
        value: "False"
      - key: TMDB_API_KEY
        sync: false
```

### Environment variables to set manually in Render Dashboard:

| Variable | Value |
|----------|-------|
| `TMDB_API_KEY` | Your TMDB Bearer Token or API key |
| `SECRET_KEY` | Randomly generated secure string |
| `DEBUG` | `False` |
| `PYTHON_VERSION` | `3.11.9` |

---

## Phase 9 — Verification Checklist

Mirrors spec §5. Test each item before considering the project done.

- [ ] **9.1** `python manage.py check` exits with no errors
- [ ] **9.2** `python manage.py runserver` starts without crash
- [ ] **9.3** `/` renders home page — all three cards visible, colors correct
- [ ] **9.4** `/portfolio` renders Homework_8's HTML — `style.css` and `script.js` load (DevTools → Network tab, no 404s), floating "← Home" button visible
- [ ] **9.5** `/game` renders Homework_6's HTML — same asset check, floating button visible and does **not** block game input
- [ ] **9.6** `/api` with valid `TMDB_API_KEY` → movie dossiers render with all fields (case file ID, threat rating, hype index, synopsis)
- [ ] **9.7** `/api` with **missing** `TMDB_API_KEY` → styled "Bureau Error 401: Missing Security Clearance" page, **no** Django 500 crash
- [ ] **9.8** `/api` with **invalid** key → styled error page (rate-limit or auth failure), **no** crash
- [ ] **9.9** `python manage.py collectstatic --noinput` completes without collision errors (namespaced static dirs)
- [ ] **9.10** All pages pass basic HTML structural validation

---

## Execution Order

```
Phase 0 → Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6+7 → Phase 8 → Phase 9
  Verify    Scaffold  Settings   Routes    Views     Templates  Injection   Deploy    Test
```

> Phases 6 & 7 (button injection and asset path rewriting) are implemented **inside** Phase 4 views. They are listed separately here only for planning clarity.
