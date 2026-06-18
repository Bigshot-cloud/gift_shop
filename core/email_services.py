from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags


def send_welcome_email(user):
    """Send welcome email to new user"""
    subject = 'Welcome to Velvet & Vines'
    html_message = render_to_string('emails/welcome.html', {'user': user})
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        html_message=html_message,
        fail_silently=True
    )


def send_order_confirmation_email(order):
    """Send order confirmation email"""
    subject = f'Order Confirmation - {order.order_number}'
    html_message = render_to_string('emails/order_confirmation.html', {'order': order})
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        settings.DEFAULT_FROM_EMAIL,
        [order.user.email],
        html_message=html_message,
        fail_silently=True
    )


def send_shipping_update_email(order):
    """Send shipping update email"""
    subject = f'Shipping Update - {order.order_number}'
    html_message = render_to_string('emails/shipping_update.html', {'order': order})
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        settings.DEFAULT_FROM_EMAIL,
        [order.user.email],
        html_message=html_message,
        fail_silently=True
    )


def send_password_reset_email(user, reset_url):
    """Send password reset email"""
    subject = 'Password Reset Request'
    html_message = render_to_string('emails/password_reset.html', {
        'user': user,
        'reset_url': reset_url
    })
    plain_message = strip_tags(html_message)

    send_mail(
        subject,
        plain_message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        html_message=html_message,
        fail_silently=True
    )