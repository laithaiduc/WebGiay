import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
ON_VERCEL = os.getenv("VERCEL") == "1"
CATALOG_PREVIEW = os.getenv("CATALOG_PREVIEW") == "1"
DEBUG = not ON_VERCEL and os.getenv("DJANGO_DEBUG", "1") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY in production")
    SECRET_KEY = "local-dev-only-do-not-use-in-production-0123456789"

ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
if ON_VERCEL:
    ALLOWED_HOSTS = [host for host in (
        os.getenv("VERCEL_URL"), os.getenv("VERCEL_BRANCH_URL"),
        os.getenv("VERCEL_PROJECT_PRODUCTION_URL"), *os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",")
    ) if host]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 2592000
CORS_ALLOWED_ORIGINS = list(filter(None, os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")))
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE = not DEBUG

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'cart',
    'closet',
    'rest_framework',
    'django.contrib.humanize',
    'rest_framework_simplejwt',
    'corsheaders',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'tuananhstore.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tuananhstore.wsgi.application'


db_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")
if CATALOG_PREVIEW:
    # Explicitly isolated preview. Only build commands can populate this catalog.
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "tuananhstore" / "preview.db",
    }}
    MIDDLEWARE.insert(2, "tuananhstore.preview.CatalogOnly")
elif db_url:
    from psycopg2.extensions import parse_dsn

    params = parse_dsn(db_url)
    if ON_VERCEL:
        params.setdefault("sslmode", "require")
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": params.pop("dbname"),
        "USER": params.pop("user"),
        "PASSWORD": params.pop("password", ""),
        "HOST": params.pop("host"),
        "PORT": params.pop("port", "5432"),
        "OPTIONS": params,
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }}
elif os.getenv("POSTGRES_DB"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.getenv("POSTGRES_USER", "postgres"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }}
else:
    if ON_VERCEL:
        raise ImproperlyConfigured("Connect a PostgreSQL database before deploying.")
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE"},
    }}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'vi'

TIME_ZONE = 'Asia/Ho_Chi_Minh'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = '/static/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Thêm dòng này để chỉ cho Django biết kho chứa ảnh của bạn ở đâu
STATICFILES_DIRS = [BASE_DIR / "static"]

REST_FRAMEWORK = {
    # Yêu cầu TẤT CẢ các API view phải được xác thực theo mặc định
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    # Chỉ định các phương thức xác thực sẽ được sử dụng
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    )
}

STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
PRODUCT_GLB_MB = 4 if ON_VERCEL else 20
if ON_VERCEL:
    STORAGES = {
        "default": {"BACKEND": "cart.storage.ProductStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "profile"
