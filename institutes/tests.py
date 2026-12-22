from datetime import date, timedelta
import json

from django.contrib.auth.models import User
from django.test import Client, TestCase

from .models import AuthorizationPolicy, Course, DemoBooking, Enquiry, Institute, Review, StudentProfile


class PlatformWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username="admin_test",
            email="admin@test.in",
            password="Password@123",
            is_staff=True,
            is_superuser=True,
        )
        StudentProfile.objects.create(user=self.admin, authorization_status="approved")

        self.inst1 = Institute.objects.create(
            name="Alpha Python Academy",
            email="alpha@pune.in",
            phone="+91 98220 00001",
            address="FC Road",
            area="Shivajinagar",
            city="Pune",
            state="Maharashtra",
            pincode="411004",
            established_year=2015,
            description="Python and Django specialists",
            courses_offered="Python Full Stack, Django, React",
            training_mode="hybrid",
            fee_range="₹25,000 - ₹40,000",
            placement_assistance=True,
            rating=4.8,
            total_reviews=120,
            is_active=True,
        )
        self.inst2 = Institute.objects.create(
            name="Beta Cloud Labs",
            email="beta@pune.in",
            phone="+91 98220 00002",
            address="Wakad",
            area="Wakad",
            city="Pune",
            state="Maharashtra",
            pincode="411057",
            established_year=2018,
            description="AWS, DevOps, and Python training",
            courses_offered="AWS Cloud, DevOps, Python Full Stack",
            training_mode="offline",
            fee_range="₹30,000 - ₹45,000",
            placement_assistance=True,
            rating=4.6,
            total_reviews=80,
            is_active=True,
        )
        AuthorizationPolicy.objects.create(pk=1, require_student_approval=False, allow_public_institute_browsing=True)

    def _post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type="application/json")

    def test_student_registration_approval_and_authorization_controls(self):
        # Enable strict admin approval policy
        policy = AuthorizationPolicy.objects.get(pk=1)
        policy.require_student_approval = True
        policy.save()

        # Student registers -> enters pending state
        res = self._post_json(
            "/api/auth/register/",
            {
                "username": "neha_pune",
                "full_name": "Neha Patil",
                "email": "neha@pune.in",
                "phone": "+91 98111 22334",
                "qualification": "B.E CS",
                "college": "PICT Pune",
                "password": "StrongPass@123",
                "password_confirm": "StrongPass@123",
            },
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.json()["pending_approval"])

        # Pending student cannot sign in yet
        login_res = self._post_json("/api/auth/login/", {"username": "neha_pune", "password": "StrongPass@123"})
        self.assertEqual(login_res.status_code, 403)

        # Admin signs in and approves student
        self.client.force_login(self.admin)
        neha = User.objects.get(username="neha_pune")
        auth_res = self._post_json(
            f"/api/admin/users/{neha.id}/authorize/",
            {"authorization_status": "approved"},
        )
        self.assertEqual(auth_res.status_code, 200)
        self.client.logout()

        # Now approved student can log in
        login_ok = self._post_json("/api/auth/login/", {"username": "neha_pune", "password": "StrongPass@123"})
        self.assertEqual(login_ok.status_code, 200)

        # Student views & compares institutes
        list_res = self.client.get("/api/institutes/")
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(list_res.json()["count"], 2)

        cmp_res = self.client.get(f"/api/compare/?ids={self.inst1.id}&ids={self.inst2.id}")
        self.assertEqual(cmp_res.status_code, 200)
        self.assertEqual(len(cmp_res.json()["institutes"]), 2)
        self.assertIn("python full stack", cmp_res.json()["shared_courses"])

        # Student books demo class
        tomorrow = (date.today() + timedelta(days=2)).isoformat()
        demo_res = self._post_json(
            f"/api/institutes/{self.inst1.id}/demo-bookings/",
            {
                "course": "Python Full Stack",
                "preferred_date": tomorrow,
                "preferred_time": "11:30 AM - 12:30 PM",
                "training_mode": "hybrid",
                "message": "Excited for Django session",
            },
        )
        self.assertEqual(demo_res.status_code, 201)
        booking_id = demo_res.json()["booking"]["id"]

        # Admin revokes demo booking permission for Neha
        self.client.force_login(self.admin)
        revoke_res = self._post_json(
            f"/api/admin/users/{neha.id}/authorize/",
            {"permissions": {"can_book_demo": False}},
        )
        self.assertEqual(revoke_res.status_code, 200)

        # Admin confirms booking with remark
        confirm_res = self._post_json(
            f"/api/admin/bookings/{booking_id}/status/",
            {"status": "confirmed", "admin_remark": "Lab 2, FC Road"},
        )
        self.assertEqual(confirm_res.status_code, 200)
        self.assertEqual(confirm_res.json()["status"], "confirmed")

        # Student tries to book another demo -> blocked by Admin permission
        self.client.force_login(neha)
        blocked_demo = self._post_json(
            f"/api/institutes/{self.inst2.id}/demo-bookings/",
            {"course": "AWS Cloud", "preferred_date": tomorrow},
        )
        self.assertEqual(blocked_demo.status_code, 403)

    def test_admin_cannot_suspend_self_and_can_manage_institutes_and_courses(self):
        self.client.force_login(self.admin)
        self_suspend = self._post_json(
            f"/api/admin/users/{self.admin.id}/authorize/",
            {"authorization_status": "suspended"},
        )
        self.assertEqual(self_suspend.status_code, 400)

        create_course = self._post_json(
            "/api/admin/courses/",
            {
                "institute_id": self.inst1.id,
                "name": "React + Django Mastery",
                "duration": "4 Months",
                "fee": "35000",
                "syllabus": "Python\nDjango REST\nReact Hooks",
            },
        )
        self.assertEqual(create_course.status_code, 201)
        self.assertEqual(Course.objects.filter(institute=self.inst1).count(), 1)

    def test_spa_entrypoint_served_at_root(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Best IT Training Pune", res.content.decode("utf-8"))
