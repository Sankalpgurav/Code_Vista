from django.db import models
from django.utils import timezone
from urllib.parse import quote_plus
import re


class Institute(models.Model):
    """Model for IT Training Institutes"""

    name = models.CharField(max_length=200, verbose_name="Institute Name")
    logo = models.ImageField(upload_to='institute_logos/', blank=True, null=True, verbose_name="Logo")

    # Contact Information
    email = models.EmailField(verbose_name="Email Address")
    phone = models.CharField(max_length=20, verbose_name="Phone Number")
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="WhatsApp Number")
    website = models.URLField(blank=True, null=True, verbose_name="Website")

    # Address
    address = models.TextField(verbose_name="Full Address")
    area = models.CharField(max_length=100, default='Shivajinagar', verbose_name="Area / Locality")
    city = models.CharField(max_length=100, default='Pune', verbose_name="City")
    state = models.CharField(max_length=100, default='Maharashtra', verbose_name="State")
    pincode = models.CharField(max_length=10, verbose_name="Pincode")

    # Institute Details
    established_year = models.PositiveIntegerField(verbose_name="Established Year")
    description = models.TextField(verbose_name="Description")

    # Training Details
    courses_offered = models.TextField(verbose_name="Courses Offered", help_text="Comma separated list of courses")
    training_mode = models.CharField(
        max_length=20,
        choices=[
            ('online', 'Online'),
            ('offline', 'Offline'),
            ('hybrid', 'Hybrid'),
        ],
        default='offline',
        verbose_name="Training Mode"
    )
    batch_timings = models.CharField(
        max_length=150,
        default='Weekday & Weekend Batches',
        blank=True,
        verbose_name="Batch Timings"
    )
    course_duration = models.CharField(
        max_length=100,
        default='3 - 6 Months',
        blank=True,
        verbose_name="Course Duration"
    )
    fee_range = models.CharField(
        max_length=100,
        default='Contact for Fee Details',
        blank=True,
        verbose_name="Approx. Fee Range"
    )
    placement_assistance = models.BooleanField(default=True, verbose_name="Placement Assistance")

    # Rating & Reviews
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=0.0,
        verbose_name="Rating"
    )
    total_reviews = models.PositiveIntegerField(default=0, verbose_name="Total Reviews")

    # Status
    is_active = models.BooleanField(default=True, verbose_name="Is Active")

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Institute"
        verbose_name_plural = "Institutes"

    def __str__(self):
        return f"{self.name} ({self.area}, {self.city})"

    def get_courses_list(self):
        """Return courses as a list"""
        if self.courses_offered:
            return [course.strip() for course in self.courses_offered.split(',') if course.strip()]
        return []

    def get_whatsapp_url(self):
        """Return a WhatsApp chat URL using whatsapp_number or phone."""
        raw = self.whatsapp_number or self.phone or ''
        digits = re.sub(r'\D', '', raw)
        if not digits:
            return ''
        if len(digits) == 10:
            digits = f"91{digits}"
        msg = quote_plus(f"Hello {self.name}, I would like to enquire about your IT courses in Pune.")
        return f"https://wa.me/{digits}?text={msg}"

    def get_maps_url(self):
        """Return a Google Maps search URL for this institute's address."""
        query = quote_plus(f"{self.name}, {self.address}, {self.area}, {self.city}, {self.state} {self.pincode}")
        return f"https://www.google.com/maps/search/?api=1&query={query}"


class Enquiry(models.Model):
    """Model for User Enquiries"""

    COURSE_CHOICES = [
        ('python', 'Python Programming'),
        ('java', 'Java Full Stack'),
        ('webdev', 'Web Development / MERN Stack'),
        ('fullstack', 'Full Stack Development'),
        ('datascience', 'Data Science'),
        ('dataanalytics', 'Data Analytics & Power BI'),
        ('machinelearning', 'Machine Learning & AI'),
        ('cloud', 'Cloud Computing (AWS / Azure)'),
        ('devops', 'DevOps & Kubernetes'),
        ('cybersecurity', 'Cyber Security'),
        ('mobile', 'Mobile App Development'),
        ('testing', 'Software Testing (Manual & Automation)'),
        ('database', 'Database Management & SQL'),
        ('uiux', 'UI/UX Design'),
        ('other', 'Other'),
    ]

    # Optional account owner; guest enquiries remain supported.
    user = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="training_enquiries")

    # Personal Information
    name = models.CharField(max_length=100, verbose_name="Full Name")
    email = models.EmailField(verbose_name="Email Address")
    phone = models.CharField(max_length=20, verbose_name="Phone Number")

    # Education Details
    qualification = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name="Educational Qualification"
    )
    college = models.CharField(max_length=200, blank=True, null=True, verbose_name="College/University")

    # Course Information
    course = models.CharField(
        max_length=50,
        choices=COURSE_CHOICES,
        verbose_name="Interested Course"
    )
    preferred_training_mode = models.CharField(
        max_length=20,
        choices=[
            ('online', 'Online'),
            ('offline', 'Offline'),
            ('hybrid', 'Hybrid'),
        ],
        default='offline',
        verbose_name="Preferred Training Mode"
    )

    # Additional Information
    message = models.TextField(
        blank=True,
        null=True,
        verbose_name="Additional Message"
    )
    institute = models.ForeignKey(
        Institute,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='enquiries',
        verbose_name="Preferred Institute"
    )

    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('contacted', 'Contacted'),
            ('enrolled', 'Enrolled'),
            ('rejected', 'Rejected'),
        ],
        default='pending',
        verbose_name="Status"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Enquiry"
        verbose_name_plural = "Enquiries"

    def __str__(self):
        return f"{self.name} - {self.get_course_display()}"


class Course(models.Model):
    """Courses managed by administrators and shown to students."""
    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name='course_records')
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=80, blank=True)
    fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    syllabus = models.TextField(blank=True, help_text='One topic per line')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('institute', 'name')

    def __str__(self):
        return f'{self.name} - {self.institute.name}'


class Favorite(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='institute_favorites')
    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'institute')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.institute.name}'


class Review(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='institute_reviews')
    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name='student_reviews')
    rating = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('user', 'institute')

    def __str__(self):
        return f'{self.user.username} review for {self.institute.name}'


class DemoBooking(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('confirmed', 'Confirmed'), ('cancelled', 'Cancelled'), ('completed', 'Completed')]
    TRAINING_MODE_CHOICES = [('offline', 'Offline (Classroom)'), ('online', 'Online (Live)'), ('hybrid', 'Hybrid')]
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='demo_bookings')
    institute = models.ForeignKey(Institute, on_delete=models.CASCADE, related_name='demo_bookings')
    course = models.CharField(max_length=160)
    preferred_date = models.DateField()
    preferred_time = models.CharField(max_length=40, blank=True)
    training_mode = models.CharField(max_length=20, choices=TRAINING_MODE_CHOICES, default='offline')
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_remark = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.institute.name} - {self.course}'


class StudentProfile(models.Model):
    """Stores student registration metadata and admin-controlled authorization flags."""
    AUTH_STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('suspended', 'Suspended'),
    ]

    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='student_profile')
    phone = models.CharField(max_length=20, blank=True)
    qualification = models.CharField(max_length=120, blank=True)
    college = models.CharField(max_length=200, blank=True)
    authorization_status = models.CharField(max_length=20, choices=AUTH_STATUS_CHOICES, default='approved')
    can_view_institutes = models.BooleanField(default=True)
    can_compare_institutes = models.BooleanField(default=True)
    can_book_demo = models.BooleanField(default=True)
    can_submit_review = models.BooleanField(default=True)
    approved_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='authorized_students',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} ({self.authorization_status})'

    def mark_approved(self, admin_user=None):
        self.authorization_status = 'approved'
        self.approved_by = admin_user
        self.approved_at = timezone.now()


class AuthorizationPolicy(models.Model):
    """Singleton database settings controlled by Admin to govern platform authorization."""
    require_student_approval = models.BooleanField(
        default=False,
        help_text='When enabled, newly registered students wait for administrator approval before signing in.',
    )
    allow_public_institute_browsing = models.BooleanField(
        default=True,
        help_text='When disabled, users must be signed in and authorized to browse or compare institutes.',
    )
    require_review_approval = models.BooleanField(
        default=True,
        help_text='When enabled, student reviews must be approved by an administrator before appearing publicly.',
    )
    auto_confirm_demo_bookings = models.BooleanField(
        default=False,
        help_text='When enabled, new demo class bookings are confirmed automatically instead of pending admin review.',
    )
    updated_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='policy_updates',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Authorization Policy'
        verbose_name_plural = 'Authorization Policies'

    def __str__(self):
        return 'Platform Authorization Policy'
