# Deployment Instructions for Render

This folder contains everything needed for your GitHub repository and Render deployment:

```
deploy_ready/
├── Homework_6/       (Galaxy Catch Game assets)
├── Homework_8/       (Portfolio assets)
├── Homework_9/       (Django Hub project)
└── .gitignore
```

---

## 1. Push this folder to GitHub

Open PowerShell inside `D:\CS_CRP\Homework_9\deploy_ready` and run:

```powershell
cd D:\CS_CRP\Homework_9\deploy_ready
git init
git add .
git commit -m "Initial commit for Render deployment"
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/<YOUR_REPO_NAME>.git
git push -u origin main
```

---

## 2. Configure Render

1. Go to [dashboard.render.com](https://dashboard.render.com).
2. Click **New +** > **Web Service**.
3. Select your newly created GitHub repository.
4. Fill in these settings:
   - **Name:** `django-hub` (or any name you like)
   - **Runtime:** `Python`
   - **Root Directory:** `Homework_9`
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput`
   - **Start Command:** `gunicorn hub_project.wsgi:application`

5. In the **Environment Variables** section, add:
   - `PYTHON_VERSION`: `3.11.9`
   - `DEBUG`: `False`
   - `SECRET_KEY`: (Click "Generate" or enter a random string)
   - `TMDB_API_KEY`: (Enter your TMDB API Key or Bearer Token)

6. Click **Deploy Web Service**.
