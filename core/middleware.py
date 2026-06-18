import logging
import time
from django.core.cache import cache
from django.http import HttpResponse
from django.db import connection

logger = logging.getLogger(__name__)


class RateLimitMiddleware:
    """Simple rate limiting middleware"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip rate limiting for static files and admin
        if request.path.startswith('/static/') or request.path.startswith('/admin/'):
            return self.get_response(request)

        # Get client IP
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')

        cache_key = f"rate_limit_{ip}"
        requests = cache.get(cache_key, [])

        current_time = time.time()
        requests = [req_time for req_time in requests if current_time - req_time < 60]

        if len(requests) >= 100:
            logger.warning('Rate limit exceeded for IP %s on %s', ip, request.path)
            return HttpResponse(
                "Rate limit exceeded. Please try again later.",
                status=429,
                content_type='text/plain'
            )

        requests.append(current_time)
        cache.set(cache_key, requests, 60)

        response = self.get_response(request)
        return response


class RequestLoggingMiddleware:
    """Structured request logging middleware"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        client_ip = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')

        logger.info(
            'request.received',
            extra={
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
                'client_ip': client_ip,
                'user_id': request.user.id if hasattr(request, 'user') and request.user.is_authenticated else None,
                'content_length': request.META.get('CONTENT_LENGTH'),
            }
        )

        return response


class SuspiciousActivityMiddleware:
    """Detect suspicious activity patterns and help log abuse."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        client_ip = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
        path = request.path.lower()

        suspicious_paths = ['/admin/login', '/api/', '/wp-login', '/xmlrpc.php']
        if any(token in path for token in suspicious_paths):
            logger.warning(
                'suspicious.activity.detected',
                extra={
                    'client_ip': client_ip,
                    'path': request.path,
                    'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                }
            )

        return self.get_response(request)


class PerformanceMonitoringMiddleware:
    """Monitor query performance"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        connection.queries_log.clear()

        response = self.get_response(request)

        duration = time.time() - start_time
        query_count = len(connection.queries)

        if duration > 1.0 or query_count > 20:
            logger.warning(
                'performance.warning',
                extra={
                    'path': request.path,
                    'duration_seconds': duration,
                    'query_count': query_count,
                }
            )

        return response