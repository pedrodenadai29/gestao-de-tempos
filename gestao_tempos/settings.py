import os
import hashlib
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def load_local_env(path: Path):
    if not path.exists():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env(BASE_DIR / '.env')

APP_PROFILE = os.getenv('GESTAO_TEMPOS_PROFILE', 'REAL').strip().upper()
if APP_PROFILE not in {'REAL', 'TEST'}:
    raise ImproperlyConfigured('O ambiente deve ser REAL ou TEST.')
APP_RELEASE = '20261027.3'
APP_INSTANCE_KEY = hashlib.sha256(str(BASE_DIR.resolve()).lower().encode('utf-8')).hexdigest()[:10]
APP_STORAGE_NAMESPACE = f'gestao_tempos:{APP_INSTANCE_KEY}:{APP_PROFILE.lower()}'
APP_SIGNATURE = f'GESTAO_TEMPOS:{APP_PROFILE}:{APP_RELEASE}:{APP_INSTANCE_KEY}'
APP_PORT = 8001 if APP_PROFILE == 'TEST' else 8000
MEASUREMENT_REVIEW_DAYS = max(1, min(3650, int(os.getenv('MEASUREMENT_REVIEW_DAYS', '90'))))
MEASUREMENT_REVIEW_NOTICE_DAYS = min(14, MEASUREMENT_REVIEW_DAYS)

DEFAULT_SECRET_KEY = 'dev-only-change-this-secret-key'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', DEFAULT_SECRET_KEY)
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = [item.strip() for item in os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',') if item.strip()]

if not DEBUG and SECRET_KEY in {DEFAULT_SECRET_KEY, 'change-this-secret-key'}:
    raise ImproperlyConfigured('Defina DJANGO_SECRET_KEY antes de executar a Gestão de Tempos em produção.')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.FactoryScopeMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'gestao_tempos.urls'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR, BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
            'core.context_processors.app_context',
        ],
    },
}]

WSGI_APPLICATION = 'gestao_tempos.wsgi.application'
ASGI_APPLICATION = 'gestao_tempos.asgi.application'

DB_ENGINE = os.getenv('DB_ENGINE', 'sqlite').lower()
if DB_ENGINE == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('DB_NAME', 'gestao_tempos'),
            'USER': os.getenv('DB_USER', 'postgres'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', '127.0.0.1'),
            'PORT': os.getenv('DB_PORT', '5432'),
            'CONN_MAX_AGE': 60,
        }
    }
else:
    sqlite_path = os.getenv('SQLITE_PATH')
    default_name = 'gestao_tempos_teste.sqlite3' if APP_PROFILE == 'TEST' else 'gestao_tempos_real.sqlite3'
    other_name = 'gestao_tempos_real.sqlite3' if APP_PROFILE == 'TEST' else 'gestao_tempos_teste.sqlite3'
    if sqlite_path and Path(sqlite_path).name.lower() == other_name:
        raise ImproperlyConfigured('O banco informado pertence ao outro ambiente. Execute o inicializador correspondente.')
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': Path(sqlite_path) if sqlite_path else BASE_DIR / default_name,
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

CSRF_COOKIE_SECURE = os.getenv('DJANGO_CSRF_SECURE', '0') == '1'
SESSION_COOKIE_SECURE = os.getenv('DJANGO_SESSION_SECURE', '0') == '1'
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 30 * 60
SESSION_COOKIE_NAME = f'gt_session_{APP_PROFILE.lower()}_{APP_INSTANCE_KEY}'
CSRF_COOKIE_NAME = f'gt_csrf_{APP_PROFILE.lower()}_{APP_INSTANCE_KEY}'
SESSION_SAVE_EVERY_REQUEST = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
TRUST_PROXY_HEADERS = os.getenv('DJANGO_TRUST_PROXY_HEADERS', '0') == '1'
SECURE_PROXY_SSL_HEADER = (
    ('HTTP_X_FORWARDED_PROTO', 'https')
    if TRUST_PROXY_HEADERS
    else None
)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {'class': 'logging.StreamHandler'},
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / f'gestao_tempos_{APP_PROFILE.lower()}.log',
            'maxBytes': 2 * 1024 * 1024,
            'backupCount': 3,
        },
    },
    'root': {'handlers': ['console', 'file'], 'level': os.getenv('DJANGO_LOG_LEVEL', 'INFO')},
}
