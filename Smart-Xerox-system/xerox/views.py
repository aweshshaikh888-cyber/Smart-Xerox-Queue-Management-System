from __future__ import annotations

import mimetypes
import os
from datetime import datetime
from typing import Any

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

# In-memory storage shared by customer and owner views (for demo purposes)
QUEUE: list[dict[str, Any]] = []
HISTORY: list[dict[str, Any]] = []
NEXT_ID = 1


def _next_id() -> int:
    global NEXT_ID
    value = NEXT_ID
    NEXT_ID += 1
    return value


def home_view(request: HttpRequest) -> HttpResponse:
    """
    Landing/home page with options for Customer Login and Owner Login.
    Always shows both login buttons regardless of login status.
    """
    return render(request, "xerox/home.html")


def customer_login_view(request: HttpRequest) -> HttpResponse:
    """
    Customer login page using phone number.
    """
    if request.method == "POST":
        phone_number = request.POST.get("phone_number", "").strip()
        customer_name = request.POST.get("customer_name", "").strip()
        if phone_number and len(phone_number) >= 10:
            request.session["customer_phone"] = phone_number
            request.session["customer_name"] = customer_name or "Guest"
            return redirect("xerox:customer")
    
    # If already logged in, redirect to dashboard
    if request.session.get("customer_phone"):
        return redirect("xerox:customer")
    
    return render(request, "xerox/customer_login.html")


def customer_signup_view(request: HttpRequest) -> HttpResponse:
    """
    Customer signup page - allows new customers to create accounts.
    """
    error_message = None
    success_message = None
    
    if request.method == "POST":
        customer_name = request.POST.get("customer_name", "").strip()
        phone_number = request.POST.get("phone_number", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        confirm_password = request.POST.get("confirm_password", "").strip()
        
        # Validation
        if not customer_name or not phone_number or not email or not password:
            error_message = "Please fill in all required fields."
        elif len(phone_number) != 10 or not phone_number.isdigit():
            error_message = "Phone number must be 10 digits."
        elif password != confirm_password:
            error_message = "Passwords do not match."
        elif len(password) < 6:
            error_message = "Password must be at least 6 characters long."
        else:
            # Try to create the user account
            try:
                # Check if user with this phone or email already exists
                if User.objects.filter(username=phone_number).exists():
                    error_message = "This phone number is already registered. Please login instead."
                elif User.objects.filter(email=email).exists():
                    error_message = "This email is already registered. Please use a different email."
                else:
                    # Create new user with phone number as username
                    user = User.objects.create_user(
                        username=phone_number,
                        email=email,
                        password=password,
                        first_name=customer_name
                    )
                    # Set the session after successful signup
                    request.session["customer_phone"] = phone_number
                    request.session["customer_name"] = customer_name
                    # Redirect to customer dashboard
                    return redirect("xerox:customer")
            except Exception as e:
                error_message = f"Error creating account: {str(e)}"
    
    # If already logged in, redirect to dashboard
    if request.session.get("customer_phone"):
        return redirect("xerox:customer")
    
    context = {"error_message": error_message, "success_message": success_message}
    return render(request, "xerox/customer_signup.html", context)


def customer_view(request: HttpRequest) -> HttpResponse:
    """
    Customer dashboard - requires phone number login.
    """
    customer_phone = request.session.get("customer_phone")
    if not customer_phone:
        return redirect("xerox:customer_login")
    
    customer_name = request.session.get("customer_name", "Guest")
    
    if request.method == "POST":
        uploaded_file = request.FILES.get("document")
        if not uploaded_file:
            return redirect("xerox:customer")

        document_name = request.POST.get("document_name") or uploaded_file.name
        copies = int(request.POST.get("copies", "1"))
        copy_type = request.POST.get("copy_type", "black-white")
        session_slot = request.POST.get("session", "morning")

        fs = FileSystemStorage()
        file_path = fs.save(f"uploads/{uploaded_file.name}", uploaded_file)

        # Pricing logic: 2 rupees for black & white, 10 for color
        rate = 10 if copy_type == "color" else 2
        total = rate * copies

        QUEUE.append(
            {
                "id": _next_id(),
                "customer_name": customer_name,
                "customer_phone": customer_phone,
                "document_name": document_name,
                "document_path": file_path,  # Store path instead of URL for security
                "copies": copies,
                "copy_type": copy_type,
                "session": session_slot,
                "rate": rate,
                "total": total,
                "status": "pending",
                "payment_status": "unpaid",
                "created_at": datetime.now().strftime("%d-%m-%Y %H:%M"),
            }
        )

    # Filter queue to show only this customer's jobs
    customer_queue = [j for j in QUEUE if j.get("customer_phone") == customer_phone]
    
    context = {
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "customer_queue": customer_queue,
    }
    return render(request, "xerox/dashboard.html", context)


def customer_queue_view(request: HttpRequest) -> HttpResponse:
    """
    Separate clean page for customers to see their queue.
    """
    customer_phone = request.session.get("customer_phone")
    if not customer_phone:
        return redirect("xerox:customer_login")
    
    # Filter queue to show only this customer's jobs
    customer_queue = [j for j in QUEUE if j.get("customer_phone") == customer_phone]
    
    context = {
        "customer_name": request.session.get("customer_name", "Guest"),
        "queue": customer_queue,
    }
    return render(request, "xerox/queue.html", context)


def customer_payment_view(request: HttpRequest, job_id: int) -> HttpResponse:
    """
    Payment page for a specific job.
    """
    customer_phone = request.session.get("customer_phone")
    if not customer_phone:
        return redirect("xerox:customer_login")
    
    # Find the job
    job = next((j for j in QUEUE if j.get("id") == job_id and j.get("customer_phone") == customer_phone), None)
    
    if not job:
        return redirect("xerox:customer_queue")
    
    if request.method == "POST":
        # Mark as paid (in real system, integrate with payment gateway)
        job["payment_status"] = "paid"
        job["paid_at"] = datetime.now().strftime("%d-%m-%Y %H:%M")
        return redirect("xerox:customer_queue")
    
    context = {
        "job": job,
        "customer_name": request.session.get("customer_name", "Guest"),
    }
    return render(request, "xerox/payment.html", context)


def customer_contact_view(request: HttpRequest) -> HttpResponse:
    """
    Separate contact page for customers.
    """
    return render(request, "xerox/contact.html")


def customer_logout_view(request: HttpRequest) -> HttpResponse:
    """
    Customer logout.
    """
    request.session.pop("customer_phone", None)
    request.session.pop("customer_name", None)
    return redirect("xerox:home")


def owner_signup_view(request: HttpRequest) -> HttpResponse:
    """
    Signup page for shop owner - allows creating new owner accounts.
    """
    error_message = None
    
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        password_confirm = request.POST.get("password_confirm", "").strip()
        
        if not username or not password or not password_confirm:
            error_message = "Please fill in all required fields."
        elif password != password_confirm:
            error_message = "Passwords do not match."
        elif len(password) < 6:
            error_message = "Password must be at least 6 characters long."
        elif User.objects.filter(username=username).exists():
            error_message = "Username already exists. Please choose a different username."
        else:
            # Create new user
            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                # Automatically log in the new user
                login(request, user)
                return redirect("xerox:owner_dashboard")
            except Exception as e:
                error_message = f"Error creating account: {str(e)}"
    
    context = {"error_message": error_message}
    return render(request, "xerox/owner_signup.html", context)


def owner_login_view(request: HttpRequest) -> HttpResponse:
    """
    Login page for shop owner - requires existing Django user account.
    """
    # If already logged in, redirect to dashboard
    if request.user.is_authenticated:
        return redirect("xerox:owner_dashboard")
    
    error_message = None
    
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        
        if username and password:
            # Authenticate user using Django's authentication system
            user = authenticate(request, username=username, password=password)
            if user is not None:
                # User credentials are valid, log them in
                login(request, user)
                return redirect("xerox:owner_dashboard")
            else:
                # Invalid credentials
                error_message = "Invalid username or password. Please check your credentials and try again."
        else:
            error_message = "Please enter both username and password."
    
    context = {"error_message": error_message}
    return render(request, "xerox/owner_login.html", context)


@login_required(login_url="xerox:owner_login")
def protected_document_view(request: HttpRequest, file_path: str) -> HttpResponse:
    """
    Protected document view - only authenticated shop owners can access documents.
    Documents are not accessible by direct URL - they must go through this view.
    """
    # Remove any path traversal attempts
    file_path = file_path.lstrip("/")
    if ".." in file_path or file_path.startswith("/"):
        raise Http404("File not found")
    
    # Construct full file path
    full_path = os.path.join(settings.MEDIA_ROOT, file_path)
    
    # Security check: ensure file exists and is within MEDIA_ROOT
    if not os.path.exists(full_path):
        raise Http404("File not found")
    
    # Ensure the file is within MEDIA_ROOT (prevent directory traversal)
    real_media_root = os.path.realpath(settings.MEDIA_ROOT)
    real_file_path = os.path.realpath(full_path)
    if not real_file_path.startswith(real_media_root):
        raise Http404("File not found")
    
    # Serve the file with proper content type
    try:
        content_type, _ = mimetypes.guess_type(full_path)
        if content_type is None:
            content_type = "application/octet-stream"
        return FileResponse(open(full_path, "rb"), content_type=content_type)
    except Exception as e:
        raise Http404("File not found")


@login_required(login_url="xerox:owner_login")
def owner_dashboard_view(request: HttpRequest) -> HttpResponse:
    """
    Page for shop owner to see and manage all jobs in the queue.
    Requires authenticated user login.
    """

    if request.method == "POST":
        action = request.POST.get("action")
        try:
            job_id = int(request.POST.get("job_id", "0"))
        except ValueError:
            job_id = 0

        job_index = next((i for i, j in enumerate(QUEUE) if j.get("id") == job_id), None)

        if job_index is not None:
            job = QUEUE[job_index]
            
            # Check payment status before allowing completion
            if action == "complete":
                if job.get("payment_status") != "paid":
                    # Cannot complete unpaid jobs
                    owner_name = request.user.get_full_name() or request.user.username
                    # Add protected document URLs
                    queue_with_urls = []
                    for j in QUEUE:
                        j_copy = dict(j)
                        if j_copy.get("document_path"):
                            j_copy["document_url"] = reverse("xerox:protected_document", args=[j_copy["document_path"]])
                        queue_with_urls.append(j_copy)
                    
                    context = {
                        "owner": owner_name,
                        "queue": queue_with_urls,
                        "error": "Cannot complete job. Payment not received yet.",
                    }
                    return render(request, "xerox/owner_dashboard.html", context)
            
            job = QUEUE.pop(job_index)
            now_str = datetime.now().strftime("%d-%m-%Y %H:%M")
            if action == "complete":
                job["status"] = "completed"
                job["closed_at"] = now_str
                HISTORY.append(job)
            elif action == "cancel":
                job["status"] = "cancelled"
                job["closed_at"] = now_str
                HISTORY.append(job)
            else:
                # Unknown action -> put it back
                QUEUE.insert(job_index, job)

        return redirect("xerox:owner_dashboard")

    owner_name = request.user.get_full_name() or request.user.username
    
    # Add protected document URLs for each job
    queue_with_urls = []
    for job in QUEUE:
        job_copy = dict(job)
        if job_copy.get("document_path"):
            job_copy["document_url"] = reverse("xerox:protected_document", args=[job_copy["document_path"]])
        queue_with_urls.append(job_copy)
    
    context = {
        "owner": owner_name,
        "queue": queue_with_urls,
    }
    return render(request, "xerox/owner_dashboard.html", context)


@login_required(login_url="xerox:owner_login")
def owner_history_view(request: HttpRequest) -> HttpResponse:
    """
    Page for shop owner to see completed jobs.
    Requires authenticated user login.
    """
    owner_name = request.user.get_full_name() or request.user.username
    
    # Add protected document URLs for each job
    history_with_urls = []
    for job in HISTORY:
        job_copy = dict(job)
        if job_copy.get("document_path"):
            job_copy["document_url"] = reverse("xerox:protected_document", args=[job_copy["document_path"]])
        history_with_urls.append(job_copy)
    
    context = {"owner": owner_name, "history": history_with_urls}
    return render(request, "xerox/history.html", context)


def owner_logout_view(request: HttpRequest) -> HttpResponse:
    """
    Logout the shop owner.
    """
    logout(request)
    return redirect("xerox:home")

