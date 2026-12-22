from django.contrib import admin
from .models import Institute, Enquiry, Course, Favorite, Review, DemoBooking, StudentProfile, AuthorizationPolicy


admin.site.site_header = "Pune IT Training Admin"
admin.site.site_title = "Best IT Training Pune"
admin.site.index_title = "Manage Pune Institutes & Student Enquiries"


@admin.register(Institute)
class InstituteAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'area', 'city', 'rating', 'training_mode',
        'placement_assistance', 'is_active', 'created_at'
    ]
    list_filter = ['is_active', 'training_mode', 'placement_assistance', 'area', 'city']
    search_fields = ['name', 'area', 'city', 'address', 'courses_offered']
    list_editable = ['is_active']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'logo', 'email', 'phone', 'whatsapp_number', 'website')
        }),
        ('Pune Location & Address', {
            'fields': ('address', 'area', 'city', 'state', 'pincode')
        }),
        ('Institute & Course Details', {
            'fields': (
                'established_year', 'description', 'courses_offered',
                'training_mode', 'batch_timings', 'course_duration',
                'fee_range', 'placement_assistance'
            )
        }),
        ('Rating & Stats', {
            'fields': ('rating', 'total_reviews')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'course', 'institute', 'status', 'created_at']
    list_filter = ['status', 'course', 'preferred_training_mode', 'institute']
    search_fields = ['name', 'email', 'phone', 'college']
    list_editable = ['status']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Education Details', {
            'fields': ('qualification', 'college')
        }),
        ('Course Information', {
            'fields': ('course', 'preferred_training_mode', 'institute')
        }),
        ('Additional Information', {
            'fields': ('message',)
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['name', 'institute', 'duration', 'fee', 'is_active']
    list_filter = ['is_active', 'institute']
    search_fields = ['name', 'institute__name']

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'institute', 'created_at']
    search_fields = ['user__username', 'institute__name']

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'institute', 'rating', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'rating']
    list_editable = ['is_approved']

@admin.register(DemoBooking)
class DemoBookingAdmin(admin.ModelAdmin):
    list_display = ['user', 'institute', 'course', 'preferred_date', 'training_mode', 'status']
    list_filter = ['status', 'training_mode', 'preferred_date']
    list_editable = ['status']


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'phone', 'authorization_status',
        'can_view_institutes', 'can_compare_institutes', 'can_book_demo', 'can_submit_review'
    ]
    list_filter = ['authorization_status', 'can_view_institutes', 'can_compare_institutes', 'can_book_demo']
    search_fields = ['user__username', 'user__email', 'phone', 'college']
    list_editable = ['authorization_status', 'can_book_demo', 'can_compare_institutes']


@admin.register(AuthorizationPolicy)
class AuthorizationPolicyAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'require_student_approval', 'allow_public_institute_browsing',
        'require_review_approval', 'auto_confirm_demo_bookings', 'updated_at'
    ]
