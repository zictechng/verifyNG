from pathlib import Path
import environ
import socket
import os
BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
)

environ.Env.read_env(BASE_DIR / '.env', overwrite=False)

SECRET_KEY = env('SECRET_KEY')   # No default — server refuses to start without it

DEBUG = env('DEBUG')

_raw_hosts = env.list(
    'ALLOWED_HOSTS',
    default=['localhost', '127.0.0.1', '[::1]']
)

# Auto-detect local Wi-Fi IP and computer hostname in development mode (Home, Office, Hotspot)
if DEBUG:
    try:
        pc_hostname = socket.gethostname()
        if pc_hostname:
            _raw_hosts.extend([pc_hostname, f"{pc_hostname.lower()}.local"])
        
        local_ips = socket.gethostbyname_ex(pc_hostname)[2]
        for ip in local_ips:
            if ip not in _raw_hosts:
                _raw_hosts.append(ip)

        # Allow all local network hosts in debug mode
        if '*' not in _raw_hosts:
            _raw_hosts.append('*')

        # Print the exact iPhone URL once when starting the dev server
        if os.environ.get('RUN_MAIN') == 'true' and local_ips:
            print("\n" + "=" * 55)
            print(f"📱 Phone / Mobile URL: http://{local_ips[0]}:8000/")
            print(f"📱 Or via Hostname:     http://{pc_hostname.lower()}.local:8000/")
            print("=" * 55 + "\n")
    except Exception:
        pass

ALLOWED_HOSTS = _raw_hosts

INSTALLED_APPS = [
    'core',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'csp',
    'users',
    'public_website',
    'dashboard',
    'api',
    'identities',
    'reports',
    'verification',
    'notifications',
    'payments',
    'employer',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',
    'django_celery_beat',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
     # 'csp.middleware.CSPMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'core.middleware.CountryLanguageMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'users.middleware.SuspendedUserMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.Friendly404Middleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.site_configuration',
                'notifications.context_processors.unread_notification_count',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': env.db('DATABASE_URL')
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',},
]

AUTH_USER_MODEL = 'users.User'

LANGUAGE_CODE = 'en'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ('en', 'English'),
    ('fr', 'Français'),
]
LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'



LOGIN_URL = 'users:login'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = 'users:login'


# Cloudinary / Evidence Storage Configuration
CLOUDINARY_CLOUD_NAME = env('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY = env('CLOUDINARY_API_KEY', default='')
CLOUDINARY_API_SECRET = env('CLOUDINARY_API_SECRET', default='')
EVIDENCE_STORAGE_PROVIDER = env('EVIDENCE_STORAGE_PROVIDER', default='reports.storage_services.CloudinaryEvidenceStorage')

IDENTIFIER_HASH_PEPPER = env('IDENTIFIER_HASH_PEPPER', default='')


# Media configuration (Development)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Private evidence storage directory (strictly isolated from public MEDIA_ROOT)
PRIVATE_MEDIA_ROOT = BASE_DIR / 'private_media'

# Django 5.x Universal Storage Configuration
# Uses Cloudinary when credentials are configured in .env; automatically falls back to local disk
STORAGES = {
    "default": {
        "BACKEND": "core.storage.UniversalCloudinaryStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}


# ==============================================================================
# Redis Caching & Rate Limiting Configuration (Phase 6, Batch 6.1)
# ==============================================================================
REDIS_URL = env('REDIS_URL', default='redis://localhost:6379/0')

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'KEY_PREFIX': 'verifyng',
        'TIMEOUT': 300,
    }
}

PUBLIC_CHECK_RATE_LIMIT = env.int('PUBLIC_CHECK_RATE_LIMIT', default=30)
PUBLIC_CHECK_RATE_LIMIT_WINDOW = env.int('PUBLIC_CHECK_RATE_LIMIT_WINDOW', default=60)
SECURE_PROXY_TRUSTED_IPS = env.list('SECURE_PROXY_TRUSTED_IPS', default=[])

# ==============================================================================
# Celery Configuration (Phase 6, Batch 6.2)
# ==============================================================================
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default=REDIS_URL)
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default=REDIS_URL)
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ALWAYS_EAGER = env.bool('CELERY_TASK_ALWAYS_EAGER', default=False)
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 1800 seconds (30 minutes hard limit)


# ==============================================================================
# Notifications App (Phase 11)
# ==============================================================================

# Add 'notifications' to INSTALLED_APPS list (add alongside 'core'):
# 'notifications',

# Add to TEMPLATES context_processors list:
# 'notifications.context_processors.unread_notification_count',
# ==============================================================================
# Notifications App (Phase 11) — Email Gate Configuration
# ==============================================================================

# --- Gate 1: Mailtrap Transactional Sending API (HTTPS/443) ---
MAILTRAP_API_TOKEN = env('MAILTRAP_API_TOKEN', default='')
MAILTRAP_SENDING_EMAIL = env('MAILTRAP_SENDING_EMAIL', default='noreply@mailserver.sendmoor.com')
MAILTRAP_FROM_NAME = env('MAILTRAP_FROM_NAME', default='VerifyNG')


# --- Gate 2: Namecheap Private Email SMTP (port 465 SSL) ---
NAMECHEAP_SMTP_HOST = env('NAMECHEAP_SMTP_HOST', default='mail.privateemail.com')
NAMECHEAP_SMTP_PORT = env.int('NAMECHEAP_SMTP_PORT', default=465)
NAMECHEAP_SMTP_USER = env('NAMECHEAP_SMTP_USER', default='')
NAMECHEAP_SMTP_PASSWORD = env('NAMECHEAP_SMTP_PASS', default='')
NAMECHEAP_FROM_EMAIL = env('NAMECHEAP_FROM_EMAIL', default='')
NAMECHEAP_FROM_NAME = env('NAMECHEAP_FROM_NAME', default='VerifyNG')

# --- Gate 3: Gmail SMTP (port 587 STARTTLS) ---
GMAIL_SMTP_USER = env('GMAIL_SMTP_USER', default='')
GMAIL_SMTP_APP_PASSWORD = env('GMAIL_SMTP_APP_PASSWORD', default='')
GMAIL_FROM_NAME = env('GMAIL_FROM_NAME', default='VerifyNG')

# Route all Django outbound mail through the three-gate VerifyNG service
EMAIL_BACKEND = 'notifications.django_email_backend.VerifyNGEmailBackend'
DEFAULT_FROM_EMAIL = env('MAILTRAP_FROM_EMAIL', default='noreply@verifyng.com')


# ==============================================================================
# Payments & Subscriptions (Phase 12) — Paystack Configuration
# ==============================================================================
PAYSTACK_SECRET_KEY = env('PAYSTACK_SECRET_KEY', default='')
PAYSTACK_PUBLIC_KEY = env('PAYSTACK_PUBLIC_KEY', default=env('PAYSTACK_PULIC_KEY', default=''))

# ==============================================================================
# WhatsApp Business API (Meta Cloud API)
# ==============================================================================
WHATSAPP_VERIFY_TOKEN = env('WHATSAPP_VERIFY_TOKEN', default='')
WHATSAPP_API_TOKEN = env('WHATSAPP_API_TOKEN', default='')
WHATSAPP_PHONE_NUMBER_ID = env('WHATSAPP_PHONE_NUMBER_ID', default='')
WHATSAPP_APP_SECRET = env('WHATSAPP_APP_SECRET', default='')
WHATSAPP_API_VERSION = env('WHATSAPP_API_VERSION', default='v19.0')

# ==============================================================================
# Telegram Bot API
# ==============================================================================
TELEGRAM_BOT_TOKEN = env('TELEGRAM_BOT_TOKEN', default='')
TELEGRAM_BOT_USERNAME = env('TELEGRAM_BOT_USERNAME', default='verifyng_bot')
TELEGRAM_WEBHOOK_SECRET = env('TELEGRAM_WEBHOOK_SECRET', default='')

# ==============================================================================
# Africa's Talking SMS
# ==============================================================================
AFRICASTALKING_USERNAME = env('AFRICASTALKING_USERNAME', default='')
AFRICASTALKING_API_KEY = env('AFRICASTALKING_API_KEY', default='')
AFRICASTALKING_SENDER_ID = env('AFRICASTALKING_SENDER_ID', default='')

# Full base URL used to build Paystack callback URLs.
# Override in production: SITE_BASE_URL=https://verifyng.com
SITE_BASE_URL = env('SITE_BASE_URL', default='http://localhost:8000')


# ==============================================================================
# Security Headers (Phase 13) — active in production (DEBUG=False)
# ==============================================================================
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=not DEBUG)
SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=0 if DEBUG else 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if not DEBUG else None
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 60 * 60 * 8
CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'SAMEORIGIN'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
SECURE_BROWSER_XSS_FILTER = True

# Explicitly silence W019: We intentionally use X_FRAME_OPTIONS = 'SAMEORIGIN'
# to allow legitimate internal preview modals (CAC certificates & ID cards)
# while strictly forbidding external third-party framing (anti-clickjacking).
SILENCED_SYSTEM_CHECKS = ['security.W019']

# Upload size limits: Support high-resolution mobile camera uploads & document scans (up to 50MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024   # 50 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024   # 50 MB




# ==============================================================================
# Content Security Policy (Phase 13) — django-csp 4.0
# ==============================================================================
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "script-src": [
            "'self'",
            "https://cdn.jsdelivr.net",
            "https://cdnjs.cloudflare.com",
        ],
        "style-src": [
            "'self'",
            "https://cdn.jsdelivr.net",
            "https://cdnjs.cloudflare.com",
            "https://fonts.googleapis.com",
        ],
        "font-src": [
            "'self'",
            "https://fonts.gstatic.com",
        ],
        "img-src": [
            "'self'",
            "data:",
            "https://res.cloudinary.com",
        ],
        "form-action": ["'self'"],
        "frame-ancestors": ["'none'"],
        "default-src": ["'self'"],
        "connect-src": [
            "'self'",
            "https://api.paystack.co",
            "https://js.paystack.co",
        ],
    },
    "REPORT_ONLY": env.bool('CSP_REPORT_ONLY', default=True),
}

# ==============================================================================
# Logging Configuration
# ==============================================================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'WARNING',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'notifications': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# ==============================================================================
# Celery Beat — Periodic Task Schedule (Batch 7)
# ==============================================================================
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'run-monitor-checks-nightly': {
        'task': 'employer.tasks.run_monitor_checks_task',
        'schedule': crontab(hour=2, minute=0),   # 02:00 UTC every day
    },
    'check-subscription-and-merchant-expirations-daily': {
        'task': 'payments.tasks.check_subscription_and_merchant_expirations',
        'schedule': crontab(hour=2, minute=30),  # 02:30 UTC every day
    },
    'sync-exchange-rates-daily': {
        'task': 'payments.tasks.sync_exchange_rates_task',
        'schedule': crontab(hour=3, minute=0),   # 03:00 UTC every day
    },
}




# ── Google OAuth & Social Authentication (django-allauth) ────────────────────
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

ACCOUNT_LOGIN_METHODS = {'username', 'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*']
ACCOUNT_EMAIL_VERIFICATION = 'none'
ACCOUNT_ADAPTER = 'users.adapters.CustomAccountAdapter'
SOCIALACCOUNT_ADAPTER = 'users.adapters.CustomSocialAccountAdapter'

SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'
SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': env('GOOGLE_CLIENT_ID', default=''),
            'secret': env('GOOGLE_CLIENT_SECRET', default=''),
            'key': '',
        },
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        'OAUTH_PKCE_ENABLED': True,
        'FETCH_USERINFO': True,
    }
}


# Flutterwave Payment Gateway Configuration (Pan-African Cards & Mobile Money)
FLUTTERWAVE_PUBLIC_KEY = os.environ.get('FLUTTERWAVE_PUBLIC_KEY', '')
FLUTTERWAVE_SECRET_KEY = os.environ.get('FLUTTERWAVE_SECRET_KEY', '')
FLUTTERWAVE_WEBHOOK_HASH = os.environ.get('FLUTTERWAVE_WEBHOOK_HASH', '')

# Dynamic Translation API Keys (Production — DeepL or Google Cloud Translation)
DEEPL_API_KEY = os.environ.get('DEEPL_API_KEY', '')
GOOGLE_TRANSLATE_API_KEY = os.environ.get('GOOGLE_TRANSLATE_API_KEY', '')
