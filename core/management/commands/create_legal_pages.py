from django.core.management.base import BaseCommand
from core.models import LegalPage


class Command(BaseCommand):
    help = 'Create default legal pages'

    def handle(self, *args, **options):
        legal_pages = [
            {
                'page_type': 'privacy_policy',
                'title': 'Privacy Policy',
                'content': """
                <h2>Privacy Policy</h2>
                <p><strong>Last updated: May 11, 2026</strong></p>

                <h3>Information We Collect</h3>
                <p>We collect information you provide directly to us, such as when you create an account, make a purchase, or contact us for support.</p>

                <h3>How We Use Your Information</h3>
                <p>We use the information we collect to provide, maintain, and improve our services, process transactions, and communicate with you.</p>

                <h3>Information Sharing</h3>
                <p>We do not sell, trade, or otherwise transfer your personal information to third parties without your consent, except as described in this policy.</p>

                <h3>Data Security</h3>
                <p>We implement appropriate security measures to protect your personal information against unauthorized access, alteration, disclosure, or destruction.</p>

                <h3>Contact Us</h3>
                <p>If you have any questions about this Privacy Policy, please contact us at privacy@mrspriddy.com.</p>
                """
            },
            {
                'page_type': 'terms_conditions',
                'title': 'Terms & Conditions',
                'content': """
                <h2>Terms & Conditions</h2>
                <p><strong>Last updated: May 11, 2026</strong></p>

                <h3>Acceptance of Terms</h3>
                <p>By accessing and using Mrs Priddy, you accept and agree to be bound by the terms and provision of this agreement.</p>

                <h3>Use License</h3>
                <p>Permission is granted to temporarily access the materials on Mrs Priddy's website for personal, non-commercial transitory viewing only.</p>

                <h3>Products and Pricing</h3>
                <p>All prices are subject to change without notice. We reserve the right to modify or discontinue products without notice.</p>

                <h3>Shipping and Delivery</h3>
                <p>We will make every effort to deliver products within the estimated timeframe, but we are not responsible for delays caused by factors beyond our control.</p>

                <h3>Returns and Refunds</h3>
                <p>Please refer to our Refund Policy for detailed information about returns and refunds.</p>

                <h3>Contact Information</h3>
                <p>Questions about the Terms of Service should be sent to us at legal@mrspriddy.com.</p>
                """
            },
            {
                'page_type': 'cookie_policy',
                'title': 'Cookie Policy',
                'content': """
                <h2>Cookie Policy</h2>
                <p><strong>Last updated: May 11, 2026</strong></p>

                <h3>What Are Cookies</h3>
                <p>Cookies are small text files that are stored on your computer or mobile device when you visit our website.</p>

                <h3>How We Use Cookies</h3>
                <p>We use cookies to improve your browsing experience, analyze site traffic, and personalize content.</p>

                <h3>Types of Cookies We Use</h3>
                <ul>
                    <li><strong>Essential Cookies:</strong> Required for the website to function properly</li>
                    <li><strong>Analytics Cookies:</strong> Help us understand how visitors interact with our website</li>
                    <li><strong>Marketing Cookies:</strong> Used to deliver relevant advertisements</li>
                </ul>

                <h3>Managing Cookies</h3>
                <p>You can control and manage cookies through your browser settings. However, disabling certain cookies may affect the functionality of our website.</p>

                <h3>Contact Us</h3>
                <p>If you have any questions about our use of cookies, please contact us at privacy@mrspriddy.com.</p>
                """
            },
            {
                'page_type': 'refund_policy',
                'title': 'Refund Policy',
                'content': """
                <h2>Refund Policy</h2>
                <p><strong>Last updated: May 11, 2026</strong></p>

                <h3>Return Window</h3>
                <p>You have 30 days from the date of delivery to return items for a refund or exchange.</p>

                <h3>Return Conditions</h3>
                <p>Items must be unused, in their original packaging, and in the same condition as received.</p>

                <h3>Non-Returnable Items</h3>
                <p>Perishable items, personalized products, and gift cards are not eligible for return.</p>

                <h3>Refund Process</h3>
                <p>Once we receive your returned item, we will process your refund within 5-7 business days.</p>

                <h3>Exchanges</h3>
                <p>We offer exchanges for different sizes, colors, or products of equal or lesser value.</p>

                <h3>Contact Us</h3>
                <p>For return requests, please contact our customer service team at returns@mrspriddy.com.</p>
                """
            },
            {
                'page_type': 'shipping_policy',
                'title': 'Shipping Policy',
                'content': """
                <h2>Shipping Policy</h2>
                <p><strong>Last updated: May 11, 2026</strong></p>

                <h3>Shipping Rates</h3>
                <p>Standard shipping: £5.99 (3-5 business days)<br>
                Express shipping: £12.99 (1-2 business days)<br>
                Free shipping on orders over £50</p>

                <h3>Processing Time</h3>
                <p>Orders are typically processed within 1-2 business days. Custom orders may take longer.</p>

                <h3>Delivery Areas</h3>
                <p>We currently ship to addresses within the United Kingdom. International shipping may be available upon request.</p>

                <h3>Tracking</h3>
                <p>You will receive a tracking number via email once your order ships. You can track your package on our website.</p>

                <h3>Delivery Issues</h3>
                <p>If you experience any issues with delivery, please contact us immediately at shipping@mrspriddy.com.</p>
                """
            }
        ]

        for page_data in legal_pages:
            page, created = LegalPage.objects.get_or_create(
                page_type=page_data['page_type'],
                defaults={
                    'title': page_data['title'],
                    'content': page_data['content'].strip(),
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully created legal page: {page.title}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Legal page already exists: {page.title}')
                )

        self.stdout.write(
            self.style.SUCCESS('Legal pages setup completed!')
        )