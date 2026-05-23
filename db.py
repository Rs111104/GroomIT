"""Database layer for GroomIt360 — SQLite schema, queries, seed data."""
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, date, timedelta

from flask import g, current_app


def _now():
    return datetime.utcnow().isoformat()


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE_PATH'],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


@contextmanager
def db_cursor():
    conn = get_db()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def init_db(app):
    os.makedirs(os.path.dirname(app.config['DATABASE_PATH']), exist_ok=True)
    with app.app_context():
        conn = sqlite3.connect(app.config['DATABASE_PATH'])
        conn.execute('PRAGMA foreign_keys = ON')
        cur = conn.cursor()
        _create_schema(cur)
        conn.commit()
        if cur.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
            _seed_data(cur, app)
        _ensure_koramangala_catalog(cur)
        conn.commit()
        conn.close()


KORA_BRANCH_NAME = 'Glamour Studio — Koramangala'
KORA_ADDRESS = '45 Koramangala 5th Block'
KORA_PHONE = '9876543211'
KORA_SERVICES = [
    ('Haircut — Men', 299, 30),
    ('Beard Trim', 199, 20),
]
KORA_STAFF = ('Meera Iyer', 'meera@groomit360.demo', '9000000010', '', 18000, 'Hair')


def _ensure_koramangala_catalog(cur):
    """Idempotent upgrade: Koramangala branch must have bookable services and staff."""
    now = _now()
    cur.execute(
        "SELECT id FROM branches WHERE name LIKE '%Koramangala%' AND is_active=1 LIMIT 1",
    )
    row = cur.fetchone()
    if row:
        branch_id = row[0]
    else:
        branch_id = str(uuid.uuid4())
        cur.execute(
            'INSERT INTO branches VALUES (?,?,?,?,?,?,?)',
            (branch_id, KORA_BRANCH_NAME, KORA_ADDRESS, KORA_PHONE, 1, now, now),
        )
    for name, price, dur in KORA_SERVICES:
        cur.execute(
            'SELECT id FROM services WHERE branch_id=? AND name=? AND is_active=1',
            (branch_id, name),
        )
        if not cur.fetchone():
            cur.execute(
                'INSERT INTO services VALUES (?,?,?,?,?,?,?,?,?)',
                (str(uuid.uuid4()), branch_id, name, price, dur, '', 1, now, now),
            )
    cur.execute(
        'SELECT id FROM staff WHERE branch_id=? AND email=?',
        (branch_id, KORA_STAFF[1]),
    )
    if not cur.fetchone():
        cur.execute(
            'INSERT INTO staff VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), branch_id, None, *KORA_STAFF, 1, now, now),
        )
    return branch_id


def _create_schema(cur):
    """Create all tables with indexes and foreign keys."""
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS branches (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        address TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT DEFAULT '',
        role TEXT NOT NULL CHECK(role IN ('owner','staff')),
        password_hash TEXT NOT NULL,
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
    CREATE INDEX IF NOT EXISTS idx_users_branch ON users(branch_id);

    CREATE TABLE IF NOT EXISTS password_reset_tokens (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        token TEXT UNIQUE NOT NULL,
        expires_at TEXT NOT NULL,
        used INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS login_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL,
        attempted_at TEXT NOT NULL,
        success INTEGER DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_login_email ON login_attempts(email);

    CREATE TABLE IF NOT EXISTS services (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        duration_minutes INTEGER DEFAULT 30,
        description TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_services_branch ON services(branch_id);

    CREATE TABLE IF NOT EXISTS staff (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        user_id TEXT,
        name TEXT NOT NULL,
        email TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        photo_url TEXT DEFAULT '',
        base_salary REAL DEFAULT 15000,
        specializations TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    CREATE INDEX IF NOT EXISTS idx_staff_branch ON staff(branch_id);

    CREATE TABLE IF NOT EXISTS customers (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT DEFAULT '',
        birthday TEXT,
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers(phone);
    CREATE INDEX IF NOT EXISTS idx_customers_branch ON customers(branch_id);

    CREATE TABLE IF NOT EXISTS appointments (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        customer_id TEXT NOT NULL,
        service_id TEXT NOT NULL,
        staff_id TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending','confirmed','done','cancelled')),
        notes TEXT DEFAULT '',
        payment_method TEXT DEFAULT 'salon',
        booking_ref TEXT UNIQUE,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id),
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (service_id) REFERENCES services(id),
        FOREIGN KEY (staff_id) REFERENCES staff(id)
    );
    CREATE INDEX IF NOT EXISTS idx_appt_branch ON appointments(branch_id);
    CREATE INDEX IF NOT EXISTS idx_appt_start ON appointments(start_time);
    CREATE INDEX IF NOT EXISTS idx_appt_staff ON appointments(staff_id);
    CREATE INDEX IF NOT EXISTS idx_appt_status ON appointments(status);

    CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('income','expense')),
        category TEXT DEFAULT '',
        amount REAL NOT NULL,
        description TEXT DEFAULT '',
        reference_id TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_tx_branch ON transactions(branch_id);
    CREATE INDEX IF NOT EXISTS idx_tx_created ON transactions(created_at);

    CREATE TABLE IF NOT EXISTS stock_items (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        name TEXT NOT NULL,
        quantity REAL DEFAULT 0,
        unit TEXT DEFAULT 'pcs',
        reorder_level REAL DEFAULT 5,
        cost_per_unit REAL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_stock_branch ON stock_items(branch_id);

    CREATE TABLE IF NOT EXISTS stock_usage_log (
        id TEXT PRIMARY KEY,
        stock_id TEXT NOT NULL,
        quantity_used REAL NOT NULL,
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        FOREIGN KEY (stock_id) REFERENCES stock_items(id)
    );

    CREATE TABLE IF NOT EXISTS payments (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        appointment_id TEXT,
        amount REAL NOT NULL,
        method TEXT DEFAULT 'upi',
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending','completed','failed')),
        reference TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id),
        FOREIGN KEY (appointment_id) REFERENCES appointments(id)
    );
    CREATE INDEX IF NOT EXISTS idx_payments_branch ON payments(branch_id);

    CREATE TABLE IF NOT EXISTS notifications (
        id TEXT PRIMARY KEY,
        branch_id TEXT NOT NULL,
        user_id TEXT,
        type TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        link TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id);
    CREATE INDEX IF NOT EXISTS idx_notif_read ON notifications(is_read);

    CREATE TABLE IF NOT EXISTS attendance (
        id TEXT PRIMARY KEY,
        staff_id TEXT NOT NULL,
        branch_id TEXT NOT NULL,
        att_date TEXT NOT NULL,
        status TEXT DEFAULT 'present' CHECK(status IN ('present','absent')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(staff_id, att_date),
        FOREIGN KEY (staff_id) REFERENCES staff(id),
        FOREIGN KEY (branch_id) REFERENCES branches(id)
    );
    CREATE INDEX IF NOT EXISTS idx_att_staff ON attendance(staff_id);

    CREATE TABLE IF NOT EXISTS payroll_advances (
        id TEXT PRIMARY KEY,
        staff_id TEXT NOT NULL,
        amount REAL NOT NULL,
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        FOREIGN KEY (staff_id) REFERENCES staff(id)
    );

    CREATE TABLE IF NOT EXISTS audit_log (
        id TEXT PRIMARY KEY,
        branch_id TEXT,
        user_id TEXT,
        action TEXT NOT NULL,
        entity_type TEXT DEFAULT '',
        entity_id TEXT DEFAULT '',
        details TEXT DEFAULT '',
        created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_audit_branch ON audit_log(branch_id);
    CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);

    CREATE TABLE IF NOT EXISTS service_timers (
        id TEXT PRIMARY KEY,
        appointment_id TEXT NOT NULL,
        started_at TEXT,
        stopped_at TEXT,
        elapsed_seconds INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (appointment_id) REFERENCES appointments(id)
    );
    """)


def _seed_data(cur, app):
    """Seed demo salon with owner, staff, services, sample data."""
    import bcrypt
    from datetime import datetime as dt

    now = _now()
    branch_id = str(uuid.uuid4())
    branch2_id = str(uuid.uuid4())
    owner_id = str(uuid.uuid4())

    pwd = bcrypt.hashpw(b'owner123', bcrypt.gensalt()).decode('utf-8')
    staff_pwd = bcrypt.hashpw(b'staff123', bcrypt.gensalt()).decode('utf-8')

    cur.execute(
        'INSERT INTO branches VALUES (?,?,?,?,?,?,?)',
        (branch_id, 'Glamour Studio — Main', '12 MG Road, Bangalore', '9876543210', 1, now, now),
    )
    cur.execute(
        'INSERT INTO branches VALUES (?,?,?,?,?,?,?)',
        (branch2_id, KORA_BRANCH_NAME, KORA_ADDRESS, KORA_PHONE, 1, now, now),
    )
    _ensure_koramangala_catalog(cur)
    cur.execute(
        'INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?)',
        (owner_id, branch_id, 'Priya Sharma', 'owner@groomit360.demo', '9876543210',
         'owner', pwd, 1, now, now),
    )

    services = [
        ('Haircut — Men', 299, 30),
        ('Haircut — Women', 499, 45),
        ('Beard Trim', 199, 20),
        ('Hair Colour', 1499, 90),
        ('Facial — Classic', 799, 60),
        ('Head Massage', 399, 30),
    ]
    service_ids = []
    for name, price, dur in services:
        sid = str(uuid.uuid4())
        service_ids.append(sid)
        cur.execute(
            'INSERT INTO services VALUES (?,?,?,?,?,?,?,?,?)',
            (sid, branch_id, name, price, dur, '', 1, now, now),
        )

    staff_data = [
        ('Rahul Verma', 'rahul@groomit360.demo', '9000000001', 18000),
        ('Anita Desai', 'anita@groomit360.demo', '9000000002', 20000),
        ('Vikram Singh', 'vikram@groomit360.demo', '9000000003', 17000),
    ]
    staff_ids = []
    for name, email, phone, salary in staff_data:
        sid = str(uuid.uuid4())
        staff_ids.append(sid)
        cur.execute(
            'INSERT INTO staff VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
            (sid, branch_id, None, name, email, phone, '', salary, 'Hair, Beard', 1, now, now),
        )

    # Staff login user
    staff_user_id = str(uuid.uuid4())
    cur.execute(
        'INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?)',
        (staff_user_id, branch_id, 'Rahul Verma', 'staff@groomit360.demo', '9000000001',
         'staff', staff_pwd, 1, now, now),
    )
    cur.execute('UPDATE staff SET user_id=? WHERE id=?', (staff_user_id, staff_ids[0]))

    # Stock
    stock_items = [
        ('Shampoo — Professional', 24, 'bottles', 5, 120),
        ('Hair Colour Tube', 8, 'pcs', 10, 85),
        ('Disposable Cape', 45, 'pcs', 20, 15),
        ('Beard Oil', 3, 'bottles', 5, 200),
    ]
    for name, qty, unit, reorder, cost in stock_items:
        cur.execute(
            'INSERT INTO stock_items VALUES (?,?,?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), branch_id, name, qty, unit, reorder, cost, now, now),
        )

    # Sample customers
    cust_ids = []
    birthdays = ['1990-05-22', '1985-11-08', None, '1992-03-15']
    for i, (name, phone) in enumerate([
        ('Amit Patel', '9100000001'),
        ('Sneha Reddy', '9100000002'),
        ('Karan Mehta', '9100000003'),
        ('Divya Nair', '9100000004'),
    ]):
        cid = str(uuid.uuid4())
        cust_ids.append(cid)
        bday = birthdays[i] if i < len(birthdays) else None
        cur.execute(
            'INSERT INTO customers VALUES (?,?,?,?,?,?,?,?,?)',
            (cid, branch_id, name, phone, '', bday, '', now, now),
        )

    # Sample appointments (today + upcoming)
    today = dt.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    slots = [
        (10, 0, 'confirmed', 0, 0),
        (11, 30, 'pending', 1, 1),
        (14, 0, 'confirmed', 2, 0),
        (16, 0, 'done', 0, 2),
    ]
    for hour, minute, status, cust_i, svc_i in slots:
        start = today.replace(hour=hour, minute=minute)
        end = start + timedelta(minutes=services[svc_i][2] if svc_i < len(services) else 30)
        ref = 'BK' + uuid.uuid4().hex[:8].upper()
        appt_id = str(uuid.uuid4())
        cur.execute(
            'INSERT INTO appointments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (appt_id, branch_id, cust_ids[cust_i], service_ids[svc_i], staff_ids[cust_i % 3],
             start.isoformat(), end.isoformat(), status, '', 'salon', ref, now, now),
        )

    # Transactions (income/expense for charts)
    for day_offset in range(30):
        d = today - timedelta(days=day_offset)
        dstr = d.isoformat()
        cur.execute(
            'INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), branch_id, 'income', 'services',
             2500 + (day_offset * 37) % 1500, f'Daily services {d.date()}', None, dstr, dstr),
        )
        if day_offset % 3 == 0:
            cur.execute(
                'INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',
                (str(uuid.uuid4()), branch_id, 'expense', 'supplies',
                 400 + day_offset * 20, 'Supplies purchase', None, dstr, dstr),
            )

    # Notifications
    notifs = [
        ('new_booking', 'New Booking', 'Amit Patel booked Haircut — Men for tomorrow 10 AM', '/dashboard/appointments'),
        ('low_stock', 'Low Stock Alert', 'Beard Oil is below reorder level (3 left)', '/dashboard/stock'),
        ('staff_absent', 'Staff Absent', 'Vikram Singh marked absent today', '/dashboard/staff'),
        ('payment_received', 'Payment Received', '₹499 received via UPI for booking BK12AB34CD', '/dashboard/finance'),
    ]
    for ntype, title, msg, link in notifs:
        cur.execute(
            'INSERT INTO notifications VALUES (?,?,?,?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), branch_id, owner_id, ntype, title, msg, 0, link, now, now),
        )

    # Attendance this month
    for sid in staff_ids:
        for d in range(1, 23):
            att_date = today.replace(day=min(d, 28)).date().isoformat()
            status = 'absent' if sid == staff_ids[2] and d == 22 else 'present'
            cur.execute(
                'INSERT OR IGNORE INTO attendance VALUES (?,?,?,?,?,?,?)',
                (str(uuid.uuid4()), sid, branch_id, att_date, status, now, now),
            )

    # Audit log sample
    cur.execute(
        'INSERT INTO audit_log VALUES (?,?,?,?,?,?,?,?)',
        (str(uuid.uuid4()), branch_id, owner_id, 'login', 'user', owner_id,
         'Owner logged in', now),
    )


# ---------- Auth helpers ----------

def get_user_by_email(email):
    with db_cursor() as cur:
        cur.execute('SELECT * FROM users WHERE email=? AND is_active=1', (email.lower().strip(),))
        return cur.fetchone()


def get_user_by_id(user_id):
    with db_cursor() as cur:
        cur.execute('SELECT * FROM users WHERE id=?', (user_id,))
        return cur.fetchone()


def create_user(branch_id, name, email, phone, role, password_hash):
    uid = str(uuid.uuid4())
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?)',
            (uid, branch_id, name, email.lower(), phone, role, password_hash, 1, now, now),
        )
    return uid


def record_login_attempt(email, success):
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO login_attempts (email, attempted_at, success) VALUES (?,?,?)',
            (email.lower(), _now(), 1 if success else 0),
        )


def count_failed_logins(email, since_iso):
    with db_cursor() as cur:
        cur.execute(
            'SELECT COUNT(*) FROM login_attempts WHERE email=? AND success=0 AND attempted_at>=?',
            (email.lower(), since_iso),
        )
        return cur.fetchone()[0]


def save_reset_token(user_id, token, expires_at):
    tid = str(uuid.uuid4())
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO password_reset_tokens VALUES (?,?,?,?,?,?)',
            (tid, user_id, token, expires_at, 0, _now()),
        )


def get_reset_token(token):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM password_reset_tokens WHERE token=? AND used=0 AND expires_at>=?',
            (token, _now()),
        )
        return cur.fetchone()


def mark_reset_token_used(token):
    with db_cursor() as cur:
        cur.execute('UPDATE password_reset_tokens SET used=1 WHERE token=?', (token,))


def update_password(user_id, password_hash):
    with db_cursor() as cur:
        cur.execute(
            'UPDATE users SET password_hash=?, updated_at=? WHERE id=?',
            (password_hash, _now(), user_id),
        )


# ---------- Branches ----------

def get_branches(active_only=True):
    with db_cursor() as cur:
        q = 'SELECT * FROM branches'
        if active_only:
            q += ' WHERE is_active=1'
        cur.execute(q + ' ORDER BY name')
        return cur.fetchall()


def get_branch(branch_id):
    with db_cursor() as cur:
        cur.execute('SELECT * FROM branches WHERE id=?', (branch_id,))
        return cur.fetchone()


# ---------- Dashboard stats ----------

def get_quick_stats(branch_id):
    today = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT COUNT(*) FROM appointments
               WHERE branch_id=? AND date(start_time)=? AND status!='cancelled'""",
            (branch_id, today),
        )
        today_appts = cur.fetchone()[0]

        cur.execute(
            """SELECT COALESCE(SUM(amount),0) FROM transactions
               WHERE branch_id=? AND type='income' AND date(created_at)>=?""",
            (branch_id, month_start),
        )
        month_income = cur.fetchone()[0]

        cur.execute(
            """SELECT COALESCE(SUM(amount),0) FROM transactions
               WHERE branch_id=? AND type='expense' AND date(created_at)>=?""",
            (branch_id, month_start),
        )
        month_expense = cur.fetchone()[0]

        cur.execute(
            """SELECT COUNT(*) FROM appointments
               WHERE branch_id=? AND status='pending'""",
            (branch_id,),
        )
        pending = cur.fetchone()[0]

        cur.execute(
            """SELECT COUNT(*) FROM stock_items
               WHERE branch_id=? AND quantity <= reorder_level""",
            (branch_id,),
        )
        low_stock = cur.fetchone()[0]

    return {
        'today_appointments': today_appts,
        'month_income': month_income,
        'month_expense': month_expense,
        'month_profit': month_income - month_expense,
        'pending_bookings': pending,
        'low_stock_count': low_stock,
    }


def get_today_schedule(branch_id):
    today = date.today().isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT a.*, c.name as customer_name, sv.name as service_name,
                      st.name as staff_name, sv.duration_minutes, sv.price
               FROM appointments a
               JOIN customers c ON a.customer_id=c.id
               JOIN services sv ON a.service_id=sv.id
               JOIN staff st ON a.staff_id=st.id
               WHERE a.branch_id=? AND date(a.start_time)=?
               ORDER BY a.start_time""",
            (branch_id, today),
        )
        return cur.fetchall()


def get_birthday_reminders(branch_id):
    """Customers with birthday in next 7 days."""
    today = date.today()
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM customers WHERE branch_id=? AND birthday IS NOT NULL',
            (branch_id,),
        )
        rows = cur.fetchall()
    result = []
    for r in rows:
        if not r['birthday']:
            continue
        try:
            bday = date.fromisoformat(r['birthday'])
            bday_this_year = bday.replace(year=today.year)
            if bday_this_year < today:
                bday_this_year = bday.replace(year=today.year + 1)
            days_until = (bday_this_year - today).days
            if 0 <= days_until <= 7:
                result.append(dict(r))
        except ValueError:
            pass
    return result


# ---------- Finance ----------

def add_transaction(branch_id, tx_type, amount, category, description, reference_id=None):
    tid = str(uuid.uuid4())
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',
            (tid, branch_id, tx_type, category, amount, description, reference_id, now, now),
        )
    return tid


def get_transactions(branch_id, tx_type=None, date_from=None, date_to=None, sort='date_desc'):
    q = 'SELECT * FROM transactions WHERE branch_id=?'
    params = [branch_id]
    if tx_type:
        q += ' AND type=?'
        params.append(tx_type)
    if date_from:
        q += ' AND date(created_at)>=?'
        params.append(date_from)
    if date_to:
        q += ' AND date(created_at)<=?'
        params.append(date_to)
    order = {
        'date_desc': 'created_at DESC',
        'date_asc': 'created_at ASC',
        'amount_desc': 'amount DESC',
        'amount_asc': 'amount ASC',
    }.get(sort, 'created_at DESC')
    q += f' ORDER BY {order}'
    with db_cursor() as cur:
        cur.execute(q, params)
        return cur.fetchall()


def get_monthly_pl(branch_id, months=6):
    with db_cursor() as cur:
        cur.execute(
            """SELECT strftime('%Y-%m', created_at) as month,
                      SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
                      SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
               FROM transactions WHERE branch_id=?
               GROUP BY month ORDER BY month DESC LIMIT ?""",
            (branch_id, months),
        )
        rows = cur.fetchall()
    return [dict(r) for r in reversed(rows)]


def get_revenue_expense_series(branch_id, days=30):
    with db_cursor() as cur:
        cur.execute(
            """SELECT date(created_at) as day,
                      SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
                      SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
               FROM transactions WHERE branch_id=?
                 AND date(created_at) >= date('now', ?)
               GROUP BY day ORDER BY day""",
            (branch_id, f'-{days} days'),
        )
        return [dict(r) for r in cur.fetchall()]


def get_top_services_month(branch_id, limit=3):
    month_start = date.today().replace(day=1).isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT sv.name, COUNT(*) as bookings, SUM(sv.price) as revenue
               FROM appointments a
               JOIN services sv ON a.service_id=sv.id
               WHERE a.branch_id=? AND a.status='done' AND date(a.start_time)>=?
               GROUP BY sv.id ORDER BY revenue DESC LIMIT ?""",
            (branch_id, month_start, limit),
        )
        return cur.fetchall()


# ---------- Appointments ----------

def get_appointments(branch_id, status=None, staff_id=None, service_id=None,
                     date_from=None, date_to=None, search=None, sort='start_time'):
    q = """SELECT a.*, c.name as customer_name, c.phone as customer_phone,
                  sv.name as service_name, sv.price, sv.duration_minutes,
                  st.name as staff_name
           FROM appointments a
           JOIN customers c ON a.customer_id=c.id
           JOIN services sv ON a.service_id=sv.id
           JOIN staff st ON a.staff_id=st.id
           WHERE a.branch_id=?"""
    params = [branch_id]
    if status and status != 'all':
        q += ' AND a.status=?'
        params.append(status)
    if staff_id:
        q += ' AND a.staff_id=?'
        params.append(staff_id)
    if service_id:
        q += ' AND a.service_id=?'
        params.append(service_id)
    if date_from:
        q += ' AND date(a.start_time)>=?'
        params.append(date_from)
    if date_to:
        q += ' AND date(a.start_time)<=?'
        params.append(date_to)
    if search:
        q += ' AND (c.name LIKE ? OR c.phone LIKE ? OR a.booking_ref LIKE ?)'
        s = f'%{search}%'
        params.extend([s, s, s])
    order = {'start_time': 'a.start_time', 'date': 'a.start_time DESC',
             'name': 'c.name'}.get(sort, 'a.start_time')
    q += f' ORDER BY {order}'
    with db_cursor() as cur:
        cur.execute(q, params)
        return cur.fetchall()


def get_appointment(appt_id, branch_id=None):
    with db_cursor() as cur:
        q = """SELECT a.*, c.name as customer_name, c.phone, c.email,
                      sv.name as service_name, sv.price, sv.duration_minutes,
                      st.name as staff_name
               FROM appointments a
               JOIN customers c ON a.customer_id=c.id
               JOIN services sv ON a.service_id=sv.id
               JOIN staff st ON a.staff_id=st.id
               WHERE a.id=?"""
        params = [appt_id]
        if branch_id:
            q += ' AND a.branch_id=?'
            params.append(branch_id)
        cur.execute(q, params)
        return cur.fetchone()


def _transaction_exists(branch_id, reference_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT 1 FROM transactions WHERE branch_id=? AND reference_id=? LIMIT 1',
            (branch_id, reference_id),
        )
        return cur.fetchone() is not None


def update_appointment_status(appt_id, status, branch_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT status, service_id FROM appointments WHERE id=? AND branch_id=?',
            (appt_id, branch_id),
        )
        current = cur.fetchone()
        if not current:
            return False
        old_status = current['status']
        cur.execute(
            'UPDATE appointments SET status=?, updated_at=? WHERE id=? AND branch_id=?',
            (status, _now(), appt_id, branch_id),
        )
    if status == 'done' and old_status != 'done':
        with db_cursor() as cur:
            cur.execute(
                'SELECT sv.price FROM appointments a JOIN services sv ON a.service_id=sv.id WHERE a.id=?',
                (appt_id,),
            )
            row = cur.fetchone()
        if row and not _transaction_exists(branch_id, appt_id):
            add_transaction(
                branch_id, 'income', row['price'], 'services',
                f'Appointment {appt_id} completed', appt_id,
            )
    return True


def get_booked_slots(branch_id, staff_id, day_str):
    with db_cursor() as cur:
        cur.execute(
            """SELECT start_time, end_time FROM appointments
               WHERE branch_id=? AND staff_id=? AND date(start_time)=?
                 AND status NOT IN ('cancelled')""",
            (branch_id, staff_id, day_str),
        )
        return cur.fetchall()


def create_appointment(branch_id, customer_id, service_id, staff_id, start_time, end_time,
                       status='pending', payment_method='salon', notes=''):
    """Create appointment; returns (None, None) if slot conflict (atomic check)."""
    if not branch_entities_valid(branch_id, service_id=service_id, staff_id=staff_id):
        return None, None
    appt_id = str(uuid.uuid4())
    ref = 'BK' + uuid.uuid4().hex[:8].upper()
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            """SELECT COUNT(*) FROM appointments
               WHERE branch_id=? AND staff_id=? AND status NOT IN ('cancelled')
                 AND start_time < ? AND end_time > ?""",
            (branch_id, staff_id, end_time, start_time),
        )
        if cur.fetchone()[0] > 0:
            return None, None
        cur.execute(
            'INSERT INTO appointments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (appt_id, branch_id, customer_id, service_id, staff_id,
             start_time, end_time, status, notes, payment_method, ref, now, now),
        )
    return appt_id, ref


def staff_available_at(branch_id, service_id, start_iso, end_iso):
    """Return staff not double-booked for slot."""
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM staff WHERE branch_id=? AND is_active=1', (branch_id,),
        )
        all_staff = cur.fetchall()
    available = []
    for s in all_staff:
        with db_cursor() as cur:
            cur.execute(
                """SELECT COUNT(*) FROM appointments
                   WHERE staff_id=? AND status NOT IN ('cancelled')
                     AND start_time < ? AND end_time > ?""",
                (s['id'], end_iso, start_iso),
            )
            if cur.fetchone()[0] == 0:
                available.append(s)
    return available


# ---------- Services / Staff / Stock ----------

def get_services(branch_id, active_only=True):
    with db_cursor() as cur:
        q = 'SELECT * FROM services WHERE branch_id=?'
        if active_only:
            q += ' AND is_active=1'
        cur.execute(q + ' ORDER BY name', (branch_id,))
        return cur.fetchall()


def get_staff_list(branch_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM staff WHERE branch_id=? AND is_active=1 ORDER BY name',
            (branch_id,),
        )
        return cur.fetchall()


def get_staff_member(staff_id, branch_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM staff WHERE id=? AND branch_id=? AND is_active=1',
            (staff_id, branch_id),
        )
        return cur.fetchone()


def branch_entities_valid(branch_id, service_id=None, staff_id=None):
    """Ensure service/staff belong to the branch (booking and form tamper guard)."""
    with db_cursor() as cur:
        if service_id:
            cur.execute(
                'SELECT 1 FROM services WHERE id=? AND branch_id=? AND is_active=1',
                (service_id, branch_id),
            )
            if not cur.fetchone():
                return False
        if staff_id:
            cur.execute(
                'SELECT 1 FROM staff WHERE id=? AND branch_id=? AND is_active=1',
                (staff_id, branch_id),
            )
            if not cur.fetchone():
                return False
    return True


def get_stock_items(branch_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM stock_items WHERE branch_id=? ORDER BY name',
            (branch_id,),
        )
        return cur.fetchall()


def get_stock_item(item_id, branch_id):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM stock_items WHERE id=? AND branch_id=?',
            (item_id, branch_id),
        )
        return cur.fetchone()


def save_stock_item(branch_id, item_id, name, quantity, unit, reorder_level, cost):
    now = _now()
    with db_cursor() as cur:
        if item_id:
            cur.execute(
                """UPDATE stock_items SET name=?, quantity=?, unit=?,
                   reorder_level=?, cost_per_unit=?, updated_at=? WHERE id=? AND branch_id=?""",
                (name, quantity, unit, reorder_level, cost, now, item_id, branch_id),
            )
        else:
            item_id = str(uuid.uuid4())
            cur.execute(
                'INSERT INTO stock_items VALUES (?,?,?,?,?,?,?,?,?)',
                (item_id, branch_id, name, quantity, unit, reorder_level, cost, now, now),
            )
    return item_id


def delete_stock_item(item_id, branch_id):
    with db_cursor() as cur:
        cur.execute('DELETE FROM stock_usage_log WHERE stock_id=?', (item_id,))
        cur.execute('DELETE FROM stock_items WHERE id=? AND branch_id=?', (item_id, branch_id))


def log_stock_usage(stock_id, qty, notes='', branch_id=None):
    """Deduct stock; returns False if item missing, wrong branch, or insufficient qty."""
    if qty <= 0:
        return False
    with db_cursor() as cur:
        cur.execute('SELECT quantity, branch_id FROM stock_items WHERE id=?', (stock_id,))
        row = cur.fetchone()
        if not row:
            return False
        if branch_id and row['branch_id'] != branch_id:
            return False
        if row['quantity'] < qty:
            return False
        cur.execute(
            'UPDATE stock_items SET quantity=quantity-?, updated_at=? WHERE id=?',
            (qty, _now(), stock_id),
        )
        cur.execute(
            'INSERT INTO stock_usage_log VALUES (?,?,?,?,?)',
            (str(uuid.uuid4()), stock_id, qty, notes, _now()),
        )
    return True


def get_stock_usage_history(branch_id, limit=50):
    with db_cursor() as cur:
        cur.execute(
            """SELECT l.*, s.name as item_name FROM stock_usage_log l
               JOIN stock_items s ON l.stock_id=s.id
               WHERE s.branch_id=? ORDER BY l.created_at DESC LIMIT ?""",
            (branch_id, limit),
        )
        return cur.fetchall()


# ---------- Customers & booking ----------

def get_or_create_customer(branch_id, name, phone, email=''):
    phone = phone.strip()
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM customers WHERE branch_id=? AND phone=?',
            (branch_id, phone),
        )
        row = cur.fetchone()
        if row:
            return row['id']
        cid = str(uuid.uuid4())
        now = _now()
        cur.execute(
            'INSERT INTO customers VALUES (?,?,?,?,?,?,?,?,?)',
            (cid, branch_id, name, phone, email, None, '', now, now),
        )
    return cid


# ---------- Notifications ----------

def get_notifications(user_id, branch_id, unread_only=False):
    with db_cursor() as cur:
        q = 'SELECT * FROM notifications WHERE branch_id=? AND (user_id=? OR user_id IS NULL)'
        params = [branch_id, user_id]
        if unread_only:
            q += ' AND is_read=0'
        cur.execute(q + ' ORDER BY created_at DESC LIMIT 50', params)
        return cur.fetchall()


def count_unread_notifications(user_id, branch_id):
    with db_cursor() as cur:
        cur.execute(
            """SELECT COUNT(*) FROM notifications
               WHERE branch_id=? AND (user_id=? OR user_id IS NULL) AND is_read=0""",
            (branch_id, user_id),
        )
        return cur.fetchone()[0]


def mark_notification_read(notif_id, user_id, branch_id):
    with db_cursor() as cur:
        cur.execute(
            """UPDATE notifications SET is_read=1, updated_at=?
               WHERE id=? AND branch_id=? AND (user_id=? OR user_id IS NULL)""",
            (_now(), notif_id, branch_id, user_id),
        )
        return cur.rowcount > 0


def mark_all_notifications_read(user_id, branch_id):
    with db_cursor() as cur:
        cur.execute(
            """UPDATE notifications SET is_read=1, updated_at=?
               WHERE branch_id=? AND (user_id=? OR user_id IS NULL)""",
            (_now(), branch_id, user_id),
        )


def get_branch_owner_id(branch_id):
    with db_cursor() as cur:
        cur.execute(
            """SELECT id FROM users WHERE branch_id=? AND role='owner'
               AND is_active=1 ORDER BY created_at LIMIT 1""",
            (branch_id,),
        )
        row = cur.fetchone()
        return row['id'] if row else None


def create_notification(branch_id, ntype, title, message, user_id=None, link=''):
    nid = str(uuid.uuid4())
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO notifications VALUES (?,?,?,?,?,?,?,?,?,?)',
            (nid, branch_id, user_id, ntype, title, message, 0, link, now, now),
        )
    return nid


# ---------- Attendance & payroll ----------

def set_attendance(staff_id, branch_id, att_date, status):
    if not get_staff_member(staff_id, branch_id):
        return False
    aid = str(uuid.uuid4())
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO attendance (id, staff_id, branch_id, att_date, status, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(staff_id, att_date) DO UPDATE SET status=?, updated_at=?""",
            (aid, staff_id, branch_id, att_date, status, now, now, status, now),
        )
    return True


def get_attendance_month(branch_id, year, month):
    with db_cursor() as cur:
        cur.execute(
            """SELECT a.*, s.name as staff_name, s.base_salary
               FROM attendance a JOIN staff s ON a.staff_id=s.id
               WHERE a.branch_id=? AND strftime('%Y', a.att_date)=?
                 AND strftime('%m', a.att_date)=?
               ORDER BY a.att_date, s.name""",
            (branch_id, str(year), f'{month:02d}'),
        )
        return cur.fetchall()


def get_staff_payroll_summary(staff_id, branch_id, year, month):
    with db_cursor() as cur:
        cur.execute(
            'SELECT * FROM staff WHERE id=? AND branch_id=? AND is_active=1',
            (staff_id, branch_id),
        )
        staff = cur.fetchone()
        cur.execute(
            """SELECT COUNT(*) FROM attendance
               WHERE staff_id=? AND status='present'
                 AND strftime('%Y', att_date)=? AND strftime('%m', att_date)=?""",
            (staff_id, str(year), f'{month:02d}'),
        )
        present_days = cur.fetchone()[0]
        cur.execute(
            'SELECT COALESCE(SUM(amount),0) FROM payroll_advances WHERE staff_id=?',
            (staff_id,),
        )
        advances = cur.fetchone()[0]
    if not staff:
        return None
    # Pro-rate salary by attendance (assume 26 working days)
    earned = (staff['base_salary'] / 26) * present_days
    net = max(0, earned - advances)
    return {
        'staff': dict(staff),
        'present_days': present_days,
        'gross': round(earned, 2),
        'advances': advances,
        'net': round(net, 2),
    }


def add_payroll_advance(staff_id, branch_id, amount, notes=''):
    if not get_staff_member(staff_id, branch_id):
        return False
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO payroll_advances VALUES (?,?,?,?,?)',
            (str(uuid.uuid4()), staff_id, amount, notes, _now()),
        )
    return True


# ---------- Reports ----------

def get_daily_sales(branch_id, day_str=None):
    """Daily revenue from ledger (transactions); appointment count is separate."""
    day_str = day_str or date.today().isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT COUNT(*) as count FROM appointments
               WHERE branch_id=? AND date(start_time)=? AND status='done'""",
            (branch_id, day_str),
        )
        done_count = cur.fetchone()[0]
        cur.execute(
            """SELECT COALESCE(SUM(amount),0) FROM transactions
               WHERE branch_id=? AND type='income' AND date(created_at)=?""",
            (branch_id, day_str),
        )
        tx_income = cur.fetchone()[0]
    return {
        'appointments': {'count': done_count},
        'transactions': tx_income,
        'total': tx_income,
    }


def slot_has_conflict(branch_id, staff_id, start_iso, end_iso):
    with db_cursor() as cur:
        cur.execute(
            """SELECT COUNT(*) FROM appointments
               WHERE branch_id=? AND staff_id=? AND status NOT IN ('cancelled')
                 AND start_time < ? AND end_time > ?""",
            (branch_id, staff_id, end_iso, start_iso),
        )
        return cur.fetchone()[0] > 0


def get_best_staff_month(branch_id):
    month_start = date.today().replace(day=1).isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT st.name, COUNT(*) as completed
               FROM appointments a JOIN staff st ON a.staff_id=st.id
               WHERE a.branch_id=? AND a.status='done' AND date(a.start_time)>=?
               GROUP BY st.id ORDER BY completed DESC LIMIT 1""",
            (branch_id, month_start),
        )
        return cur.fetchone()


def get_most_booked_service(branch_id):
    month_start = date.today().replace(day=1).isoformat()
    with db_cursor() as cur:
        cur.execute(
            """SELECT sv.name, COUNT(*) as cnt
               FROM appointments a JOIN services sv ON a.service_id=sv.id
               WHERE a.branch_id=? AND date(a.start_time)>=?
               GROUP BY sv.id ORDER BY cnt DESC LIMIT 1""",
            (branch_id, month_start),
        )
        return cur.fetchone()


def get_weekly_revenue(branch_id):
    with db_cursor() as cur:
        cur.execute(
            """SELECT strftime('%W', created_at) as week,
                      SUM(amount) as revenue
               FROM transactions WHERE branch_id=? AND type='income'
                 AND date(created_at) >= date('now', '-8 weeks')
               GROUP BY week ORDER BY week""",
            (branch_id,),
        )
        return cur.fetchall()


# ---------- Payments ----------

def create_payment(branch_id, appointment_id, amount, method, status='completed'):
    pid = str(uuid.uuid4())
    now = _now()
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO payments VALUES (?,?,?,?,?,?,?,?,?)',
            (pid, branch_id, appointment_id, amount, method, status, '', now, now),
        )
    owner_id = get_branch_owner_id(branch_id)
    create_notification(
        branch_id, 'payment_received', 'Payment Received',
        f'₹{amount:.0f} received via {method.upper()}',
        user_id=owner_id, link='/dashboard/finance',
    )
    return pid


# ---------- Audit ----------

def audit_log(branch_id, user_id, action, entity_type='', entity_id='', details=''):
    with db_cursor() as cur:
        cur.execute(
            'INSERT INTO audit_log VALUES (?,?,?,?,?,?,?,?)',
            (str(uuid.uuid4()), branch_id, user_id, action, entity_type, entity_id, details, _now()),
        )


# ---------- Global search ----------

def global_search(branch_id, query):
    q = f'%{query}%'
    results = {'appointments': [], 'customers': [], 'staff': [], 'stock': []}
    with db_cursor() as cur:
        cur.execute(
            """SELECT a.id, a.booking_ref, c.name, a.start_time
               FROM appointments a JOIN customers c ON a.customer_id=c.id
               WHERE a.branch_id=? AND (c.name LIKE ? OR a.booking_ref LIKE ?) LIMIT 10""",
            (branch_id, q, q),
        )
        results['appointments'] = [dict(r) for r in cur.fetchall()]
        cur.execute(
            'SELECT id, name, phone FROM customers WHERE branch_id=? AND (name LIKE ? OR phone LIKE ?) LIMIT 10',
            (branch_id, q, q),
        )
        results['customers'] = [dict(r) for r in cur.fetchall()]
        cur.execute(
            'SELECT id, name FROM staff WHERE branch_id=? AND name LIKE ? LIMIT 10',
            (branch_id, q),
        )
        results['staff'] = [dict(r) for r in cur.fetchall()]
        cur.execute(
            'SELECT id, name FROM stock_items WHERE branch_id=? AND name LIKE ? LIMIT 10',
            (branch_id, q),
        )
        results['stock'] = [dict(r) for r in cur.fetchall()]
    return results


# ---------- Service timer ----------

def get_or_start_timer(appointment_id, branch_id):
    if not get_appointment(appointment_id, branch_id):
        return None
    with db_cursor() as cur:
        cur.execute('SELECT * FROM service_timers WHERE appointment_id=?', (appointment_id,))
        t = cur.fetchone()
        if t:
            return dict(t)
        tid = str(uuid.uuid4())
        now = _now()
        cur.execute(
            'INSERT INTO service_timers VALUES (?,?,?,?,?,?)',
            (tid, appointment_id, now, None, 0, now),
        )
        cur.execute('SELECT * FROM service_timers WHERE appointment_id=?', (appointment_id,))
        t = cur.fetchone()
    return dict(t) if t else {}


def stop_timer(appointment_id, branch_id):
    if not get_appointment(appointment_id, branch_id):
        return None
    with db_cursor() as cur:
        cur.execute('SELECT * FROM service_timers WHERE appointment_id=?', (appointment_id,))
        t = cur.fetchone()
        if t and not t['stopped_at']:
            from datetime import datetime as dt
            started = dt.fromisoformat(t['started_at'])
            elapsed = int((dt.utcnow() - started).total_seconds())
            cur.execute(
                'UPDATE service_timers SET stopped_at=?, elapsed_seconds=? WHERE appointment_id=?',
                (_now(), elapsed, appointment_id),
            )
            return elapsed
    return 0
