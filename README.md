# Best IT Training Institute in Pune

Django application for discovering Pune IT training institutes. This updated version includes a single authentication flow with role-based access.

## Features
- Public institute search, filters and institute detail pages.
- One common login endpoint for all accounts. Public registration creates student accounts only.
- Staff/superuser accounts are administrators and are redirected to the administrator dashboard.
- Student dashboard with saved institutes, enquiries and demo booking history.
- Compare 2-4 institutes, save favourites, request demo classes and submit reviews.
- Administrator dashboard with institute/student/enquiry/review/booking counts.
- Django admin management for institutes, courses, enquiries, reviews, demo bookings and users.
- CSV export for enquiries.

## Windows setup (PowerShell)
Run these commands from the folder containing `manage.py` (`backend`):

```powershell
# Activate your existing virtual environment, or create one
py -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies from the project root
pip install -r ..\requirements.txt

# Apply database migrations
python manage.py migrate

# Create the first administrator account
python manage.py createsuperuser

# Start the development server
python manage.py runserver
```

Open http://127.0.0.1:8000/. Registering through the website always creates a student account. Log in using the same `/accounts/login/` page. A user with `is_staff=True` (for example, the superuser created above) is sent to `/manage/dashboard/`; a normal account is sent to `/student/dashboard/`.

## Administrator
Use the dashboard link after signing in as a staff user. The dashboard links to Django admin screens for full create/edit/delete management. To grant an existing user administrator access, sign in to Django admin with a superuser account, open Users, and enable `Staff status` only for trusted administrators.

## Important
- Keep `SECRET_KEY` and database credentials in environment variables in production.
- Set `DEBUG=False` and configure `ALLOWED_HOSTS` before deployment.
- Public registration cannot assign staff/superuser permissions.
- Student enquiries and bookings are linked to the signed-in student account.
- Guest enquiries remain supported by the existing enquiry forms.


## Latest update: Python services and interactive authentication

- `institutes/services.py` contains Python institute ranking and admin dashboard analytics.
- `institutes/views.py` uses the services and exposes `/api/recommendations/`.
- `institutes/urls.py` registers the recommendation endpoint.
- `institutes/templates/institutes/login.html` and `register.html` use the updated responsive authentication design.
- `institutes/static/css/style.css` contains scoped authentication styles.
- `institutes/static/js/auth-pages.js` provides password visibility, Caps Lock warning, password strength, confirmation feedback, and submit feedback.

No database schema changes were introduced by this update.
