from django import forms
from .models import Institute, Enquiry


class InstituteForm(forms.ModelForm):
    """Form for adding new institutes"""

    class Meta:
        model = Institute
        fields = [
            'name', 'logo', 'email', 'phone', 'whatsapp_number', 'website',
            'address', 'area', 'city', 'state', 'pincode',
            'established_year', 'description',
            'courses_offered', 'training_mode', 'batch_timings',
            'course_duration', 'fee_range', 'placement_assistance',
            'rating', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter institute name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter email address'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+91 98XXXXXXXX'
            }),
            'whatsapp_number': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+91 98XXXXXXXX (optional)'
            }),
            'website': forms.URLInput(attrs={
                'class': 'form-input',
                'placeholder': 'https://example.in'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Building, Street, Landmark',
                'rows': 3
            }),
            'area': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., Shivajinagar, Wakad, Deccan, Kothrud'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Pune'
            }),
            'state': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Maharashtra'
            }),
            'pincode': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '411004'
            }),
            'established_year': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter established year',
                'min': 1950,
                'max': 2030
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Describe the institute, trainers, labs, and placement support',
                'rows': 4
            }),
            'courses_offered': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Python Full Stack, Java, Data Science, Software Testing',
                'rows': 3
            }),
            'training_mode': forms.Select(attrs={
                'class': 'form-select'
            }),
            'batch_timings': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., Morning, Evening & Weekend Batches'
            }),
            'course_duration': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., 3 - 6 Months'
            }),
            'fee_range': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., ₹25,000 - ₹45,000'
            }),
            'placement_assistance': forms.CheckboxInput(attrs={
                'class': 'form-checkbox'
            }),
            'rating': forms.NumberInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter rating (0-5)',
                'min': 0,
                'max': 5,
                'step': 0.1
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-checkbox'
            }),
        }


class EnquiryForm(forms.ModelForm):
    """Form for user enquiries"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['institute'].queryset = Institute.objects.filter(is_active=True).order_by('name')
        self.fields['institute'].empty_label = "Not sure yet — suggest best Pune institutes"

    class Meta:
        model = Enquiry
        fields = [
            'name', 'email', 'phone',
            'qualification', 'college',
            'course', 'preferred_training_mode',
            'message', 'institute'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter your full name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'you@example.com'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+91 98XXXXXXXX'
            }),
            'qualification': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., B.E / B.Tech, BCA, MCA, B.Sc CS'
            }),
            'college': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'E.g., SPPU / COEP / PICT / MIT Pune'
            }),
            'course': forms.Select(attrs={
                'class': 'form-select'
            }),
            'preferred_training_mode': forms.Select(attrs={
                'class': 'form-select'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Ask about fees, upcoming Pune batch dates, demo classes, or placement support...',
                'rows': 4
            }),
            'institute': forms.Select(attrs={
                'class': 'form-select'
            }),
        }


class QuickEnquiryForm(forms.ModelForm):
    """Streamlined enquiry form shown directly on an institute's detail page."""

    class Meta:
        model = Enquiry
        fields = ['name', 'phone', 'email', 'course', 'preferred_training_mode', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Your full name'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Mobile / WhatsApp number'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'Email address'
            }),
            'course': forms.Select(attrs={
                'class': 'form-select'
            }),
            'preferred_training_mode': forms.Select(attrs={
                'class': 'form-select'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Ask for fees, syllabus, next batch date, or free demo session...',
                'rows': 3
            }),
        }


class DemoBookingForm(forms.ModelForm):
    class Meta:
        from .models import DemoBooking
        model = DemoBooking
        fields = ['course', 'preferred_date', 'preferred_time', 'message']
        widgets = {
            'course': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Python Full Stack'}),
            'preferred_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'preferred_time': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 11:00 AM'}),
            'message': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
        }
