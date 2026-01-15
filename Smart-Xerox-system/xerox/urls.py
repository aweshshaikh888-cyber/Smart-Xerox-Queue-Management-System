from django.urls import path
from . import views

app_name = "xerox"

urlpatterns = [
    # Landing/Home page
    path("", views.home_view, name="home"),
    # Customer facing pages
    path("customer/signup/", views.customer_signup_view, name="customer_signup"),
    path("customer/login/", views.customer_login_view, name="customer_login"),
    path("customer/logout/", views.customer_logout_view, name="customer_logout"),
    path("customer/dashboard/", views.customer_view, name="customer"),
    path("queue/", views.customer_queue_view, name="customer_queue"),
    path("payment/<int:job_id>/", views.customer_payment_view, name="customer_payment"),
    path("contact/", views.customer_contact_view, name="customer_contact"),
    # Shop owner pages
    path("owner/login/", views.owner_login_view, name="owner_login"),
    path("owner/signup/", views.owner_signup_view, name="owner_signup"),
    path("owner/logout/", views.owner_logout_view, name="owner_logout"),
    path("owner/dashboard/", views.owner_dashboard_view, name="owner_dashboard"),
    path("owner/history/", views.owner_history_view, name="owner_history"),
    # Protected document access (only for authenticated owners)
    path("owner/document/<path:file_path>", views.protected_document_view, name="protected_document"),
]


