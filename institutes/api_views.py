"""JSON REST API views for the React.js frontend and Python business layer."""
import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import (
    AuthorizationPolicy,
    Course,
    DemoBooking,
    Enquiry,
    Favorite,
    Institute,
    Review,
    StudentProfile,
)
from .services import (
    apply_user_authorization,
    build_comparison_matrix,
    get_admin_dashboard_analytics,
    get_or_create_policy,
    get_or_create_student_profile,
    recalculate_institute_rating,
    recommend_institutes,
    serialize_institute,
    serialize_policy,
    serialize_user,
)

POPULAR_COURSES = [
    "Python",
    "Java",
    "Data Science",
    "Software Testing",
    "AWS",
    "DevOps",
    "Full Stack",
    "React",
    "Power BI",
]


def _parse_json(request):
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return None


def _auth_error(message, status=401):
    return JsonResponse({"error": message}, status=status)


def api_login_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return _auth_error("Authentication required. Please sign in.", 401)
        if not request.user.is_active:
            return _auth_error("Your account is deactivated. Contact an administrator.", 403)
        if not (request.user.is_staff or request.user.is_superuser):
            profile = get_or_create_student_profile(request.user)
            if profile.authorization_status == "pending":
                return _auth_error("Your student account is awaiting administrator authorization.", 403)
            if profile.authorization_status == "suspended":
                return _auth_error("Your student account has been suspended by an administrator.", 403)
        return view_func(request, *args, **kwargs)

    return _wrapped


def api_admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return _auth_error("Administrator authentication required.", 401)
        if not request.user.is_active or not (request.user.is_staff or request.user.is_superuser):
            return _auth_error("Administrator permission required.", 403)
        return view_func(request, *args, **kwargs)

    return _wrapped


def _enforce_feature_access(request, permission_field: str):
    """Check global policy + per-student permission before allowing view/compare/book/review."""
    policy = get_or_create_policy()
    user = request.user

    if user.is_authenticated and (user.is_staff or user.is_superuser):
        return None

    if permission_field == "can_view_institutes" and policy.allow_public_institute_browsing:
        if not user.is_authenticated:
            return None

    if permission_field == "can_compare_institutes" and policy.allow_public_institute_browsing:
        if not user.is_authenticated:
            return None

    if not user.is_authenticated:
        return _auth_error("Please sign in to access this feature.", 401)

    if not user.is_active:
        return _auth_error("Your account is inactive.", 403)

    profile = get_or_create_student_profile(user)
    if profile.authorization_status != "approved":
        return _auth_error(
            f"Account status is '{profile.get_authorization_status_display()}'. Administrator approval required.",
            403,
        )
    if not getattr(profile, permission_field, True):
        return _auth_error(
            "An administrator has restricted this permission for your account.",
            403,
        )
    return None


@ensure_csrf_cookie
@require_GET
def api_csrf(request):
    return JsonResponse({"ok": True})


@ensure_csrf_cookie
@require_GET
def api_me(request):
    policy = get_or_create_policy()
    return JsonResponse({
        "authenticated": request.user.is_authenticated,
        "user": serialize_user(request.user) if request.user.is_authenticated else None,
        "policy": serialize_policy(policy),
    })


@require_POST
def api_register(request):
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    password_confirm = data.get("password_confirm") or data.get("password2") or password
    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    qualification = (data.get("qualification") or "").strip()
    college = (data.get("college") or "").strip()

    if not username or not email or not password:
        return JsonResponse({"error": "Username, email, and password are required."}, status=400)
    if password != password_confirm:
        return JsonResponse({"error": "Passwords do not match."}, status=400)
    if User.objects.filter(username__iexact=username).exists():
        return JsonResponse({"error": "That username is already taken."}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return JsonResponse({"error": "An account with this email already exists."}, status=400)

    temp_user = User(username=username, email=email)
    try:
        validate_password(password, user=temp_user)
    except ValidationError as exc:
        return JsonResponse({"error": " ".join(exc.messages)}, status=400)

    name_parts = full_name.split(None, 1)
    first_name = name_parts[0] if name_parts else ""
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    policy = get_or_create_policy()
    requires_approval = policy.require_student_approval

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        is_staff=False,
        is_superuser=False,
        is_active=True,
    )
    StudentProfile.objects.create(
        user=user,
        phone=phone,
        qualification=qualification,
        college=college,
        authorization_status="pending" if requires_approval else "approved",
        approved_at=None if requires_approval else timezone.now(),
    )

    if requires_approval:
        return JsonResponse(
            {
                "pending_approval": True,
                "message": "Registration submitted! An administrator must authorize your account before you can sign in.",
                "user": serialize_user(user),
            },
            status=201,
        )

    login(request, user)
    return JsonResponse(
        {
            "pending_approval": False,
            "message": "Student account created and signed in.",
            "user": serialize_user(user),
            "policy": serialize_policy(policy),
        },
        status=201,
    )


@require_POST
def api_login(request):
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return JsonResponse({"error": "Username and password are required."}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        # Check if user exists but was deactivated/suspended
        existing = User.objects.filter(username=username).first()
        if existing and not existing.is_active and existing.check_password(password):
            return JsonResponse(
                {"error": "Your account has been suspended or deactivated by an administrator."},
                status=403,
            )
        return JsonResponse({"error": "Invalid username or password."}, status=401)

    if not user.is_staff and not user.is_superuser:
        profile = get_or_create_student_profile(user)
        if profile.authorization_status == "pending":
            return JsonResponse(
                {"error": "Your registration is pending administrator authorization."},
                status=403,
            )
        if profile.authorization_status == "suspended":
            return JsonResponse(
                {"error": "Your account is suspended. Please contact the administrator."},
                status=403,
            )

    login(request, user)
    policy = get_or_create_policy()
    return JsonResponse({
        "message": "Signed in successfully.",
        "user": serialize_user(user),
        "policy": serialize_policy(policy),
    })


@require_POST
def api_logout(request):
    logout(request)
    return JsonResponse({"message": "Signed out successfully."})


@require_GET
def api_overview(request):
    """Public homepage summary metrics and featured institutes."""
    active = Institute.objects.filter(is_active=True)
    featured = active.order_by("-rating", "-total_reviews")[:6]
    pune_areas = list(active.values_list("area", flat=True).distinct().order_by("area"))
    favorite_ids = set()
    if request.user.is_authenticated:
        favorite_ids = set(
            Favorite.objects.filter(user=request.user).values_list("institute_id", flat=True)
        )
    return JsonResponse({
        "stats": {
            "total_institutes": active.count(),
            "total_areas": len(pune_areas),
            "total_enquiries": Enquiry.objects.count(),
            "total_bookings": DemoBooking.objects.count(),
        },
        "pune_areas": pune_areas,
        "popular_courses": POPULAR_COURSES,
        "featured_institutes": [
            serialize_institute(inst, favorite_ids=favorite_ids) for inst in featured
        ],
    })


@require_GET
def api_institutes(request):
    denied = _enforce_feature_access(request, "can_view_institutes")
    if denied:
        return denied

    queryset = Institute.objects.filter(is_active=True)
    query = request.GET.get("q", "").strip()
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query)
            | Q(area__icontains=query)
            | Q(city__icontains=query)
            | Q(address__icontains=query)
            | Q(courses_offered__icontains=query)
            | Q(description__icontains=query)
        )
    area = request.GET.get("area", "").strip()
    if area:
        queryset = queryset.filter(area__icontains=area)
    course = request.GET.get("course", "").strip()
    if course:
        queryset = queryset.filter(courses_offered__icontains=course)
    mode = request.GET.get("mode", "").strip().lower()
    if mode in {"online", "offline", "hybrid"}:
        queryset = queryset.filter(training_mode=mode)
    if request.GET.get("placement", "").lower() in {"1", "true", "yes"}:
        queryset = queryset.filter(placement_assistance=True)

    sort = request.GET.get("sort", "rating")
    if sort == "reviews":
        queryset = queryset.order_by("-total_reviews", "-rating")
    elif sort == "newest":
        queryset = queryset.order_by("-created_at")
    elif sort == "oldest":
        queryset = queryset.order_by("established_year")
    else:
        queryset = queryset.order_by("-rating", "-total_reviews", "-created_at")

    active_all = Institute.objects.filter(is_active=True)
    favorite_ids = set()
    if request.user.is_authenticated:
        favorite_ids = set(
            Favorite.objects.filter(user=request.user).values_list("institute_id", flat=True)
        )

    return JsonResponse({
        "count": queryset.count(),
        "institutes": [
            serialize_institute(inst, favorite_ids=favorite_ids, include_courses=True)
            for inst in queryset
        ],
        "filters": {
            "areas": list(active_all.values_list("area", flat=True).distinct().order_by("area")),
            "popular_courses": POPULAR_COURSES,
        },
    })


@require_GET
def api_institute_detail(request, pk):
    denied = _enforce_feature_access(request, "can_view_institutes")
    if denied:
        return denied

    inst = get_object_or_404(Institute, pk=pk, is_active=True)
    favorite_ids = set()
    if request.user.is_authenticated:
        favorite_ids = set(
            Favorite.objects.filter(user=request.user, institute=inst).values_list("institute_id", flat=True)
        )
    related = Institute.objects.filter(is_active=True).exclude(pk=inst.pk).order_by("-rating")[:3]
    return JsonResponse({
        "institute": serialize_institute(
            inst,
            favorite_ids=favorite_ids,
            include_courses=True,
            include_reviews=True,
        ),
        "related_institutes": [serialize_institute(item, favorite_ids=favorite_ids) for item in related],
    })


@require_GET
def api_recommendations(request):
    denied = _enforce_feature_access(request, "can_view_institutes")
    if denied:
        return denied

    mode = request.GET.get("mode", "").strip().lower()
    if mode and mode not in {"online", "offline", "hybrid"}:
        return JsonResponse({"error": "mode must be online, offline or hybrid"}, status=400)
    try:
        limit = int(request.GET.get("limit", 6))
    except (TypeError, ValueError):
        return JsonResponse({"error": "limit must be a number"}, status=400)

    ranked = recommend_institutes(
        course=request.GET.get("course", ""),
        area=request.GET.get("area", ""),
        mode=mode,
        placement=request.GET.get("placement", "").lower() in {"1", "true", "yes"},
        limit=limit,
    )
    favorite_ids = set()
    if request.user.is_authenticated:
        favorite_ids = set(
            Favorite.objects.filter(user=request.user).values_list("institute_id", flat=True)
        )
    results = []
    for item in ranked:
        serialized = serialize_institute(item, favorite_ids=favorite_ids)
        serialized["recommendation_score"] = item.recommendation_score
        serialized["reasons"] = item.recommendation_reasons
        results.append(serialized)
    return JsonResponse({"count": len(results), "recommendations": results})


@require_GET
def api_compare(request):
    denied = _enforce_feature_access(request, "can_compare_institutes")
    if denied:
        return denied

    raw_ids = []
    for value in request.GET.getlist("ids"):
        for part in value.split(","):
            part = part.strip()
            if part.isdigit():
                raw_ids.append(int(part))
    unique_ids = list(dict.fromkeys(raw_ids))[:4]
    institutes_map = {
        inst.id: inst
        for inst in Institute.objects.filter(id__in=unique_ids, is_active=True)
    }
    ordered = [institutes_map[i] for i in unique_ids if i in institutes_map]
    matrix = build_comparison_matrix(ordered)
    all_choices = [
        {"id": item.id, "name": item.name, "area": item.area}
        for item in Institute.objects.filter(is_active=True).order_by("name")
    ]
    matrix["available_institutes"] = all_choices
    return JsonResponse(matrix)


@api_login_required
@require_POST
def api_toggle_favorite(request, pk):
    if request.user.is_staff:
        return JsonResponse({"error": "Only student accounts can save favourites."}, status=403)
    inst = get_object_or_404(Institute, pk=pk, is_active=True)
    fav, created = Favorite.objects.get_or_create(user=request.user, institute=inst)
    if not created:
        fav.delete()
        return JsonResponse({"favorited": False, "message": "Removed from favourites."})
    return JsonResponse({"favorited": True, "message": "Saved to favourites."})


@api_login_required
@require_POST
def api_book_demo(request, pk):
    if request.user.is_staff:
        return JsonResponse({"error": "Please sign in with a student account to book demos."}, status=403)
    denied = _enforce_feature_access(request, "can_book_demo")
    if denied:
        return denied

    inst = get_object_or_404(Institute, pk=pk, is_active=True)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    course = (data.get("course") or "").strip()
    preferred_date_raw = (data.get("preferred_date") or "").strip()
    preferred_time = (data.get("preferred_time") or "").strip()
    training_mode = (data.get("training_mode") or inst.training_mode or "offline").strip().lower()
    message = (data.get("message") or "").strip()

    if not course or not preferred_date_raw:
        return JsonResponse({"error": "Course and preferred date are required."}, status=400)
    try:
        preferred_date = datetime.strptime(preferred_date_raw, "%Y-%m-%d").date()
    except ValueError:
        return JsonResponse({"error": "Preferred date must be YYYY-MM-DD."}, status=400)
    if preferred_date < date.today():
        return JsonResponse({"error": "Preferred date cannot be in the past."}, status=400)
    if training_mode not in {"offline", "online", "hybrid"}:
        training_mode = "offline"

    policy = get_or_create_policy()
    initial_status = "confirmed" if policy.auto_confirm_demo_bookings else "pending"

    booking = DemoBooking.objects.create(
        user=request.user,
        institute=inst,
        course=course,
        preferred_date=preferred_date,
        preferred_time=preferred_time,
        training_mode=training_mode,
        message=message,
        status=initial_status,
    )
    return JsonResponse(
        {
            "message": (
                "Demo class confirmed automatically!"
                if initial_status == "confirmed"
                else "Demo class request submitted and pending confirmation."
            ),
            "booking": {
                "id": booking.id,
                "institute_id": inst.id,
                "institute_name": inst.name,
                "course": booking.course,
                "preferred_date": booking.preferred_date.isoformat(),
                "preferred_time": booking.preferred_time,
                "training_mode": booking.training_mode,
                "status": booking.status,
                "status_label": booking.get_status_display(),
            },
        },
        status=201,
    )


@api_login_required
@require_POST
def api_submit_review(request, pk):
    if request.user.is_staff:
        return JsonResponse({"error": "Administrators cannot submit student reviews."}, status=403)
    denied = _enforce_feature_access(request, "can_submit_review")
    if denied:
        return denied

    inst = get_object_or_404(Institute, pk=pk, is_active=True)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Rating must be an integer between 1 and 5."}, status=400)
    comment = (data.get("comment") or "").strip()
    if rating < 1 or rating > 5 or not comment:
        return JsonResponse({"error": "Please provide a rating (1-5) and a review comment."}, status=400)

    policy = get_or_create_policy()
    auto_approve = not policy.require_review_approval
    review, _ = Review.objects.update_or_create(
        user=request.user,
        institute=inst,
        defaults={
            "rating": rating,
            "comment": comment,
            "is_approved": auto_approve,
        },
    )
    if auto_approve:
        recalculate_institute_rating(inst)
    return JsonResponse(
        {
            "message": (
                "Review published!"
                if auto_approve
                else "Review submitted and awaiting administrator approval."
            ),
            "review": {
                "id": review.id,
                "rating": review.rating,
                "comment": review.comment,
                "is_approved": review.is_approved,
            },
        },
        status=201,
    )


@require_POST
def api_create_enquiry(request):
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    course = (data.get("course") or "python").strip()
    mode = (data.get("preferred_training_mode") or "offline").strip()
    qualification = (data.get("qualification") or "").strip()
    college = (data.get("college") or "").strip()
    message = (data.get("message") or "").strip()
    institute_id = data.get("institute_id")

    if request.user.is_authenticated:
        name = name or (request.user.get_full_name() or request.user.username)
        email = email or request.user.email
        profile = get_or_create_student_profile(request.user)
        phone = phone or profile.phone

    if not name or not email or not phone:
        return JsonResponse({"error": "Name, email, and phone are required."}, status=400)
    if course not in dict(Enquiry.COURSE_CHOICES):
        course = "other"
    if mode not in {"online", "offline", "hybrid"}:
        mode = "offline"

    institute = None
    if institute_id:
        institute = Institute.objects.filter(pk=institute_id, is_active=True).first()

    enquiry = Enquiry.objects.create(
        user=request.user if request.user.is_authenticated else None,
        name=name,
        email=email,
        phone=phone,
        qualification=qualification,
        college=college,
        course=course,
        preferred_training_mode=mode,
        message=message,
        institute=institute,
    )
    return JsonResponse(
        {
            "message": "Enquiry submitted successfully.",
            "enquiry": {
                "id": enquiry.id,
                "name": enquiry.name,
                "course": enquiry.get_course_display(),
                "institute_name": institute.name if institute else "General Pune Guidance",
                "status": enquiry.status,
                "created_at": enquiry.created_at.isoformat(),
            },
        },
        status=201,
    )


@api_login_required
@require_GET
def api_student_dashboard(request):
    if request.user.is_staff:
        return JsonResponse({"error": "Use the administrator console."}, status=403)

    favorites = Favorite.objects.filter(user=request.user).select_related("institute")
    bookings = DemoBooking.objects.filter(user=request.user).select_related("institute")
    enquiries = Enquiry.objects.filter(user=request.user).select_related("institute")
    reviews = Review.objects.filter(user=request.user).select_related("institute")

    return JsonResponse({
        "user": serialize_user(request.user),
        "favorites": [serialize_institute(fav.institute, favorite_ids={fav.institute_id}) for fav in favorites],
        "bookings": [
            {
                "id": b.id,
                "institute_id": b.institute_id,
                "institute_name": b.institute.name,
                "institute_area": b.institute.area,
                "course": b.course,
                "preferred_date": b.preferred_date.isoformat(),
                "preferred_time": b.preferred_time,
                "training_mode": b.training_mode,
                "training_mode_label": b.get_training_mode_display(),
                "message": b.message,
                "admin_remark": b.admin_remark,
                "status": b.status,
                "status_label": b.get_status_display(),
                "created_at": b.created_at.isoformat(),
            }
            for b in bookings
        ],
        "enquiries": [
            {
                "id": e.id,
                "institute_id": e.institute_id,
                "institute_name": e.institute.name if e.institute else "Not selected",
                "course": e.get_course_display(),
                "preferred_training_mode": e.preferred_training_mode,
                "status": e.status,
                "status_label": e.get_status_display(),
                "message": e.message or "",
                "created_at": e.created_at.isoformat(),
            }
            for e in enquiries
        ],
        "reviews": [
            {
                "id": r.id,
                "institute_id": r.institute_id,
                "institute_name": r.institute.name,
                "rating": r.rating,
                "comment": r.comment,
                "is_approved": r.is_approved,
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ],
    })


@api_login_required
@require_POST
def api_student_cancel_booking(request, pk):
    booking = get_object_or_404(DemoBooking, pk=pk, user=request.user)
    if booking.status in {"cancelled", "completed"}:
        return JsonResponse({"error": "This booking can no longer be cancelled."}, status=400)
    booking.status = "cancelled"
    booking.save(update_fields=["status", "updated_at"])
    return JsonResponse({"message": "Demo booking cancelled.", "status": booking.status})


# ---------------- Admin Authorization & Management APIs ----------------

@api_admin_required
@require_GET
def api_admin_dashboard(request):
    analytics = get_admin_dashboard_analytics(today=timezone.localdate())
    analytics["today"] = analytics["today"].isoformat()
    pending_students = StudentProfile.objects.filter(
        authorization_status="pending", user__is_staff=False
    ).count()
    analytics["pending_students"] = pending_students
    analytics["policy"] = serialize_policy(get_or_create_policy())
    analytics["recent_enquiries"] = [
        {
            "id": e.id,
            "name": e.name,
            "email": e.email,
            "phone": e.phone,
            "course": e.get_course_display(),
            "institute_name": e.institute.name if e.institute else "Not selected",
            "status": e.status,
            "status_label": e.get_status_display(),
            "created_at": e.created_at.isoformat(),
        }
        for e in Enquiry.objects.select_related("institute").order_by("-created_at")[:8]
    ]
    analytics["recent_bookings"] = [
        {
            "id": b.id,
            "student_username": b.user.username,
            "student_name": b.user.get_full_name() or b.user.username,
            "institute_name": b.institute.name,
            "course": b.course,
            "preferred_date": b.preferred_date.isoformat(),
            "preferred_time": b.preferred_time,
            "training_mode": b.training_mode,
            "status": b.status,
            "status_label": b.get_status_display(),
        }
        for b in DemoBooking.objects.select_related("user", "institute").order_by("-created_at")[:8]
    ]
    return JsonResponse(analytics)


@api_admin_required
@require_http_methods(["GET", "POST"])
def api_admin_policy(request):
    policy = get_or_create_policy()
    if request.method == "GET":
        return JsonResponse({"policy": serialize_policy(policy)})

    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    for field in (
        "require_student_approval",
        "allow_public_institute_browsing",
        "require_review_approval",
        "auto_confirm_demo_bookings",
    ):
        if field in data:
            setattr(policy, field, bool(data[field]))
    policy.updated_by = request.user
    policy.save()
    return JsonResponse({"message": "Authorization policy updated.", "policy": serialize_policy(policy)})


@api_admin_required
@require_GET
def api_admin_users(request):
    users = User.objects.select_related("student_profile").annotate(
        booking_count=Count("demo_bookings", distinct=True),
        enquiry_count=Count("training_enquiries", distinct=True),
        favorite_count=Count("institute_favorites", distinct=True),
    ).order_by("-date_joined")

    status_filter = request.GET.get("status", "").strip()
    role_filter = request.GET.get("role", "").strip()
    query = request.GET.get("q", "").strip().lower()

    results = []
    for u in users:
        serialized = serialize_user(u)
        serialized["booking_count"] = u.booking_count
        serialized["enquiry_count"] = u.enquiry_count
        serialized["favorite_count"] = u.favorite_count
        if role_filter and serialized["role"] != role_filter:
            continue
        if status_filter and serialized["authorization_status"] != status_filter:
            continue
        if query and not (
            query in serialized["username"].lower()
            or query in serialized["email"].lower()
            or query in serialized["full_name"].lower()
            or query in (serialized["college"] or "").lower()
        ):
            continue
        results.append(serialized)
    return JsonResponse({"users": results, "count": len(results)})


@api_admin_required
@require_POST
def api_admin_authorize_user(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    ok, msg = apply_user_authorization(request.user, target_user, data)
    if not ok:
        return JsonResponse({"error": msg}, status=400)
    return JsonResponse({"message": msg, "user": serialize_user(target_user)})


@api_admin_required
@require_http_methods(["DELETE"])
def api_admin_delete_user(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if target_user.id == request.user.id:
        return JsonResponse({"error": "You cannot delete your own account."}, status=400)
    username = target_user.username
    target_user.delete()
    return JsonResponse({"message": f"User '{username}' deleted."})


@api_admin_required
@require_http_methods(["GET", "POST"])
def api_admin_institutes(request):
    if request.method == "GET":
        items = Institute.objects.all().order_by("-created_at")
        return JsonResponse({
            "institutes": [serialize_institute(inst, include_courses=True) for inst in items]
        })

    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)
    required = ["name", "email", "phone", "address", "area", "pincode", "established_year", "description", "courses_offered"]
    missing = [f for f in required if not str(data.get(f, "")).strip()]
    if missing:
        return JsonResponse({"error": f"Missing required fields: {', '.join(missing)}"}, status=400)

    try:
        established_year = int(data["established_year"])
    except (TypeError, ValueError):
        return JsonResponse({"error": "Established year must be a number."}, status=400)

    try:
        rating = Decimal(str(data.get("rating", 4.5)))
    except InvalidOperation:
        rating = Decimal("4.5")

    inst = Institute.objects.create(
        name=data["name"].strip(),
        email=data["email"].strip(),
        phone=data["phone"].strip(),
        whatsapp_number=(data.get("whatsapp_number") or "").strip() or None,
        website=(data.get("website") or "").strip() or None,
        address=data["address"].strip(),
        area=data["area"].strip(),
        city=(data.get("city") or "Pune").strip(),
        state=(data.get("state") or "Maharashtra").strip(),
        pincode=data["pincode"].strip(),
        established_year=established_year,
        description=data["description"].strip(),
        courses_offered=data["courses_offered"].strip(),
        training_mode=data.get("training_mode") if data.get("training_mode") in {"online", "offline", "hybrid"} else "hybrid",
        batch_timings=(data.get("batch_timings") or "Weekday & Weekend Batches").strip(),
        course_duration=(data.get("course_duration") or "3 - 6 Months").strip(),
        fee_range=(data.get("fee_range") or "Contact for Fee Details").strip(),
        placement_assistance=bool(data.get("placement_assistance", True)),
        rating=min(max(rating, Decimal("0")), Decimal("5")),
        is_active=bool(data.get("is_active", True)),
    )
    return JsonResponse({"message": "Institute added.", "institute": serialize_institute(inst, include_courses=True)}, status=201)


@api_admin_required
@require_http_methods(["PUT", "PATCH", "DELETE"])
def api_admin_institute_detail(request, pk):
    inst = get_object_or_404(Institute, pk=pk)
    if request.method == "DELETE":
        name = inst.name
        inst.delete()
        return JsonResponse({"message": f"Institute '{name}' deleted."})

    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    text_fields = [
        "name", "email", "phone", "address", "area", "city", "state",
        "pincode", "description", "courses_offered", "batch_timings",
        "course_duration", "fee_range",
    ]
    for field in text_fields:
        if field in data:
            setattr(inst, field, str(data[field]).strip())

    for opt_field in ("whatsapp_number", "website"):
        if opt_field in data:
            setattr(inst, opt_field, str(data[opt_field]).strip() or None)

    if "training_mode" in data and data["training_mode"] in {"online", "offline", "hybrid"}:
        inst.training_mode = data["training_mode"]
    if "established_year" in data:
        try:
            inst.established_year = int(data["established_year"])
        except (TypeError, ValueError):
            return JsonResponse({"error": "Established year must be numeric."}, status=400)
    if "rating" in data:
        try:
            inst.rating = min(max(Decimal(str(data["rating"])), Decimal("0")), Decimal("5"))
        except InvalidOperation:
            pass
    for bool_field in ("placement_assistance", "is_active"):
        if bool_field in data:
            setattr(inst, bool_field, bool(data[bool_field]))

    inst.save()
    return JsonResponse({"message": "Institute updated.", "institute": serialize_institute(inst, include_courses=True)})


@api_admin_required
@require_http_methods(["GET", "POST"])
def api_admin_courses(request):
    if request.method == "GET":
        courses = Course.objects.select_related("institute").order_by("institute__name", "name")
        return JsonResponse({
            "courses": [
                {
                    "id": c.id,
                    "institute_id": c.institute_id,
                    "institute_name": c.institute.name,
                    "name": c.name,
                    "description": c.description,
                    "duration": c.duration,
                    "fee": float(c.fee) if c.fee is not None else None,
                    "syllabus": c.syllabus,
                    "is_active": c.is_active,
                }
                for c in courses
            ]
        })

    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)
    inst = get_object_or_404(Institute, pk=data.get("institute_id"))
    name = (data.get("name") or "").strip()
    if not name:
        return JsonResponse({"error": "Course name is required."}, status=400)
    fee = None
    if data.get("fee") not in (None, ""):
        try:
            fee = Decimal(str(data["fee"]))
        except InvalidOperation:
            return JsonResponse({"error": "Fee must be a valid number."}, status=400)

    course, created = Course.objects.update_or_create(
        institute=inst,
        name=name,
        defaults={
            "description": (data.get("description") or "").strip(),
            "duration": (data.get("duration") or "").strip(),
            "fee": fee,
            "syllabus": (data.get("syllabus") or "").strip(),
            "is_active": bool(data.get("is_active", True)),
        },
    )
    return JsonResponse(
        {
            "message": "Course created." if created else "Course updated.",
            "course": {
                "id": course.id,
                "institute_id": inst.id,
                "institute_name": inst.name,
                "name": course.name,
                "duration": course.duration,
                "fee": float(course.fee) if course.fee is not None else None,
            },
        },
        status=201 if created else 200,
    )


@api_admin_required
@require_http_methods(["DELETE"])
def api_admin_delete_course(request, pk):
    course = get_object_or_404(Course, pk=pk)
    course.delete()
    return JsonResponse({"message": "Course deleted."})


@api_admin_required
@require_GET
def api_admin_bookings(request):
    bookings = DemoBooking.objects.select_related("user", "institute").order_by("-created_at")
    return JsonResponse({
        "bookings": [
            {
                "id": b.id,
                "user_id": b.user_id,
                "student_username": b.user.username,
                "student_name": b.user.get_full_name() or b.user.username,
                "student_email": b.user.email,
                "institute_id": b.institute_id,
                "institute_name": b.institute.name,
                "course": b.course,
                "preferred_date": b.preferred_date.isoformat(),
                "preferred_time": b.preferred_time,
                "training_mode": b.training_mode,
                "training_mode_label": b.get_training_mode_display(),
                "message": b.message,
                "admin_remark": b.admin_remark,
                "status": b.status,
                "status_label": b.get_status_display(),
                "created_at": b.created_at.isoformat(),
            }
            for b in bookings
        ]
    })


@api_admin_required
@require_POST
def api_admin_update_booking(request, pk):
    booking = get_object_or_404(DemoBooking, pk=pk)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)
    status = data.get("status")
    if status not in dict(DemoBooking.STATUS_CHOICES):
        return JsonResponse({"error": "Invalid booking status."}, status=400)
    booking.status = status
    if "admin_remark" in data:
        booking.admin_remark = str(data["admin_remark"]).strip()
    booking.save(update_fields=["status", "admin_remark", "updated_at"])
    return JsonResponse({
        "message": f"Booking marked as {booking.get_status_display()}.",
        "status": booking.status,
        "status_label": booking.get_status_display(),
        "admin_remark": booking.admin_remark,
    })


@api_admin_required
@require_GET
def api_admin_enquiries(request):
    enquiries = Enquiry.objects.select_related("institute", "user").order_by("-created_at")
    return JsonResponse({
        "enquiries": [
            {
                "id": e.id,
                "name": e.name,
                "email": e.email,
                "phone": e.phone,
                "qualification": e.qualification,
                "college": e.college or "",
                "course": e.get_course_display(),
                "preferred_training_mode": e.preferred_training_mode,
                "institute_name": e.institute.name if e.institute else "Not selected",
                "message": e.message or "",
                "status": e.status,
                "status_label": e.get_status_display(),
                "created_at": e.created_at.isoformat(),
            }
            for e in enquiries
        ]
    })


@api_admin_required
@require_POST
def api_admin_update_enquiry(request, pk):
    enquiry = get_object_or_404(Enquiry, pk=pk)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)
    status = data.get("status")
    if status not in dict(Enquiry._meta.get_field("status").choices):
        return JsonResponse({"error": "Invalid enquiry status."}, status=400)
    enquiry.status = status
    enquiry.save(update_fields=["status", "updated_at"])
    return JsonResponse({"message": "Enquiry status updated.", "status": enquiry.status})


@api_admin_required
@require_GET
def api_admin_reviews(request):
    reviews = Review.objects.select_related("user", "institute").order_by("-created_at")
    return JsonResponse({
        "reviews": [
            {
                "id": r.id,
                "username": r.user.username,
                "institute_id": r.institute_id,
                "institute_name": r.institute.name,
                "rating": r.rating,
                "comment": r.comment,
                "is_approved": r.is_approved,
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ]
    })


@api_admin_required
@require_POST
def api_admin_moderate_review(request, pk):
    review = get_object_or_404(Review, pk=pk)
    data = _parse_json(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)
    action = data.get("action")
    inst = review.institute
    if action == "approve":
        review.is_approved = True
        review.save(update_fields=["is_approved"])
        recalculate_institute_rating(inst)
        return JsonResponse({"message": "Review approved and published."})
    if action == "reject":
        review.delete()
        recalculate_institute_rating(inst)
        return JsonResponse({"message": "Review rejected and removed."})
    return JsonResponse({"error": "action must be approve or reject."}, status=400)


@api_admin_required
@require_GET
def api_admin_export_enquiries_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="student_enquiries.csv"'
    writer = csv.writer(response)
    writer.writerow(["Name", "Email", "Phone", "Course", "Institute", "Mode", "Status", "Created"])
    for item in Enquiry.objects.select_related("institute").order_by("-created_at"):
        writer.writerow([
            item.name,
            item.email,
            item.phone,
            item.get_course_display(),
            item.institute.name if item.institute else "",
            item.preferred_training_mode,
            item.status,
            item.created_at.isoformat(),
        ])
    return response
