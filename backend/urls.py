from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import include, path, re_path


def spa_index(request):
    """Serve the compiled React.js SPA entrypoint for all frontend routes."""
    index_file = settings.FRONTEND_DIST_DIR / "index.html"
    if index_file.exists():
        return HttpResponse(index_file.read_text(encoding="utf-8"), content_type="text/html")
    return render(request, "institutes/home.html", {"total_institutes": 0, "total_areas": 0, "total_enquiries": 0})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("institutes.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Catch-all React SPA route (excludes api/, admin/, static/, media/)
urlpatterns += [
    re_path(r"^(?!api/|admin/|static/|media/).*$", spa_index, name="spa-index"),
]
