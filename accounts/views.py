from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, TemplateView

from .forms import StyledAuthenticationForm, UserRegistrationForm, UserProfileForm


class LoginView(FormView):
    template_name = 'login.html'
    form_class = StyledAuthenticationForm
    success_url = reverse_lazy('core:home')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        login(self.request, form.get_user())
        return super().form_valid(form)

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form))


class RegisterView(FormView):
    template_name = 'register.html'
    form_class = UserRegistrationForm
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        user = form.save()
        # Send welcome email asynchronously
        from core.tasks import send_welcome_email_task
        send_welcome_email_task.delay(user.id)
        messages.success(self.request, 'Account created successfully! Please log in.')
        
        # Analytics tracking
        self.request.session['analytics_registration'] = True
        
        return super().form_valid(form)


class LogoutView(View):
    def get(self, request):
        logout(request)
        return redirect(reverse_lazy('core:home'))


class ProfileView(LoginRequiredMixin, View):
    template_name = 'profile.html'

    def get(self, request):
        form = UserProfileForm(instance=request.user)
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
        return render(request, self.template_name, {'form': form})


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from orders.models import Order
        from wishlist.models import Wishlist
        from builder.models import HamperBuilder

        context['recent_orders'] = Order.objects.filter(user=self.request.user)[:5]
        # Count products in wishlist, not wishlist objects
        wishlist = Wishlist.objects.filter(user=self.request.user).first()
        context['wishlist_count'] = wishlist.products.count() if wishlist else 0
        # Only show hampers that have items (filter in Python since item_count is a property)
        all_hampers = HamperBuilder.objects.filter(user=self.request.user)
        context['saved_hampers'] = [h for h in all_hampers if h.item_count > 0][:3]
        return context
