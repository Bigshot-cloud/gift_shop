from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from django.views.generic import ListView, DetailView
from django.db import models
import json

from .models import Product, Category
from core.seo import generate_product_schema, generate_breadcrumb_schema


@require_GET
def search_suggestions(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'suggestions': []})

    products = Product.objects.filter(
        models.Q(name__icontains=query) |
        models.Q(short_description__icontains=query) |
        models.Q(category__name__icontains=query)
    ).select_related('category')[:5]

    suggestions = [
        {
            'name': product.name,
            'slug': product.slug,
            'price': str(product.price),
            'category': product.category.name,
            'image': product.image.url if product.image else '',
        }
        for product in products
    ]
    return JsonResponse({'suggestions': suggestions})


class ShopView(ListView):
    template_name = 'shop.html'
    model = Product
    context_object_name = 'products'
    paginate_by = 12

    @method_decorator(cache_page(300))  # Cache for 5 minutes
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        queryset = Product.objects.select_related('category').filter(is_active=True)
        category_slug = self.request.GET.get('category')
        search = self.request.GET.get('q')
        sort = self.request.GET.get('sort')

        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(short_description__icontains=search) |
                models.Q(description__icontains=search)
            )
        if sort == 'price_asc':
            queryset = queryset.order_by('price')
        elif sort == 'price_desc':
            queryset = queryset.order_by('-price')
        elif sort == 'name':
            queryset = queryset.order_by('name')
        else:
            queryset = queryset.order_by('-featured', '-created_at', 'name')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['featured_products'] = Product.objects.filter(featured=True, is_active=True)[:4]
        context['popular_tags'] = ['Christmas', 'Corporate', 'Birthday', 'Thank you']
        
        # SEO Data
        context['seo_title'] = 'Shop Luxury Hampers & Gifts | Mrs Priddy'
        context['seo_description'] = 'Browse our collection of luxury hampers, curated gift boxes, and custom gift sets for every occasion. Free delivery on orders over £50.'
        context['seo_type'] = 'website'
        context['seo_url'] = self.request.build_absolute_uri()
        
        # Analytics Data - Search tracking
        search_query = self.request.GET.get('q')
        if search_query:
            context['analytics_search'] = {
                'query': search_query,
                'results_count': self.get_queryset().count()
            }
        
        return context


class ProductDetailView(DetailView):
    template_name = 'product_detail.html'
    model = Product
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    @method_decorator(cache_page(600))  # Cache for 10 minutes
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        return Product.objects.select_related('category').filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object
        context['related_products'] = Product.objects.filter(
            category=product.category,
            is_active=True
        ).exclude(id=product.id)[:4]
        
        # SEO Data
        context['seo_title'] = f"{product.name} | Luxury Hamper | Mrs Priddy"
        context['seo_description'] = product.short_description or product.description[:160]
        context['seo_image'] = self.request.build_absolute_uri(product.image.url) if product.image else None
        context['seo_type'] = 'product'
        context['seo_url'] = self.request.build_absolute_uri()
        
        # Schema Markup
        context['product_schema'] = json.dumps(generate_product_schema(product, self.request))
        
        # Breadcrumb
        breadcrumbs = [
            ('Home', '/'),
            ('Shop', '/shop/'),
            (product.category.name, product.category.get_absolute_url()),
            (product.name, product.get_absolute_url()),
        ]
        context['breadcrumb_schema'] = json.dumps(generate_breadcrumb_schema(breadcrumbs))
        
        # Analytics Data
        context['analytics_product'] = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'category': product.category.name,
        }
        
        return context
