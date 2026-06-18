import os

# Analytics & Tracking Configuration
# This file contains tracking codes and configuration for analytics platforms

# Helpers
def _sanitize_analytics_id(value):
    if value is None:
        return ''
    normalized = str(value).strip()
    if normalized.lower() in ('', 'none', 'null', 'xxxxxxxxxxxxxxxx', 'g-xxxxxxxxxx'):
        return ''
    return normalized

# Google Analytics 4 (GA4) Measurement ID
# Replace with your actual GA4 Measurement ID (format: G-XXXXXXXXXX)
GOOGLE_ANALYTICS_ID = _sanitize_analytics_id(os.getenv('GA_MEASUREMENT_ID', 'G-XXXXXXXXXX'))

# Meta Pixel (Facebook Pixel) ID
# Replace with your actual Meta Pixel ID
META_PIXEL_ID = _sanitize_analytics_id(os.getenv('META_PIXEL_ID', 'XXXXXXXXXXXXXXXX'))

# Analytics settings
ANALYTICS_SETTINGS = {
    'google_analytics': {
        'enabled': True,
        'measurement_id': GOOGLE_ANALYTICS_ID,
        'debug_mode': False,  # Set to True for development
    },
    'meta_pixel': {
        'enabled': True,
        'pixel_id': META_PIXEL_ID,
    },
    'conversion_events': {
        'purchase': 'Purchase',
        'signup': 'CompleteRegistration',
        'add_to_cart': 'AddToCart',
        'view_product': 'ViewContent',
        'search': 'Search',
    }
}