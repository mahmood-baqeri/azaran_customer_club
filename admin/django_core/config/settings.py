# Path: config/settings.py

import os
from pathlib import Path
from datetime import timedelta
from celery.schedules import crontab
from dotenv import load_dotenv
from corsheaders.defaults import default_headers

# بارگذاری متغیرهای محیطی از فایل .env
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

####################################
##          Helpers               ##
####################################
def env_str(key, default=None):
    return os.environ.get(key, default)

def env_bool(key, default=False):
    return os.environ.get(key, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')

def env_int(key, default=0):
    try:
        return int(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default

def env_list(key, default=None, sep=','):
    raw = os.environ.get(key)
    if not raw:
        return default or []
    return [item.strip() for item in raw.split(sep) if item.strip()]

####################################
##            Setting            ##
####################################
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / 'frontend_files'

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = env_bool('DJANGO_DEBUG', False)

ALLOWED_HOSTS = env_list(
    'ALLOWED_HOSTS',
    ['www.hrclub.azaran.group', 'hrclub.azaran.group', 'localhost', '127.0.0.1'],
)

AUTH_USER_MODEL = "app_user.User"
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'

LANGUAGE_CODE = env_str('LANGUAGE_CODE', 'fa-ir')
TIME_ZONE = env_str('TIME_ZONE', 'Asia/Tehran')
USE_I18N = True
USE_TZ = True
USE_THOUSAND_SEPARATOR = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

VAPID_PUBLIC_KEY = env_str('VAPID_PUBLIC_KEY')
VAPID_PRIVATE_KEY = env_str('VAPID_PRIVATE_KEY')
VAPID_CLAIMS = {
    "sub": env_str('VAPID_SUB_EMAIL', 'mailto:azaraninfo@azaran-group.com'),
}

####################################
##            Application        ##
####################################
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    "django.contrib.humanize",

    'tinymce',
    'jalali_date',
    'corsheaders',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'axes',
    'django_filters',

    'applications.log.apps.config',
    'session_guard',
    'applications.category.apps.config',
    'applications.page.apps.config',
    'applications.role.apps.config',
    'applications.setting.apps.config',
    'applications.user.apps.config',
    'applications.gift.apps.config',
    'applications.promotion.apps.config',
    'applications.faq.apps.config',
    'applications.score.apps.config',
    'applications.factor.apps.config',
    'applications.project.apps.config',
    'applications.support.apps.config',
    'applications.gallery.apps.config',
    'applications.visit.apps.config',
    'applications.review.apps.config',
    'applications.learn.apps.config',
    'applications.notification.apps.config',
    'applications.challenge.apps.config',
]

####################################
##            MIDDLEWARE         ##
####################################
GUARD_ACCESS = 'applications.core.processors.adminAccess'
GUARD_REVOKE = 'applications.user.guard_revoke.revoke'
GUARD_BASE = 'layout/dashboard.html'
GUARD_LOGIN_PATHS = ('/manager/users/admin/login/pass','/manager/users/admin/verify')
GUARD_PROXIES = tuple(x.strip() for x in env_str('GUARD_PROXIES','').split(',') if x.strip())
MIDDLEWARE = [
    'session_guard.middleware.SessionGate',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'session_guard.middleware.AccountGate',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'axes.middleware.AxesMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'applications.log.middleware.RequestLogMiddleware',
]

####################################
##            Database           ##
####################################
DEVELOPMENT = env_str('DEVELOPMENT', 'local')

if DEVELOPMENT == 'server':
    SECURE_SSL_REDIRECT = True
    DEBUG = False
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    USE_X_FORWARDED_HOST = True
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'HOST': env_str('DB_HOST', 'localhost'),
            'PORT': env_str('DB_PORT', '5432'),
            'NAME': env_str('DB_NAME', 'club_customer'),
            'USER': env_str('DB_USER', 'postgres'),
            'PASSWORD': os.environ['DB_PASSWORD'],
        }
    }

if DEVELOPMENT == 'local':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'HOST': 'localhost',
            'PORT': '5432',
            'NAME': 'club_customer',
            'USER': 'postgres',
            'PASSWORD': os.environ.get('LOCAL_DB_PASSWORD') or os.environ['DB_PASSWORD'],
        }
    }

####################################
##      Password validation      ##
####################################
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

####################################
##            CELERY             ##
####################################
CELERY_BROKER_URL = env_str('CELERY_BROKER_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env_str('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = env_str('CELERY_TIMEZONE', 'Asia/Tehran')

CELERY_BEAT_SCHEDULE = {
    # 'task_1': {
    #     'task': 'tasks.tasks.evaluation',
    #     'schedule': crontab(minute='*/10'),
    # },
    # 'task_2': {
    #     'task': 'tasks.tasks.personnel',
    #     'schedule': crontab(hour=23, minute=0),
    # },
}

####################################
##             DEBUG             ##
####################################
if DEBUG:
    CACHE_MIDDLEWARE_SECONDS = 0
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
        }
    }
    INSTALLED_APPS += ['debug_toolbar', 'django_dump_die']
    MIDDLEWARE += [
        'django_dump_die.middleware.DumpAndDieMiddleware',
        'debug_toolbar.middleware.DebugToolbarMiddleware',
    ]

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}

####################################
##            TEMPLATES          ##
####################################
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates/', FRONTEND_DIR],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                "applications.core.processors.sitSettings",
                "applications.core.processors.adminAccess",
                "applications.core.processors.adminNotifications",
                "session_guard.views.alerts",
                "applications.core.processors.checkActiveModule",
            ],
            'libraries': {
                'customTags': 'applications.core.tags',
            }
        },
    },
]

####################################
##             STATIC            ##
####################################
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / "static_files"]
STATIC_ROOT = BASE_DIR / "static_root"

REACT_ASSETS_URL = '/assets/'
REACT_ASSETS_DIR = FRONTEND_DIR / 'assets'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / "static_media"

####################################
##             LOGGING           ##
####################################
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'applications.log': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
}

####################################
##         REST FRAMEWORK        ##
####################################
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.DjangoModelPermissionsOrAnonReadOnly',
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': env_int('REST_PAGE_SIZE', 10),
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=env_int('JWT_ACCESS_TOKEN_LIFETIME_MINUTES', 1000)),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=env_int('JWT_REFRESH_TOKEN_LIFETIME_DAYS', 1)),
    'ROTATE_REFRESH_TOKENS': env_bool('JWT_ROTATE_REFRESH_TOKENS', False),
    'BLACKLIST_AFTER_ROTATION': env_bool('JWT_BLACKLIST_AFTER_ROTATION', True),
}

####################################
##             CORS              ##
####################################
CORS_ALLOW_CREDENTIALS = env_bool('CORS_ALLOW_CREDENTIALS', True)
CORS_ALLOW_ALL_ORIGINS = env_bool('CORS_ALLOW_ALL_ORIGINS', False)

CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SAMESITE = 'Lax'

CORS_ALLOWED_ORIGINS = env_list('CORS_ALLOWED_ORIGINS', [
    "https://hrclub.azaran-group.com",
    "https://www.hrclub.azaran-group.com",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
])

CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS', [
    "https://hrclub.azaran-group.com",
    "https://www.hrclub.azaran-group.com",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
])

CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]

CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-action",
    "x-requested-with",
    "x-csrftoken",
]

####################################
##   امنیت پیشرفته (سشن، رمز، هدرها)  ##
####################################
SESSION_COOKIE_AGE = env_int('SESSION_COOKIE_AGE', 86400)
SESSION_EXPIRE_AT_BROWSER_CLOSE = env_bool('SESSION_EXPIRE_AT_BROWSER_CLOSE', True)
SESSION_SAVE_EVERY_REQUEST = env_bool('SESSION_SAVE_EVERY_REQUEST', False)

SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AXES_FAILURE_LIMIT = env_int('AXES_FAILURE_LIMIT', 5)
AXES_COOLOFF_TIME = env_int('AXES_COOLOFF_TIME', 1)
AXES_RESET_ON_SUCCESS = env_bool('AXES_RESET_ON_SUCCESS', True)