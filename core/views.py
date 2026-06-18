from django.views.generic import TemplateView
from django.views import View
from django.http import JsonResponse
from django.shortcuts import render
from django.db import connection
import json
from .seo import generate_organization_schema, generate_faq_schema
from .models import FAQItem, LegalPage, SiteSetting
from .forms import SimpleNewsletterForm, CouponForm


class HealthCheckView(TemplateView):
    """Health check endpoint for monitoring"""
    
    def get(self, request, *args, **kwargs):
        # Check database connection
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_status = "healthy"
        except Exception:
            db_status = "unhealthy"
        
        # Overall health status
        overall_status = "healthy" if db_status == "healthy" else "unhealthy"
        
        return JsonResponse({
            "status": overall_status,
            "database": db_status,
            "timestamp": self.request.META.get('HTTP_X_FORWARDED_PROTO', 'http') + '://' + self.request.get_host()
        }, status=200 if overall_status == "healthy" else 503)


class HomeView(TemplateView):
    template_name = 'home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['seo_title'] = 'Mrs Priddy | Luxury Hampers & Curated Gift Boxes'
        context['seo_description'] = 'Discover premium luxury hampers and curated gift boxes perfect for Christmas, corporate gifts, and special occasions. Free delivery on orders over £50.'
        context['seo_type'] = 'website'
        context['organization_schema'] = json.dumps(generate_organization_schema(self.request))
        return context


class AboutView(TemplateView):
    template_name = 'about.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['seo_title'] = 'About Mrs Priddy | Luxury Hamper Company'
        context['seo_description'] = 'Learn about Mrs Priddy, our story, mission, and commitment to delivering premium curated gift boxes and luxury hampers.'
        context['seo_type'] = 'website'
        context['seo_url'] = self.request.build_absolute_uri()
        settings = SiteSetting.objects.order_by('-updated_at').first()
        context['about_heading'] = settings.about_heading if settings else 'Crafting luxury gifting with intention.'
        context['about_intro'] = settings.about_intro if settings else 'Velvet & Vines blends premium craftsmanship, thoughtful presentation and beautiful ingredients into every hamper. We serve clients who expect elegant gifting for personal and corporate occasions.'
        context['about_description'] = settings.about_description if settings else 'From artisan chocolates to signature wines, every hamper is curated for a seamless unboxing experience, wrapped with a handwritten note and refined finishes.'
        return context


class ContactView(TemplateView):
    template_name = 'contact.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['seo_title'] = 'Contact Mrs Priddy | Get in Touch'
        context['seo_description'] = 'Contact us for inquiries about our luxury hampers, custom gift boxes, and corporate hamper services. We\'re here to help!'
        context['seo_type'] = 'website'
        context['seo_url'] = self.request.build_absolute_uri()
        return context


class FAQView(TemplateView):
    template_name = 'faq.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['seo_title'] = 'FAQ | Mrs Priddy'
        context['seo_description'] = 'Find answers to frequently asked questions about our luxury hampers, delivery, customization options, and more.'
        context['seo_type'] = 'website'
        context['seo_url'] = self.request.build_absolute_uri()

        settings = SiteSetting.objects.order_by('-updated_at').first()
        context['faq_heading'] = settings.faq_heading if settings else 'Frequently asked questions'
        context['faq_subtitle'] = settings.faq_subtitle if settings else 'Everything you need to know about our luxury hamper curation, delivery and personalised service.'

        faqs = list(FAQItem.objects.filter(is_active=True).order_by('order', '-updated_at').values('question', 'answer'))
        if not faqs:
            faqs = [
                {
                    'question': 'How soon can I receive my hamper?',
                    'answer': 'We offer standard delivery (3-5 business days) and express delivery (1-2 business days). Order before 2 PM for same-day dispatch.'
                },
                {
                    'question': 'Can I customize my hamper?',
                    'answer': 'Yes! Use our Hamper Builder to select items, choose basket style, ribbon, and add a personal message.'
                },
                {
                    'question': 'What areas do you deliver to?',
                    'answer': 'We deliver across the UK. Free delivery on orders over £50, standard delivery elsewhere.'
                },
                {
                    'question': 'Can I send a hamper as a gift?',
                    'answer': 'Absolutely! We offer gift wrapping, personalized gift cards, and direct delivery to your recipient with a message.'
                },
                {
                    'question': 'What payment methods do you accept?',
                    'answer': 'We accept all major credit cards, debit cards, PayPal, and mobile money payments via Paystack and Flutterwave.'
                },
                {
                    'question': 'Is there a minimum order value?',
                    'answer': 'No minimum order value. However, free delivery applies to orders over £50.'
                },
            ]

        context['faqs'] = [{'q': faq['question'], 'a': faq['answer']} for faq in faqs]
        context['faq_schema'] = json.dumps(generate_faq_schema([{'question': faq['question'], 'answer': faq['answer']} for faq in faqs]))
        return context


class TrackOrderView(TemplateView):
    template_name = 'track_order.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['seo_title'] = 'Track Your Order | Mrs Priddy'
        context['seo_description'] = 'Track the status of your Mrs Priddy order in real-time. Enter your order number to get delivery updates.'
        context['seo_type'] = 'website'
        context['seo_url'] = self.request.build_absolute_uri()
        return context


class LegalPageView(TemplateView):
    template_name = 'legal_page.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        page_type = self.kwargs.get('page_type')

        try:
            page = LegalPage.objects.get(page_type=page_type, is_active=True)
            context['page'] = page
            context['seo_title'] = f"{page.title} | Mrs Priddy"
            context['seo_description'] = f"Read our {page.get_page_type_display().lower()} to understand our policies and terms."
        except LegalPage.DoesNotExist:
            from django.http import Http404
            raise Http404("Legal page not found")

        return context


class NewsletterSubscribeView(View):
    """Handle newsletter subscription via AJAX"""

    def post(self, request):
        form = SimpleNewsletterForm(request.POST)
        if form.is_valid():
            try:
                subscription = form.save(source='website')
                return JsonResponse({
                    'success': True,
                    'message': 'Thank you for subscribing! Check your email for confirmation.'
                })
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': 'There was an error processing your subscription. Please try again.'
                }, status=500)
        else:
            return JsonResponse({
                'success': False,
                'message': form.errors['email'][0] if 'email' in form.errors else 'Please enter a valid email address.'
            }, status=400)

class ApplyCouponView(View):
    """Handle coupon application via AJAX"""

    def post(self, request):
        from cart.services import get_or_create_cart, apply_coupon_to_cart

        cart = get_or_create_cart(request)
        cart_total = cart.subtotal

        form = CouponForm(request.POST, user=request.user, order_total=cart_total)

        if form.is_valid():
            try:
                coupon = apply_coupon_to_cart(cart, form.cleaned_data['code'])
                discount_amount = cart.discount_amount

                return JsonResponse({
                    'success': True,
                    'message': f'Coupon "{coupon.code}" applied successfully!',
                    'discount_amount': float(discount_amount),
                    'new_total': float(cart.total)
                })
            except ValidationError as e:
                return JsonResponse({
                    'success': False,
                    'message': str(e)
                }, status=400)
        else:
            # Clear any existing coupon if invalid
            cart.coupon = None
            cart.save()

            return JsonResponse({
                'success': False,
                'message': form.errors['code'][0]
            }, status=400)

def handler_404(request, exception):
    """Custom 404 error handler"""
    return render(request, '404.html', status=404)


def handler_500(request):
    """Custom 500 error handler"""
    return render(request, '500.html', status=500)
