"""
Sitemaps for SEO - helps search engines discover and index pages.
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from shop.models import Product, Category
from django.utils import timezone


class ProductSitemap(Sitemap):
    """Sitemap for product pages."""
    changefreq = "weekly"
    priority = 0.8
    protocol = 'https'

    def items(self):
        """Return all active products."""
        return Product.objects.filter(is_active=True).order_by('-created_at')

    def lastmod(self, item):
        """Return last modification date."""
        return item.created_at

    def location(self, item):
        """Return product URL."""
        return item.get_absolute_url()


class CategorySitemap(Sitemap):
    """Sitemap for category pages."""
    changefreq = "weekly"
    priority = 0.7
    protocol = 'https'

    def items(self):
        """Return all categories."""
        return Category.objects.all().order_by('name')

    def location(self, item):
        """Return category URL."""
        return item.get_absolute_url()

    def lastmod(self, item):
        """Return last modification date."""
        return item.created_at


class StaticSitemap(Sitemap):
    """Sitemap for static pages."""
    changefreq = "monthly"
    priority = 0.5
    protocol = 'https'

    def items(self):
        """Return list of static page names."""
        return ['home', 'about', 'contact', 'faq']

    def location(self, item):
        """Return URL for static page."""
        try:
            return reverse(f'core:{item}')
        except:
            return '/'

    def priority(self, item):
        """Set priority for each page."""
        priorities = {
            'home': 1.0,
            'about': 0.7,
            'contact': 0.6,
            'faq': 0.5,
        }
        return priorities.get(item, 0.5)


sitemaps = {
    'products': ProductSitemap,
    'categories': CategorySitemap,
    'static': StaticSitemap,
}
