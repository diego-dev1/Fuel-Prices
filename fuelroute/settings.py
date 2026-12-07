from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-fuelroute-local-development-key"

DEBUG = True

ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "routing",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "fuelroute.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [],
        },
    },
]

WSGI_APPLICATION = "fuelroute.wsgi.application"

DATABASES = {}

STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

DATA_DIR = BASE_DIR / "data"

FUEL_PRICES_FILE = DATA_DIR / "fuel-prices-for-be-assessment.csv"

STATION_COORDS_FILE = DATA_DIR / "station_coordinates.csv"

VEHICLE_RANGE_MILES = 500.0

MILES_PER_GALLON = 10.0

ROUTE_CORRIDOR_MILES = 5.0

OSRM_BASE_URL = "https://router.project-osrm.org"

NOMINATIM_BASE_URL = "https://nominatim.openstreetmap.org"

GEOCODE_USER_AGENT = "fuel-route-app/1.0"

HTTP_TIMEOUT = 15
