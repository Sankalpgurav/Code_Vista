import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.db.models import Count, Avg
from django.http import HttpResponse
from django.utils.http import url_has_allowed_host_and_scheme
import csv
from datetime import date, timedelta
from django.utils import timezone
from django.http import JsonResponse
from django.views.generic import ListView, DetailView
from django.views.decorators.http import require_POST
from django.db.models import Q

from .models import Institute, Enquiry, Course, Favorite, Review, DemoBooking
from .forms import InstituteForm, EnquiryForm, QuickEnquiryForm, DemoBookingForm
from .services import get_admin_dashboard_analytics, recommend_institutes


POPULAR_COURSES = [
    'Python',
    'Java',
    'Data Science',
    'Software Testing',
    'AWS',
    'DevOps',
    'Full Stack',
    'React',
    'Power BI',
]


def home(request):
    """Home page view"""
    active_institutes = Institute.objects.filter(is_active=True)
    institutes = active_institutes.order_by('-created_at')[:6]
    featured_institutes = active_institutes.order_by('-rating', '-total_reviews')[:6]
    total_institutes = active_institutes.count()
    total_enquiries = Enquiry.objects.count()
    pune_areas = list(
        active_institutes.values_list('area', flat=True).distinct().order_by('area')
    )

    context = {
        'institutes': institutes,
        'featured_institutes': featured_institutes,
        'total_institutes': total_institutes,
        'total_areas': len(pune_areas),
        'total_enquiries': total_enquiries,
        'pune_areas': pune_areas,
        'popular_courses': POPULAR_COURSES[:6],
    }
    return render(request, 'institutes/home.html', context)


class InstituteListView(ListView):
    """List all institutes with search and Pune locality/course filters"""
    model = Institute
    template_name = 'institutes/institutes.html'
    context_object_name = 'institutes'
    paginate_by = 12

    def get_queryset(self):
        queryset = Institute.objects.filter(is_active=True)
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) |
                Q(area__icontains=query) |
                Q(city__icontains=query) |
                Q(address__icontains=query) |
                Q(courses_offered__icontains=query) |
                Q(description__icontains=query)
            )
        area = self.request.GET.get('area', '').strip()
        if area:
            queryset = queryset.filter(area__icontains=area)
        city = self.request.GET.get('city', '').strip()
        if city:
            queryset = queryset.filter(city__icontains=city)
        course = self.request.GET.get('course', '').strip()
        if course:
            queryset = queryset.filter(courses_offered__icontains=course)
        mode = self.request.GET.get('mode', '').strip()
        if mode:
            queryset = queryset.filter(training_mode=mode)
        placement = self.request.GET.get('placement', '').strip()
        if placement == '1':
            queryset = queryset.filter(placement_assistance=True)
        return queryset.order_by('-rating', '-total_reviews', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        active = Institute.objects.filter(is_active=True)
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_area'] = self.request.GET.get('area', '')
        context['selected_city'] = self.request.GET.get('city', '')
        context['selected_course'] = self.request.GET.get('course', '')
        context['selected_mode'] = self.request.GET.get('mode', '')
        context['selected_placement'] = self.request.GET.get('placement', '')
        context['areas'] = active.values_list('area', flat=True).distinct().order_by('area')
        context['cities'] = active.values_list('city', flat=True).distinct().order_by('city')
        context['popular_courses'] = POPULAR_COURSES
        context['total_results'] = self.object_list.count()
        return context


class InstituteDetailView(DetailView):
    """Detail view for a single institute with direct quick-enquiry support"""
    model = Institute
    template_name = 'institutes/institute_detail.html'
    context_object_name = 'institute'

    def get_queryset(self):
        return Institute.objects.filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'enquiry_form' not in context:
            context['enquiry_form'] = QuickEnquiryForm()
        context['related_institutes'] = (
            Institute.objects.filter(is_active=True)
            .exclude(pk=self.object.pk)
            .order_by('-rating')[:3]
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = QuickEnquiryForm(request.POST)
        if form.is_valid():
            enquiry = form.save(commit=False)
            enquiry.institute = self.object
            if request.user.is_authenticated:
                enquiry.user = request.user
                enquiry.name = request.user.get_full_name() or request.user.username
                enquiry.email = request.user.email or enquiry.email
            enquiry.save()
            request.session['last_enquiry_id'] = enquiry.id
            messages.success(
                request,
                f'Your enquiry has been sent to {self.object.name}! They will contact you shortly.'
            )
            return redirect('institutes:enquiry-success')
        messages.error(request, 'Please check the enquiry fields below.')
        context = self.get_context_data(enquiry_form=form)
        return self.render_to_response(context)


def enquiry_view(request):
    """Handle enquiry form submission"""
    if request.method == 'POST':
        form = EnquiryForm(request.POST)
        if form.is_valid():
            enquiry = form.save(commit=False)
            if request.user.is_authenticated:
                enquiry.user = request.user
                enquiry.name = request.user.get_full_name() or request.user.username
                enquiry.email = request.user.email or enquiry.email
            enquiry.save()
            request.session['last_enquiry_id'] = enquiry.id
            messages.success(
                request,
                'Your enquiry has been submitted successfully! We will contact you soon.'
            )
            return redirect('institutes:enquiry-success')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        initial = {}
        institute_id = request.GET.get('institute')
        if institute_id:
            try:
                institute = Institute.objects.get(pk=institute_id, is_active=True)
                initial['institute'] = institute
                initial['preferred_training_mode'] = institute.training_mode
            except (Institute.DoesNotExist, ValueError):
                pass
        course_param = request.GET.get('course')
        if course_param:
            initial['course'] = course_param
        form = EnquiryForm(initial=initial)

    institutes = Institute.objects.filter(is_active=True).order_by('name')
    institutes_map = {
        str(inst.id): {
            'id': inst.id,
            'name': inst.name,
            'area': inst.area,
            'city': inst.city,
            'address': f"{inst.address}, {inst.area}, {inst.city} - {inst.pincode}",
            'phone': inst.phone,
            'whatsapp': inst.get_whatsapp_url(),
            'email': inst.email,
            'fee_range': inst.fee_range,
            'batch_timings': inst.batch_timings,
            'courses': inst.courses_offered,
            'maps_url': inst.get_maps_url(),
            'detail_url': f"/institutes/{inst.id}/",
        }
        for inst in institutes
    }
    context = {
        'form': form,
        'institutes': institutes,
        'institutes_json': json.dumps(institutes_map),
    }
    return render(request, 'institutes/enquiry.html', context)


def enquiry_success(request):
    """Success page after enquiry submission"""
    enquiry_id = request.session.get('last_enquiry_id')
    recent_enquiry = None
    if enquiry_id:
        recent_enquiry = Enquiry.objects.select_related('institute').filter(pk=enquiry_id).first()
    if recent_enquiry and request.user.is_authenticated and recent_enquiry.user_id not in (None, request.user.id):
        recent_enquiry = None
    context = {'enquiry': recent_enquiry}
    return render(request, 'institutes/enquiry_success.html', context)


@staff_member_required
def add_institute(request):
    """Add a new institute"""
    if request.method == 'POST':
        form = InstituteForm(request.POST, request.FILES)
        if form.is_valid():
            institute = form.save()
            messages.success(
                request,
                f'Institute "{institute.name}" has been added successfully!'
            )
            return redirect('institutes:institute-detail', pk=institute.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = InstituteForm(initial={'city': 'Pune', 'state': 'Maharashtra'})

    return render(request, 'institutes/add_institute.html', {'form': form})


@staff_member_required
def edit_institute(request, pk):
    """Edit an existing institute"""
    institute = get_object_or_404(Institute, pk=pk)
    if request.method == 'POST':
        form = InstituteForm(request.POST, request.FILES, instance=institute)
        if form.is_valid():
            form.save()
            messages.success(request, f'Institute "{institute.name}" has been updated successfully!')
            return redirect('institutes:institute-detail', pk=institute.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = InstituteForm(instance=institute)

    return render(request, 'institutes/add_institute.html', {'form': form, 'institute': institute})


@staff_member_required
@require_POST
def delete_institute(request, pk):
    """Delete an institute via AJAX"""
    institute = get_object_or_404(Institute, pk=pk)
    name = institute.name
    institute.delete()
    return JsonResponse({'success': True, 'message': f'Institute "{name}" has been deleted.'})


def api_institutes(request):
    institutes = Institute.objects.filter(is_active=True).values(
        'id', 'name', 'area', 'city', 'address', 'phone', 'email',
        'rating', 'training_mode', 'courses_offered', 'fee_range',
        'batch_timings', 'placement_assistance'
    )
    return JsonResponse({'institutes': list(institutes)})


def api_recommendations(request):
    """Return ranked active institutes for the supplied student preferences.

    Example: /api/recommendations/?course=Python&area=Wakad&mode=offline
    Optional parameters: placement=1 and limit=6.
    """
    mode = request.GET.get("mode", "").strip().lower()
    if mode and mode not in {"online", "offline", "hybrid"}:
        return JsonResponse({"error": "mode must be online, offline or hybrid"}, status=400)

    try:
        limit = int(request.GET.get("limit", 6))
    except (TypeError, ValueError):
        return JsonResponse({"error": "limit must be a number"}, status=400)

    institutes = recommend_institutes(
        course=request.GET.get("course", ""),
        area=request.GET.get("area", ""),
        mode=mode,
        placement=request.GET.get("placement", "").lower() in {"1", "true", "yes"},
        limit=limit,
    )
    results = [{
        "id": item.id,
        "name": item.name,
        "area": item.area,
        "city": item.city,
        "rating": float(item.rating or 0),
        "fee_range": item.fee_range,
        "training_mode": item.training_mode,
        "courses": item.get_courses_list(),
        "recommendation_score": item.recommendation_score,
        "reasons": item.recommendation_reasons,
        "detail_url": f"/institutes/{item.id}/",
    } for item in institutes]
    return JsonResponse({"count": len(results), "recommendations": results})


@staff_member_required
def api_enquiries(request):
    enquiries = Enquiry.objects.all().values(
        'id', 'name', 'email', 'phone', 'course', 'institute__name', 'status', 'created_at'
    )
    return JsonResponse({'enquiries': list(enquiries)})


# ---------------- Authentication: one login for every account ----------------
def register_view(request):
    if request.user.is_authenticated:
        return redirect('institutes:admin-dashboard' if request.user.is_staff else 'institutes:student-dashboard')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        email = request.POST.get('email', '').strip()
        if form.is_valid():
            user = form.save(commit=False)
            user.email = email
            user.is_staff = False  # Public registration can never create an admin.
            user.is_superuser = False
            user.save()
            login(request, user)
            messages.success(request, 'Your student account has been created.')
            return redirect('institutes:student-dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'institutes/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('institutes:admin-dashboard' if request.user.is_staff else 'institutes:student-dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            target = 'institutes:admin-dashboard' if user.is_staff else 'institutes:student-dashboard'
            next_url = request.GET.get('next', '')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect(target)
        messages.error(request, 'Invalid username or password.')
    return render(request, 'institutes/login.html')

def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('institutes:home')

@login_required
def student_dashboard(request):
    if request.user.is_staff:
        return redirect('institutes:admin-dashboard')
    context = {
        'favorites': Favorite.objects.filter(user=request.user).select_related('institute'),
        'enquiries': Enquiry.objects.filter(user=request.user).select_related('institute'),
        'bookings': DemoBooking.objects.filter(user=request.user).select_related('institute'),
        'reviews': Review.objects.filter(user=request.user).select_related('institute'),
    }
    return render(request, 'institutes/student_dashboard.html', context)

@login_required
@require_POST
def toggle_favorite(request, pk):
    if request.user.is_staff:
        return redirect('institutes:admin-dashboard')
    institute = get_object_or_404(Institute, pk=pk, is_active=True)
    favorite, created = Favorite.objects.get_or_create(user=request.user, institute=institute)
    if not created:
        favorite.delete()
        messages.info(request, 'Institute removed from your favourites.')
    else:
        messages.success(request, 'Institute saved to your favourites.')
    return redirect(request.POST.get('next') or 'institutes:student-dashboard')

@login_required
def compare_institutes(request):
    ids = request.GET.getlist('ids')
    institutes = Institute.objects.filter(id__in=ids, is_active=True)[:4]
    return render(request, 'institutes/compare.html', {'institutes': institutes})

@login_required
def book_demo(request, pk):
    if request.user.is_staff:
        return redirect('institutes:admin-dashboard')
    institute = get_object_or_404(Institute, pk=pk, is_active=True)
    if request.method == 'POST':
        form = DemoBookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.institute = institute
            booking.save()
            messages.success(request, 'Your demo class request has been submitted.')
            return redirect('institutes:student-dashboard')
    else:
        form = DemoBookingForm()
    return render(request, 'institutes/demo_booking.html', {'form': form, 'institute': institute})

@login_required
@require_POST
def submit_review(request, pk):
    if request.user.is_staff:
        return redirect('institutes:admin-dashboard')
    institute = get_object_or_404(Institute, pk=pk, is_active=True)
    rating = request.POST.get('rating')
    comment = request.POST.get('comment', '').strip()
    if rating in {'1','2','3','4','5'} and comment:
        Review.objects.update_or_create(user=request.user, institute=institute, defaults={'rating': int(rating), 'comment': comment, 'is_approved': False})
        messages.success(request, 'Review submitted and is awaiting administrator approval.')
    else:
        messages.error(request, 'Please provide a rating and review.')
    return redirect('institutes:institute-detail', pk=pk)

@staff_member_required
def admin_dashboard(request):
    """Render dashboard metrics calculated by the Python analytics service."""
    context = get_admin_dashboard_analytics(today=timezone.localdate())
    context.update({
        "recent_enquiries": Enquiry.objects.select_related("institute").order_by("-created_at")[:7],
        "recent_bookings": DemoBooking.objects.select_related("user", "institute").order_by("-created_at")[:5],
        "monthly_labels": json.dumps(context["monthly_labels"]),
        "monthly_enquiries": json.dumps(context["monthly_enquiries"]),
        "enquiry_status_labels": json.dumps(context["enquiry_status_labels"]),
        "enquiry_status_values": json.dumps(context["enquiry_status_values"]),
        "booking_status_values": json.dumps(context["booking_status_values"]),
    })
    return render(request, "institutes/admin_dashboard.html", context)


@staff_member_required
def update_enquiry_status(request, pk):
    if request.method == 'POST':
        enquiry = get_object_or_404(Enquiry, pk=pk)
        status = request.POST.get('status')
        if status in dict(Enquiry._meta.get_field('status').choices):
            enquiry.status = status
            enquiry.save(update_fields=['status', 'updated_at'])
            messages.success(request, 'Enquiry status updated.')
    return redirect('institutes:admin-dashboard')

@staff_member_required
def moderate_review(request, pk):
    if request.method == 'POST':
        review = get_object_or_404(Review, pk=pk)
        action = request.POST.get('action')
        if action == 'approve':
            review.is_approved = True
            review.save(update_fields=['is_approved'])
            approved = Review.objects.filter(institute=review.institute, is_approved=True)
            review.institute.rating = approved.aggregate(avg=Avg('rating'))['avg'] or 0
            review.institute.total_reviews = approved.count()
            review.institute.save(update_fields=['rating', 'total_reviews'])
        elif action == 'reject':
            review.delete()
    return redirect('institutes:admin-dashboard')

@staff_member_required
def update_booking_status(request, pk):
    if request.method == 'POST':
        booking = get_object_or_404(DemoBooking, pk=pk)
        status = request.POST.get('status')
        if status in dict(DemoBooking.STATUS_CHOICES):
            booking.status = status
            booking.save(update_fields=['status'])
    return redirect('institutes:admin-dashboard')

@staff_member_required
def export_enquiries_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="student_enquiries.csv"'
    writer = csv.writer(response)
    writer.writerow(['Name', 'Email', 'Phone', 'Course', 'Institute', 'Status', 'Created'])
    for item in Enquiry.objects.select_related('institute').order_by('-created_at'):
        writer.writerow([item.name, item.email, item.phone, item.get_course_display(), item.institute.name if item.institute else '', item.status, item.created_at])
    return response
