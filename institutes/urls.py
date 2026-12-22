from django.urls import path
from . import api_views, views

app_name = "institutes"

urlpatterns = [
    # Authentication & Session APIs
    path("api/auth/csrf/", api_views.api_csrf, name="api-csrf"),
    path("api/auth/me/", api_views.api_me, name="api-me"),
    path("api/auth/register/", api_views.api_register, name="api-register"),
    path("api/auth/login/", api_views.api_login, name="api-login"),
    path("api/auth/logout/", api_views.api_logout, name="api-logout"),

    # Public & Student Discovery / Comparison / Demo Booking APIs
    path("api/overview/", api_views.api_overview, name="api-overview"),
    path("api/institutes/", api_views.api_institutes, name="api-institutes"),
    path("api/institutes/<int:pk>/", api_views.api_institute_detail, name="api-institute-detail"),
    path("api/institutes/<int:pk>/favorite/", api_views.api_toggle_favorite, name="api-toggle-favorite"),
    path("api/institutes/<int:pk>/demo-bookings/", api_views.api_book_demo, name="api-book-demo"),
    path("api/institutes/<int:pk>/reviews/", api_views.api_submit_review, name="api-submit-review"),
    path("api/recommendations/", api_views.api_recommendations, name="api-recommendations"),
    path("api/compare/", api_views.api_compare, name="api-compare"),
    path("api/enquiries/", api_views.api_create_enquiry, name="api-enquiries"),
    path("api/student/dashboard/", api_views.api_student_dashboard, name="api-student-dashboard"),
    path("api/student/bookings/<int:pk>/cancel/", api_views.api_student_cancel_booking, name="api-student-cancel-booking"),

    # Admin Authorization & Platform Management APIs
    path("api/admin/dashboard/", api_views.api_admin_dashboard, name="api-admin-dashboard"),
    path("api/admin/policy/", api_views.api_admin_policy, name="api-admin-policy"),
    path("api/admin/users/", api_views.api_admin_users, name="api-admin-users"),
    path("api/admin/users/<int:pk>/authorize/", api_views.api_admin_authorize_user, name="api-admin-authorize-user"),
    path("api/admin/users/<int:pk>/", api_views.api_admin_delete_user, name="api-admin-delete-user"),
    path("api/admin/institutes/", api_views.api_admin_institutes, name="api-admin-institutes"),
    path("api/admin/institutes/<int:pk>/", api_views.api_admin_institute_detail, name="api-admin-institute-detail"),
    path("api/admin/courses/", api_views.api_admin_courses, name="api-admin-courses"),
    path("api/admin/courses/<int:pk>/", api_views.api_admin_delete_course, name="api-admin-delete-course"),
    path("api/admin/bookings/", api_views.api_admin_bookings, name="api-admin-bookings"),
    path("api/admin/bookings/<int:pk>/status/", api_views.api_admin_update_booking, name="api-admin-update-booking"),
    path("api/admin/enquiries/", api_views.api_admin_enquiries, name="api-admin-enquiries"),
    path("api/admin/enquiries/<int:pk>/status/", api_views.api_admin_update_enquiry, name="api-admin-update-enquiry"),
    path("api/admin/reviews/", api_views.api_admin_reviews, name="api-admin-reviews"),
    path("api/admin/reviews/<int:pk>/moderate/", api_views.api_admin_moderate_review, name="api-admin-moderate-review"),
    path("api/admin/reports/enquiries.csv", api_views.api_admin_export_enquiries_csv, name="api-admin-export-enquiries"),

    # Legacy server-rendered routes preserved under /legacy/
    path("legacy/", views.home, name="home"),
    path("legacy/institutes/", views.InstituteListView.as_view(), name="institutes"),
    path("legacy/institutes/<int:pk>/", views.InstituteDetailView.as_view(), name="institute-detail"),
    path("legacy/enquiry/", views.enquiry_view, name="enquiry"),
    path("legacy/enquiry/success/", views.enquiry_success, name="enquiry-success"),
    path("legacy/accounts/register/", views.register_view, name="register"),
    path("legacy/accounts/login/", views.login_view, name="login"),
    path("legacy/accounts/logout/", views.logout_view, name="logout"),
    path("legacy/student/dashboard/", views.student_dashboard, name="student-dashboard"),
    path("legacy/manage/dashboard/", views.admin_dashboard, name="admin-dashboard"),
]
