"""
Django management command to load Pune IT training institutes, sample enquiries,
and ensure the default admin user (admin / admin) exists.
Run: python manage.py setup_dummy_data
"""
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from institutes.models import (
    AuthorizationPolicy,
    Course,
    DemoBooking,
    Enquiry,
    Favorite,
    Institute,
    Review,
    StudentProfile,
)


class Command(BaseCommand):
    help = 'Load Pune IT training institutes, sample enquiries, and default admin account'

    def handle(self, *args, **kwargs):
        self.stdout.write('Ensuring admin user (admin / admin) and sample student accounts...')
        User = get_user_model()
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@puneittraining.in', 'first_name': 'Platform', 'last_name': 'Admin', 'is_staff': True, 'is_superuser': True},
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.is_active = True
        admin_user.set_password('admin')
        admin_user.save()
        StudentProfile.objects.get_or_create(
            user=admin_user,
            defaults={'authorization_status': 'approved', 'phone': '+91 20 2553 4400'},
        )
        self.stdout.write('  ✓ Admin user ready (username="admin", password="admin")')

        student_user, _ = User.objects.get_or_create(
            username='student',
            defaults={'email': 'aarav.student@puneittraining.in', 'first_name': 'Aarav', 'last_name': 'Kulkarni'},
        )
        student_user.is_staff = False
        student_user.is_superuser = False
        student_user.is_active = True
        student_user.set_password('student123')
        student_user.save()
        StudentProfile.objects.update_or_create(
            user=student_user,
            defaults={
                'phone': '+91 98234 55110',
                'qualification': 'B.E Computer Engineering',
                'college': 'PICT Pune',
                'authorization_status': 'approved',
                'approved_by': admin_user,
                'approved_at': timezone.now(),
            },
        )

        pending_student, _ = User.objects.get_or_create(
            username='rahul_new',
            defaults={'email': 'rahul.joshi@gmail.com', 'first_name': 'Rahul', 'last_name': 'Joshi'},
        )
        pending_student.is_staff = False
        pending_student.is_superuser = False
        pending_student.is_active = True
        pending_student.set_password('student123')
        pending_student.save()
        StudentProfile.objects.update_or_create(
            user=pending_student,
            defaults={
                'phone': '+91 98811 22334',
                'qualification': 'MCA',
                'college': 'MIT-WPU Pune',
                'authorization_status': 'pending',
                'notes': 'Awaiting admin verification',
            },
        )

        AuthorizationPolicy.objects.get_or_create(pk=1)

        self.stdout.write('Clearing existing institute, course, booking, review, and enquiry data...')
        DemoBooking.objects.all().delete()
        Favorite.objects.all().delete()
        Review.objects.all().delete()
        Course.objects.all().delete()
        Enquiry.objects.all().delete()
        Institute.objects.all().delete()

        self.stdout.write('Creating Pune IT training institutes...')
        institutes_data = [
            {
                "name": "SEED Infotech Ltd.",
                "email": "admissions@seedinfotech.com",
                "phone": "+91 20 2544 1122",
                "whatsapp_number": "+91 98220 11223",
                "website": "https://www.seedinfotech.com",
                "address": "Panchsheel Building, 42/16, Karve Road, Near Nal Stop, Erandwane",
                "area": "Karve Road / Erandwane",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411004",
                "established_year": 1994,
                "description": (
                    "One of Pune's pioneering IT training and staffing institutes with 30+ years of legacy. "
                    "Known for industry-aligned Software Testing, Java Full Stack, Python, and Corporate Training "
                    "programs with dedicated campus placement drives across Pune IT parks."
                ),
                "courses_offered": "Java Full Stack, Software Testing, Python Programming, Selenium Automation, AWS Cloud, SQL & PL/SQL",
                "training_mode": "hybrid",
                "batch_timings": "Morning, Afternoon & Weekend Batches",
                "course_duration": "3 - 6 Months",
                "fee_range": "₹28,000 - ₹52,000",
                "placement_assistance": True,
                "rating": 4.7,
                "total_reviews": 845,
                "is_active": True,
            },
            {
                "name": "SevenMentor Training Institute",
                "email": "enquiry@sevenmentor.com",
                "phone": "+91 20 7117 3125",
                "whatsapp_number": "+91 98230 71173",
                "website": "https://www.sevenmentor.com",
                "address": "21 & 25/A Wing, Shreenath Plaza, 1st Floor, Dnyaneshwar Paduka Chowk, FC Road",
                "area": "Shivajinagar",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411005",
                "established_year": 2012,
                "description": (
                    "Centrally located on FC Road, Shivajinagar, SevenMentor offers practical training in "
                    "Full Stack Development, Data Science, Cloud & DevOps, Networking (CCNA/CCNP), and SAP "
                    "with live projects, mock interviews, and flexible classroom + online batches."
                ),
                "courses_offered": "Python Full Stack, Java Full Stack, Data Science, AWS & DevOps, CCNA Networking, Angular & React",
                "training_mode": "hybrid",
                "batch_timings": "Weekday, Evening & Weekend Batches",
                "course_duration": "3 - 5 Months",
                "fee_range": "₹25,000 - ₹48,000",
                "placement_assistance": True,
                "rating": 4.8,
                "total_reviews": 1120,
                "is_active": True,
            },
            {
                "name": "Ethans Tech",
                "email": "contact@ethans.co.in",
                "phone": "+91 86985 85003",
                "whatsapp_number": "+91 86985 85003",
                "website": "https://www.ethans.co.in",
                "address": "2nd Floor, Bhumkar Chowk, Near Mumbai-Bangalore Highway, Wakad",
                "area": "Wakad",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411057",
                "established_year": 2014,
                "description": (
                    "Popular among Hinjewadi and Wakad IT professionals and freshers for hands-on training in "
                    "Python, AWS, Azure, DevOps, Data Science, and Snowflake. Weekend-friendly schedules taught "
                    "by working software engineers from Pune IT companies."
                ),
                "courses_offered": "Python Programming, AWS Cloud, DevOps, Data Science, Machine Learning, Azure, Snowflake",
                "training_mode": "hybrid",
                "batch_timings": "Morning & Weekend Batches (Sat-Sun)",
                "course_duration": "2.5 - 5 Months",
                "fee_range": "₹22,000 - ₹42,000",
                "placement_assistance": True,
                "rating": 4.8,
                "total_reviews": 690,
                "is_active": True,
            },
            {
                "name": "Technogeeks Training Institute",
                "email": "hello@technogeekscs.com",
                "phone": "+91 86009 98107",
                "whatsapp_number": "+91 86009 98107",
                "website": "https://technogeekscs.com",
                "address": "3rd Floor, Plot No 7, Common Wealth Society, Opposite Aundh Telephone Exchange, ITI Road",
                "area": "Aundh",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411007",
                "established_year": 2015,
                "description": (
                    "Specialized career-oriented training center in Aundh focusing on Data Science, Data Analytics, "
                    "Big Data Hadoop/Spark, Python, AWS, and Full Stack Web Development with real-time case studies "
                    "and dedicated resume & interview prep."
                ),
                "courses_offered": "Data Science, Data Analytics, Power BI & Tableau, Python, Big Data Spark, AWS Cloud, Full Stack Web",
                "training_mode": "hybrid",
                "batch_timings": "Weekday & Weekend Batches",
                "course_duration": "3 - 6 Months",
                "fee_range": "₹24,000 - ₹45,000",
                "placement_assistance": True,
                "rating": 4.7,
                "total_reviews": 530,
                "is_active": True,
            },
            {
                "name": "Cyber Success",
                "email": "info@cybersuccess.biz",
                "phone": "+91 91686 65643",
                "whatsapp_number": "+91 91686 65643",
                "website": "https://www.cybersuccess.biz",
                "address": "3rd Floor, Asmani Plaza, Opposite Cafe Goodluck, Deccan Gymkhana",
                "area": "Deccan Gymkhana",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411004",
                "established_year": 2017,
                "description": (
                    "Located in the heart of Deccan Gymkhana, Cyber Success mentors students from scratch in "
                    "Java Full Stack, Software Testing, Python, and MERN Stack. Strong focus on coding logic, "
                    "aptitude, technical mocks, and unlimited placement calls."
                ),
                "courses_offered": "Java Full Stack, Software Testing, Selenium & API Testing, Python Django, MERN Stack, UI/UX Design",
                "training_mode": "offline",
                "batch_timings": "Full-Day & Regular Classroom Batches",
                "course_duration": "4 - 6 Months",
                "fee_range": "₹28,000 - ₹46,000",
                "placement_assistance": True,
                "rating": 4.8,
                "total_reviews": 615,
                "is_active": True,
            },
            {
                "name": "Sunbeam Institute of Information Technology",
                "email": "siit@sunbeaminfo.com",
                "phone": "+91 20 2293 0000",
                "whatsapp_number": "+91 98220 34567",
                "website": "https://www.sunbeaminfo.com",
                "address": "Rajiv Gandhi Infotech Park, Phase 2, Hinjewadi",
                "area": "Hinjewadi",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411057",
                "established_year": 1998,
                "description": (
                    "Renowned C-DAC authorized training centre in Hinjewadi Phase 2. Ideal for engineering and "
                    "MCA graduates preparing for Pre-CAT, PG-DAC, PG-DMC, Embedded Systems, Core Java, Python, "
                    "and intensive software engineering bootcamps."
                ),
                "courses_offered": "C-DAC PG-DAC Prep, Core & Advanced Java, Python, Data Structures & Algorithms, Embedded Systems, Linux",
                "training_mode": "offline",
                "batch_timings": "Full-Time & Morning Modular Batches",
                "course_duration": "2 - 6 Months",
                "fee_range": "₹18,000 - ₹90,000",
                "placement_assistance": True,
                "rating": 4.9,
                "total_reviews": 980,
                "is_active": True,
            },
            {
                "name": "ITVedant Education",
                "email": "pune@itvedant.com",
                "phone": "+91 92050 04404",
                "whatsapp_number": "+91 92050 04404",
                "website": "https://www.itvedant.com",
                "address": "3rd Floor, Sai Empire, Above ICICI Bank, FC Road, Shivajinagar",
                "area": "Shivajinagar",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411004",
                "established_year": 2012,
                "description": (
                    "Job-oriented IT training academy on FC Road specializing in Data Science & Analytics with AI, "
                    "Full Stack Web Development, and Java/Python engineering tracks. Features 80% practical labs, "
                    "IBM/NSDC aligned certificates, and career coaching."
                ),
                "courses_offered": "Data Science & AI, Data Analytics, Full Stack Web Development, Java Full Stack, Python & Django, AWS Cloud",
                "training_mode": "hybrid",
                "batch_timings": "Morning, Afternoon & Weekend Batches",
                "course_duration": "4 - 6 Months",
                "fee_range": "₹35,000 - ₹65,000",
                "placement_assistance": True,
                "rating": 4.6,
                "total_reviews": 475,
                "is_active": True,
            },
            {
                "name": "3RI Technologies",
                "email": "info@3ritechnologies.com",
                "phone": "+91 74100 73340",
                "whatsapp_number": "+91 74100 73340",
                "website": "https://www.3ritechnologies.com",
                "address": "405, 4th Floor, Rainbow Plaza, Shivar Chowk, Pimple Saudagar",
                "area": "Pimple Saudagar",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411027",
                "established_year": 2015,
                "description": (
                    "Leading PCMC & Pune IT training center in Pimple Saudagar offering small-batch mentoring in "
                    "Full Stack Python, Java, React, Angular, Data Science, Power BI, and DevOps with live "
                    "capstone projects and placement drives."
                ),
                "courses_offered": "Full Stack Python, Java Full Stack, React & Angular, Data Science, Power BI, DevOps & AWS",
                "training_mode": "hybrid",
                "batch_timings": "Weekday & Weekend Batches",
                "course_duration": "3 - 5 Months",
                "fee_range": "₹22,000 - ₹44,000",
                "placement_assistance": True,
                "rating": 4.6,
                "total_reviews": 410,
                "is_active": True,
            },
            {
                "name": "QSpiders & JSpiders Hadapsar",
                "email": "hadapsar@qspiders.com",
                "phone": "+91 89519 65890",
                "whatsapp_number": "+91 89519 65890",
                "website": "https://www.qspiders.com",
                "address": "2nd Floor, Amanora / Magarpatta Road, Near Noble Hospital, Hadapsar",
                "area": "Hadapsar",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411028",
                "established_year": 2003,
                "description": (
                    "Dedicated Software Testing and Java/Python placement hub serving East Pune (Hadapsar, "
                    "Magarpatta, Kharadi). Intensive daily practice sessions in Manual Testing, Selenium, "
                    "Core Java, SQL, and Web Technologies with daily campus drives."
                ),
                "courses_offered": "Manual Testing, Selenium Automation, Core Java & J2EE, Python, SQL & Database, Web Technologies",
                "training_mode": "offline",
                "batch_timings": "Morning & Afternoon Regular Batches",
                "course_duration": "4 - 5 Months",
                "fee_range": "₹26,000 - ₹40,000",
                "placement_assistance": True,
                "rating": 4.7,
                "total_reviews": 760,
                "is_active": True,
            },
            {
                "name": "Profound Edutech",
                "email": "info@profoundedutech.com",
                "phone": "+91 89830 12055",
                "whatsapp_number": "+91 89830 12055",
                "website": "https://www.profoundedutech.com",
                "address": "2nd Floor, Karve Statue Chowk, Paud Road, Kothrud",
                "area": "Kothrud",
                "city": "Pune",
                "state": "Maharashtra",
                "pincode": "411038",
                "established_year": 2012,
                "description": (
                    "Trusted IT finishing school in Kothrud focused on fresh graduates (BE/BTech/MCA/BCA/BCS). "
                    "Offers Java Full Stack, .NET Core, Python, and Software Testing combined with aptitude "
                    "training, GD/PI workshops, and Pune campus placement support."
                ),
                "courses_offered": "Java Full Stack, Python & Django, .NET Full Stack, Software Testing, Angular, SQL Server",
                "training_mode": "hybrid",
                "batch_timings": "Morning & Evening Batches",
                "course_duration": "4 - 6 Months",
                "fee_range": "₹24,000 - ₹42,000",
                "placement_assistance": True,
                "rating": 4.5,
                "total_reviews": 390,
                "is_active": True,
            },
        ]

        created = []
        for data in institutes_data:
            inst = Institute.objects.create(**data)
            created.append(inst)
            self.stdout.write(f'  ✓ Created: {inst.name} ({inst.area}, Pune)')

        self.stdout.write('Creating sample Pune student enquiries...')
        enquiries_data = [
            {
                "name": "Aarav Kulkarni",
                "email": "aarav.kulkarni@gmail.com",
                "phone": "+91 98234 55110",
                "qualification": "B.E Computer Engineering",
                "college": "PICT Pune",
                "course": "python",
                "preferred_training_mode": "hybrid",
                "message": "Looking for a weekend Python Full Stack batch near Shivajinagar or FC Road. Please share fees and upcoming batch dates.",
                "institute": created[1],
                "status": "pending",
            },
            {
                "name": "Sneha Deshmukh",
                "email": "sneha.deshmukh@gmail.com",
                "phone": "+91 97654 22109",
                "qualification": "MCA",
                "college": "MIT-WPU Pune",
                "course": "testing",
                "preferred_training_mode": "offline",
                "message": "Interested in Manual + Selenium Automation testing with placement drives in Deccan or Kothrud.",
                "institute": created[4],
                "status": "contacted",
            },
            {
                "name": "Rohan Patil",
                "email": "rohan.patil@gmail.com",
                "phone": "+91 98901 33445",
                "qualification": "B.Tech IT",
                "college": "PCCOE Pune",
                "course": "cloud",
                "preferred_training_mode": "hybrid",
                "message": "Working near Hinjewadi Phase 1. Want to join AWS & DevOps weekend batch in Wakad.",
                "institute": created[2],
                "status": "pending",
            },
        ]

        for data in enquiries_data:
            enq = Enquiry.objects.create(**data)
            self.stdout.write(f'  ✓ Created enquiry: {enq.name}')

        self.stdout.write('Creating structured Course catalogue records...')
        for inst in created:
            for idx, course_name in enumerate(inst.get_courses_list()[:3]):
                Course.objects.get_or_create(
                    institute=inst,
                    name=course_name,
                    defaults={
                        'description': f'Hands-on {course_name} program at {inst.name} ({inst.area}, Pune) with live projects and interview preparation.',
                        'duration': inst.course_duration,
                        'fee': 28000 + (idx * 6500),
                        'syllabus': f'Fundamentals & Core Concepts\nHands-on Labs & Mini Projects\nReal-world Capstone Project\nMock Interviews & Resume Prep',
                        'is_active': True,
                    },
                )

        self.stdout.write('Creating sample favourites, demo bookings, and reviews...')
        Favorite.objects.get_or_create(user=student_user, institute=created[1])
        Favorite.objects.get_or_create(user=student_user, institute=created[4])

        DemoBooking.objects.create(
            user=student_user,
            institute=created[1],
            course='Python Full Stack',
            preferred_date=date.today() + timedelta(days=3),
            preferred_time='11:30 AM - 12:30 PM',
            training_mode='hybrid',
            message='Interested in FC Road weekend batch and Django backend projects.',
            status='confirmed',
            admin_remark='Seat reserved in Weekend Batch B2.',
        )
        DemoBooking.objects.create(
            user=student_user,
            institute=created[2],
            course='AWS Cloud & DevOps',
            preferred_date=date.today() + timedelta(days=5),
            preferred_time='4:00 PM - 5:00 PM',
            training_mode='offline',
            message='Would like to attend a free live demo class in Wakad.',
            status='pending',
        )

        Review.objects.create(
            user=student_user,
            institute=created[1],
            rating=5,
            comment='Great practical Django and React sessions on FC Road with supportive mentors.',
            is_approved=True,
        )
        Review.objects.create(
            user=pending_student,
            institute=created[4],
            rating=4,
            comment='Strong placement mock interviews and coding drills.',
            is_approved=False,
        )

        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Done! Created {Institute.objects.count()} Pune institutes, '
            f'{Course.objects.count()} courses, {DemoBooking.objects.count()} demo bookings, '
            f'{Enquiry.objects.count()} enquiries, admin (admin / admin), and student (student / student123).'
        ))
