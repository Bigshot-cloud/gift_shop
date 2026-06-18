from .admin import admin_site
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from rest_framework.schemas import get_schema_view

# Error handlers
handler404 = 'core.views.handler_404'
handler500 = 'core.views.handler_500'

def robots_txt(request):
    """Serve robots.txt from static files"""
    try:
        robots_path = settings.STATICFILES_DIRS[0] / 'robots.txt'
        with open(str(robots_path), 'r') as f:
            return HttpResponse(f.read(), content_type='text/plain')
    except FileNotFoundError:
        return HttpResponse('User-agent: *\nDisallow: /', content_type='text/plain')

# Import sitemaps only when needed to avoid Django setup issues
def get_sitemaps():
    from core.sitemaps import sitemaps
    return sitemaps

schema_view = get_schema_view(title='Velvet & Vines API')

urlpatterns = [
    path('admin/', admin_site.urls),
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': get_sitemaps()}, name='sitemap'),
    path('api/schema/', schema_view, name='api-schema'),
    path('', include('core.urls')),  # This must come after specific paths
    path('shop/', include('shop.urls')),
    path('cart/', include('cart.urls')),
    path('wishlist/', include('wishlist.urls')),
    path('builder/', include('builder.urls')),
    path('api/', include('api.urls')),
    path('', include('accounts.urls')),
    path('', include('orders.urls')),
    path('payments/', include('payments.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
