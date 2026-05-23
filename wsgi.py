"""Production WSGI entry — use with waitress or gunicorn."""
from app import app

application = app
