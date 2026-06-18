"""
SEO utilities for generating meta tags, schema markup, and SEO data.
"""
from django.conf import settings
from django.urls import reverse
import json


class SEOMixin:
    """Mixin to add SEO data to views."""
    
    def get_seo_title(self):
        """Return SEO title for the page."""
        return getattr(self, 'seo_title', self.get_page_title())
    
    def get_seo_description(self):
        """Return SEO description for the page."""
        return getattr(self, 'seo_description', '')
    
    def get_page_title(self):
        """Return page title."""
        return "Mrs Priddy | Luxury Hampers & Gifts"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.get_seo_context())
        return context
    
    def get_seo_context(self):
        """Get SEO context data for template."""
        site_url = settings.SITE_URL.rstrip('/')
        
        return {
            'seo_title': self.get_seo_title(),
            'seo_description': self.get_seo_description(),
            'seo_image': getattr(self, 'seo_image', f'{site_url}/static/images/logo.png'),
            'seo_url': f"{site_url}{self.request.path}",
            'seo_type': getattr(self, 'seo_type', 'website'),
        }


def generate_product_schema(product, request):
    """Generate JSON-LD schema for a product."""
    site_url = settings.SITE_URL.rstrip('/')
    
    schema = {
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": product.name,
        "description": product.short_description or product.description,
        "image": f"{site_url}{product.image.url}" if product.image else None,
        "brand": {
            "@type": "Brand",
            "name": "Mrs Priddy"
        },
        "offers": {
            "@type": "Offer",
            "url": f"{site_url}{product.get_absolute_url()}",
            "priceCurrency": "GBP",
            "price": str(product.current_price),
            "availability": "https://schema.org/InStock" if product.is_in_stock else "https://schema.org/OutOfStock",
            "seller": {
                "@type": "Organization",
                "name": "Mrs Priddy",
                "url": site_url
            }
        },
    }
    
    # Add rating if available
    if hasattr(product, 'average_rating') and product.average_rating > 0:
        schema['aggregateRating'] = {
            "@type": "AggregateRating",
            "ratingValue": str(product.average_rating),
            "reviewCount": str(product.reviews.count())
        }
    
    return schema


def generate_organization_schema(request=None):
    """Generate JSON-LD schema for the organization."""
    site_url = settings.SITE_URL.rstrip('/')
    
    schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Mrs Priddy",
        "url": site_url,
        "logo": f"{site_url}/static/images/logo.png",
        "description": "Luxury hampers and curated gift boxes for every occasion",
        "contactPoint": {
            "@type": "ContactPoint",
            "telephone": getattr(settings, 'BUSINESS_PHONE', ''),
            "contactType": "Customer Service"
        },
        "sameAs": [
            getattr(settings, 'SOCIAL_FACEBOOK', ''),
            getattr(settings, 'SOCIAL_INSTAGRAM', ''),
            getattr(settings, 'SOCIAL_TWITTER', ''),
        ]
    }
    
    return schema


def generate_breadcrumb_schema(breadcrumbs, request=None):
    """Generate JSON-LD breadcrumb schema.
    
    Args:
        breadcrumbs: List of tuples (name, url)
    """
    items = []
    for i, (name, url) in enumerate(breadcrumbs, 1):
        items.append({
            "@type": "ListItem",
            "position": i,
            "name": name,
            "item": url
        })
    
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": items
    }
    
    return schema


def generate_faq_schema(faqs):
    """Generate JSON-LD FAQ schema.
    
    Args:
        faqs: List of dicts with 'question' and 'answer' keys
    """
    items = []
    for faq in faqs:
        items.append({
            "@type": "Question",
            "name": faq.get('question', ''),
            "acceptedAnswer": {
                "@type": "Answer",
                "text": faq.get('answer', '')
            }
        })
    
    schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": items
    }
    
    return schema


def get_meta_tags(title, description, image=None, url=None, site_url=None, og_type='website'):
    """Generate meta tag dict for template rendering.
    
    Returns:
        Dict with meta tag data for template context
    """
    if site_url is None:
        site_url = settings.SITE_URL.rstrip('/')
    
    if url and not url.startswith('http'):
        url = f"{site_url}{url}"
    
    if image and not image.startswith('http'):
        image = f"{site_url}{image}"
    
    return {
        'title': title,
        'description': description,
        'image': image,
        'url': url,
        'og_type': og_type,
        'twitter_card': 'summary_large_image' if image else 'summary',
    }
