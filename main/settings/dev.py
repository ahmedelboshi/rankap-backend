from .base import *
import os
# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-b3a8zshr+8!x3*rhrsoi2&wp&f3v&u$$70z6r59p2=9v(ihu9u')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


INSTALLED_APPS +=[
    # "debug_toolbar",
    'django_browser_reload',
]

MIDDLEWARE += [
    # "debug_toolbar.middleware.DebugToolbarMiddleware",
    "django_browser_reload.middleware.BrowserReloadMiddleware",
]


CLOUDINARY_STORAGE= {
    'CLOUD_NAME': os.environ.get('CLOUDINARY_CLOUD_NAME',"dg3knsphe"),
    'API_KEY': os.environ.get('CLOUDINARY_API_KEY', "279278452935767"),
    'API_SECRET': os.environ.get('CLOUDINARY_API_SECRET', "cLrQA56Rxuy5EZvkykHVdF7bTRg")
}
MEDIA_URL = 'media/'  # or any prefix you choose
# DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'

MEDIA_FULL_URL = "http://127.0.0.1:8000"
MEDIA_ROOT = os.path.join(BASE_DIR,"media")