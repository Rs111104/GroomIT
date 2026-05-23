"""Shared utilities — auth decorators, sanitization, validation."""
import os
import re
import secrets
import logging
from datetime import datetime, timedelta
from functools import wraps

import bcrypt
import bleach
from flask import session, redirect, url_for, request, flash, abort, current_app

import db as database

logger = logging.getLogger(__name__)


def sanitize(text, strip=True):
    if text is None:
        return ''
    return bleach.clean(str(text), tags=[], strip=strip).strip()


def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def check_password(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception:
        return False


def validate_email(email):
    return bool(re.match(r'^[\w.\-]+@[\w.\-]+\.\w+$', email or ''))


def password_strength(password):
    score = 0
    if len(password) >= 8:
        score += 1
    if re.search(r'[A-Z]', password):
        score += 1
    if re.search(r'[0-9]', password):
        score += 1
    if re.search(r'[^A-Za-z0-9]', password):
        score += 1
    labels = ['weak', 'fair', 'good', 'strong']
    return labels[min(score, 3)], score


def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login', next=request.full_path))
        if _session_expired():
            session.clear()
            flash('Session expired due to inactivity. Please log in again.', 'warning')
            return redirect(url_for('auth.login'))
        session['last_activity'] = datetime.utcnow().isoformat()
        return f(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get('role') not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def _session_expired():
    last = session.get('last_activity')
    if not last:
        return False
    try:
        last_dt = datetime.fromisoformat(last)
        timeout = current_app.config.get('INACTIVITY_TIMEOUT_MINUTES', 30)
        return datetime.utcnow() - last_dt > timedelta(minutes=timeout)
    except ValueError:
        return False


def is_login_locked(email):
    since = (datetime.utcnow() - timedelta(
        minutes=current_app.config.get('LOGIN_LOCKOUT_MINUTES', 15)
    )).isoformat()
    fails = database.count_failed_logins(email, since)
    return fails >= current_app.config.get('LOGIN_MAX_ATTEMPTS', 5)


def safe_redirect_url(target):
    """Allow only same-app relative paths (blocks open redirects)."""
    if not target or not isinstance(target, str):
        return None
    target = target.strip()
    if not target.startswith('/') or target.startswith('//'):
        return None
    return target


def log_email_simulation(to, subject, body):
    """Simulate outbound email by logging to file."""
    log_dir = os.path.join(current_app.config['BASE_DIR'], 'logs')
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, 'email_simulation.log')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f"\n--- {datetime.utcnow().isoformat()} ---\nTo: {to}\nSubject: {subject}\n{body}\n")
    logger.info('Simulated email to %s: %s', to, subject)
