"""Python business logic for institute discovery and admin analytics.

Keep ranking and reporting rules here rather than spreading them across
HTML templates or browser-side JavaScript.
"""
from calendar import monthrange
from datetime import date, timedelta

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone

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
from django.contrib.auth.models import User


def _shift_month(value: date, months: int) -> date:
    """Return the first day of the month shifted by ``months`` months."""
    month_index = value.year * 12 + value.month - 1 + months
    year, zero_based_month = divmod(month_index, 12)
    return date(year, zero_based_month + 1, 1)


def recommend_institutes(*, course="", area="", mode="", placement=False, limit=6):
    """Rank active institutes using transparent, explainable Python scoring.

    Score weights: course match 45, locality match 20, mode match 15,
    placement assistance 10, and public rating 0-10.
    """
    course = (course or "").strip().casefold()
    area = (area or "").strip().casefold()
    mode = (mode or "").strip().casefold()
    candidates = Institute.objects.filter(is_active=True)
    ranked = []

    for institute in candidates.iterator():
        score = 0
        reasons = []
        offered_courses = [item.casefold() for item in institute.get_courses_list()]

        if course:
            if any(course in item or item in course for item in offered_courses):
                score += 45
                reasons.append("Matches your course")
            elif course in institute.description.casefold():
                score += 15
                reasons.append("Course mentioned in institute profile")

        if area and area in institute.area.casefold():
            score += 20
            reasons.append("Matches your preferred area")

        if mode and institute.training_mode.casefold() == mode:
            score += 15
            reasons.append("Matches your training mode")

        if placement and institute.placement_assistance:
            score += 10
            reasons.append("Offers placement assistance")

        rating = float(institute.rating or 0)
        score += min(max(rating, 0), 5) * 2
        if rating:
            reasons.append(f"Rated {rating:.1f}/5")

        institute.recommendation_score = round(score, 1)
        institute.recommendation_reasons = reasons
        ranked.append(institute)

    ranked.sort(
        key=lambda item: (item.recommendation_score, float(item.rating or 0), item.total_reviews),
        reverse=True,
    )
    return ranked[:max(1, min(int(limit), 20))]


def get_admin_dashboard_analytics(today=None):
    """Return dashboard counts and six-month enquiry series with grouped queries."""
    today = today or date.today()
    first_month = _shift_month(today.replace(day=1), -5)
    next_month = _shift_month(today.replace(day=1), 1)

    enquiry_stats = Enquiry.objects.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status="pending")),
        contacted=Count("id", filter=Q(status="contacted")),
        enrolled=Count("id", filter=Q(status="enrolled")),
        rejected=Count("id", filter=Q(status="rejected")),
    )
    review_stats = Review.objects.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(is_approved=False)),
        approved=Count("id", filter=Q(is_approved=True)),
    )
    booking_stats = DemoBooking.objects.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status="pending")),
        confirmed=Count("id", filter=Q(status="confirmed")),
        cancelled=Count("id", filter=Q(status="cancelled")),
        completed=Count("id", filter=Q(status="completed")),
    )
    institute_stats = Institute.objects.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(is_active=True)),
    )
    student_count = User.objects.filter(is_staff=False, is_superuser=False).count()

    monthly_counts = {
        row["month"].date(): row["total"]
        for row in Enquiry.objects.filter(
            created_at__date__gte=first_month,
            created_at__date__lt=next_month,
        ).annotate(month=TruncMonth("created_at")).values("month").annotate(total=Count("id"))
    }
    month_labels, month_values = [], []
    for offset in range(6):
        month = _shift_month(first_month, offset)
        month_labels.append(month.strftime("%b"))
        month_values.append(monthly_counts.get(month, 0))

    return {
        "today": today,
        "institute_count": institute_stats["total"],
        "active_institute_count": institute_stats["active"],
        "student_count": student_count,
        "enquiry_count": enquiry_stats["total"],
        "pending_enquiries": enquiry_stats["pending"],
        "review_count": review_stats["total"],
        "pending_reviews": review_stats["pending"],
        "approved_review_count": review_stats["approved"],
        "booking_count": booking_stats["total"],
        "pending_bookings": booking_stats["pending"],
        "course_count": Course.objects.count(),
        "monthly_labels": month_labels,
        "monthly_enquiries": month_values,
        "enquiry_status_labels": ["Pending", "Contacted", "Enrolled", "Rejected"],
        "enquiry_status_values": [
            enquiry_stats["pending"], enquiry_stats["contacted"],
            enquiry_stats["enrolled"], enquiry_stats["rejected"],
        ],
        "booking_status_values": [
            booking_stats["pending"], booking_stats["confirmed"],
            booking_stats["cancelled"], booking_stats["completed"],
        ],
    }


def get_or_create_policy() -> AuthorizationPolicy:
    """Return the singleton database AuthorizationPolicy record."""
    policy, _ = AuthorizationPolicy.objects.get_or_create(pk=1)
    return policy


def get_or_create_student_profile(user: User) -> StudentProfile:
    """Ensure every user has an associated StudentProfile record."""
    default_status = "approved"
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults={"authorization_status": default_status},
    )
    return profile


def serialize_policy(policy: AuthorizationPolicy) -> dict:
    """Convert AuthorizationPolicy to JSON-serializable dict."""
    return {
        "require_student_approval": policy.require_student_approval,
        "allow_public_institute_browsing": policy.allow_public_institute_browsing,
        "require_review_approval": policy.require_review_approval,
        "auto_confirm_demo_bookings": policy.auto_confirm_demo_bookings,
        "updated_at": policy.updated_at.isoformat() if policy.updated_at else None,
    }


def serialize_user(user: User) -> dict:
    """Serialize a User with role, authorization status, and granular permissions."""
    if not user or not user.is_authenticated:
        return None
    profile = get_or_create_student_profile(user)
    is_admin = bool(user.is_staff or user.is_superuser)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.get_full_name() or user.username,
        "role": "admin" if is_admin else "student",
        "is_staff": user.is_staff,
        "is_superuser": user.is_superuser,
        "is_active": user.is_active,
        "date_joined": user.date_joined.isoformat() if user.date_joined else None,
        "phone": profile.phone,
        "qualification": profile.qualification,
        "college": profile.college,
        "authorization_status": "approved" if is_admin else profile.authorization_status,
        "permissions": {
            "can_view_institutes": True if is_admin else profile.can_view_institutes,
            "can_compare_institutes": True if is_admin else profile.can_compare_institutes,
            "can_book_demo": True if is_admin else profile.can_book_demo,
            "can_submit_review": True if is_admin else profile.can_submit_review,
        },
        "notes": profile.notes,
        "approved_at": profile.approved_at.isoformat() if profile.approved_at else None,
    }


def serialize_institute(
    inst: Institute,
    *,
    favorite_ids=None,
    include_courses: bool = False,
    include_reviews: bool = False,
) -> dict:
    """Serialize an Institute record for React API consumers."""
    data = {
        "id": inst.id,
        "name": inst.name,
        "email": inst.email,
        "phone": inst.phone,
        "whatsapp_number": inst.whatsapp_number or "",
        "whatsapp_url": inst.get_whatsapp_url(),
        "maps_url": inst.get_maps_url(),
        "website": inst.website or "",
        "address": inst.address,
        "area": inst.area,
        "city": inst.city,
        "state": inst.state,
        "pincode": inst.pincode,
        "established_year": inst.established_year,
        "description": inst.description,
        "courses_offered": inst.courses_offered,
        "courses_list": inst.get_courses_list(),
        "training_mode": inst.training_mode,
        "training_mode_label": inst.get_training_mode_display(),
        "batch_timings": inst.batch_timings,
        "course_duration": inst.course_duration,
        "fee_range": inst.fee_range,
        "placement_assistance": inst.placement_assistance,
        "rating": float(inst.rating or 0),
        "total_reviews": inst.total_reviews,
        "is_active": inst.is_active,
        "is_favorited": inst.id in favorite_ids if favorite_ids is not None else False,
        "created_at": inst.created_at.isoformat() if inst.created_at else None,
    }
    if include_courses:
        data["courses"] = [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "duration": c.duration,
                "fee": float(c.fee) if c.fee is not None else None,
                "syllabus": [line.strip() for line in c.syllabus.splitlines() if line.strip()],
                "is_active": c.is_active,
            }
            for c in inst.course_records.filter(is_active=True)
        ]
    if include_reviews:
        data["reviews"] = [
            {
                "id": r.id,
                "username": r.user.username,
                "full_name": r.user.get_full_name() or r.user.username,
                "rating": r.rating,
                "comment": r.comment,
                "created_at": r.created_at.isoformat(),
            }
            for r in inst.student_reviews.filter(is_approved=True).select_related("user")
        ]
    return data


def build_comparison_matrix(institutes) -> dict:
    """Compute Python-side institute comparison metrics and highlights."""
    items = [serialize_institute(inst, include_courses=True) for inst in institutes]
    if not items:
        return {"institutes": [], "highlights": {}, "shared_courses": []}

    top_rating = max(item["rating"] for item in items)
    earliest_year = min(item["established_year"] for item in items)
    most_courses = max(len(item["courses_list"]) for item in items)

    course_sets = [set(c.casefold() for c in item["courses_list"]) for item in items]
    shared = sorted(set.intersection(*course_sets)) if len(course_sets) > 1 else []

    return {
        "institutes": items,
        "highlights": {
            "top_rating_ids": [item["id"] for item in items if item["rating"] == top_rating and top_rating > 0],
            "most_experienced_ids": [item["id"] for item in items if item["established_year"] == earliest_year],
            "broadest_catalog_ids": [item["id"] for item in items if len(item["courses_list"]) == most_courses],
        },
        "shared_courses": shared,
    }


def recalculate_institute_rating(institute: Institute) -> None:
    """Recalculate average rating and review count from approved reviews."""
    approved = Review.objects.filter(institute=institute, is_approved=True)
    agg = approved.aggregate(avg=Avg("rating"))
    if approved.exists():
        institute.rating = round(float(agg["avg"] or 0), 1)
        institute.total_reviews = approved.count()
        institute.save(update_fields=["rating", "total_reviews"])


def apply_user_authorization(admin_user: User, target_user: User, payload: dict) -> tuple[bool, str]:
    """Update a user's role, active state, approval status, and feature permissions."""
    profile = get_or_create_student_profile(target_user)
    is_self = admin_user.id == target_user.id

    if "role" in payload:
        new_role = payload["role"]
        if new_role not in {"student", "admin"}:
            return False, "Role must be student or admin."
        if is_self and new_role != "admin":
            return False, "You cannot revoke your own administrator role."
        target_user.is_staff = new_role == "admin"
        if new_role == "student" and not is_self:
            target_user.is_superuser = False

    if "is_active" in payload:
        active_val = bool(payload["is_active"])
        if is_self and not active_val:
            return False, "You cannot deactivate your own administrator account."
        target_user.is_active = active_val

    if "authorization_status" in payload:
        status_val = payload["authorization_status"]
        if status_val not in {"pending", "approved", "suspended"}:
            return False, "authorization_status must be pending, approved, or suspended."
        if is_self and status_val != "approved":
            return False, "You cannot suspend your own administrator account."
        profile.authorization_status = status_val
        if status_val == "approved":
            profile.approved_by = admin_user
            profile.approved_at = timezone.now()
            target_user.is_active = True
        elif status_val == "suspended":
            target_user.is_active = False

    permissions = payload.get("permissions") or {}
    for perm_field in (
        "can_view_institutes",
        "can_compare_institutes",
        "can_book_demo",
        "can_submit_review",
    ):
        if perm_field in permissions:
            setattr(profile, perm_field, bool(permissions[perm_field]))
        elif perm_field in payload:
            setattr(profile, perm_field, bool(payload[perm_field]))

    if "notes" in payload:
        profile.notes = str(payload["notes"]).strip()

    target_user.save()
    profile.save()
    return True, "Authorization updated successfully."
