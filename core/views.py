import re
from pathlib import Path
import requests
from django.conf import settings
from django.http import HttpResponse, Http404
from django.shortcuts import render

RETURN_BUTTON_HTML = """
<a href="/"
   style="position:fixed;bottom:20px;right:20px;z-index:9999;
          background:#d7263d;color:#d0fef5;
          padding:10px 18px;border-radius:6px;
          text-decoration:none;font-family:monospace;
          font-weight:bold;box-shadow:0 2px 8px rgba(0,0,0,.4);
          pointer-events:auto;">
  &#8592; Home
</a>
"""

def custom_404_view(request, exception=None):
    return render(request, "404.html", status=404)

def home_view(request):
    return render(request, "core/home.html")

def embedded_view(request):
    return render(request, "core/embedded.html")

def rewrite_static_paths(html: str, prefix: str) -> str:
    """
    Rewrites relative asset paths (src/href not starting with http, https, /, or data:)
    to point to /static/<prefix>/<asset_path>.
    """
    def replace_asset(match):
        attr = match.group(1)
        path = match.group(2)
        return f'{attr}="/static/{prefix}/{path}"'

    pattern = r'(src|href)="(?!https?://|/|data:)([^"]+)"'
    return re.sub(pattern, replace_asset, html)

def inject_return_button(html: str) -> str:
    if "</body>" in html:
        return html.replace("</body>", f"{RETURN_BUTTON_HTML}</body>", 1)
    return html + RETURN_BUTTON_HTML

def portfolio_view(request):
    portfolio_dir = settings.BASE_DIR.parent / "Homework_8"
    if not portfolio_dir.exists():
        portfolio_dir = settings.BASE_DIR / "deploy_ready" / "Homework_8"
    html_files = list(portfolio_dir.glob("*.html")) if portfolio_dir.exists() else []
    if not html_files:
        raise Http404("Portfolio index file not found")
    
    with open(html_files[0], "r", encoding="utf-8") as f:
        content = f.read()
    
    modified_html = rewrite_static_paths(content, "portfolio")
    modified_html = inject_return_button(modified_html)
    return HttpResponse(modified_html, content_type="text/html; charset=utf-8")

def game_view(request):
    game_dir = settings.BASE_DIR.parent / "Homework_6"
    if not game_dir.exists():
        game_dir = settings.BASE_DIR / "deploy_ready" / "Homework_6"
    html_files = list(game_dir.glob("*.html")) if game_dir.exists() else []
    if not html_files:
        raise Http404("Game index file not found")
    
    with open(html_files[0], "r", encoding="utf-8") as f:
        content = f.read()
    
    modified_html = rewrite_static_paths(content, "game")
    modified_html = inject_return_button(modified_html)
    return HttpResponse(modified_html, content_type="text/html; charset=utf-8")

def get_threat_rating(vote_average: float) -> str:
    rating = round(vote_average, 1)
    if rating >= 8.5:
        return f"LEVEL {rating}: MANDATORY POPCORN CONSUMPTION"
    elif rating >= 7.0:
        return f"LEVEL {rating}: HIGHLY RECOMMENDED BY THE BUREAU"
    elif rating >= 5.0:
        return f"LEVEL {rating}: CLEARED FOR CIVILIAN VIEWING"
    else:
        return f"LEVEL {rating}: PROCEED WITH EXTREME SKEPTICISM"

def api_view(request):
    api_key = getattr(settings, "TMDB_API_KEY", None)
    if not api_key:
        return render(
            request,
            "core/api_movies.html",
            {"error": "Bureau Error 401: Missing Security Clearance (TMDB_API_KEY not configured)."},
        )
    
    url = "https://www.omdbapi.com/"
    params = {"apikey": api_key, "s": "action", "type": "movie"}

    try:
        response = requests.get(url, params=params, timeout=8)
        if response.status_code != 200:
            return render(
                request,
                "core/api_movies.html",
                {
                    "error": f"Bureau Error {response.status_code}: Upstream Cinema Registry refused clearance ({response.text[:200]})."
                },
            )
        
        data = response.json()
        if data.get("Response") == "False":
            return render(
                request,
                "core/api_movies.html",
                {
                    "error": f"Bureau Error: Upstream Cinema Registry refused clearance ({data.get('Error', 'Unknown error')})."
                },
            )

        raw_movies = data.get("Search", [])
        
        movies = []
        for item in raw_movies:
            imdb_id = item.get("imdbID", "UNKNOWN")
            year = item.get("Year", "CLASSIFIED")
            movies.append({
                "case_file_id": f"#BOCA-{imdb_id}",
                "title": item.get("Title") or "Untitled Motion Picture",
                "release_date": year,
                "threat_rating": get_threat_rating(0.0),
                "hype_index": f"Type: {item.get('Type', 'movie').upper()}",
                "overview": f"IMDb ID: {imdb_id} | Release Year: {year}",
            })
            
        return render(request, "core/api_movies.html", {"movies": movies})

    except requests.RequestException as e:
        return render(
            request,
            "core/api_movies.html",
            {
                "error": f"Bureau Network Failure: Inter-agency communication link severed ({e})."
            },
        )
    except Exception as e:
        return render(
            request,
            "core/api_movies.html",
            {
                "error": f"Bureau Unexpected System Anomaly: Processing failure ({e})."
            },
        )
