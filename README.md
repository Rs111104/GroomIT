# GroomIT360 - Salon & Grooming Management Platform

A production-grade SaaS platform for salon and grooming business owners to manage appointments, staff, inventory, finances, and customers all in one place.

<!-- Badges: replace <owner>/<repo> with your GitHub repository -->
![CI](https://github.com/<owner>/<repo>/actions/workflows/ci.yml/badge.svg)
![coverage](https://img.shields.io/badge/coverage-unknown-lightgrey.svg)
![license](https://img.shields.io/badge/license-MIT-green.svg)

## 🎯 Key Features

### For Customers
- **Conversational Booking**: Natural language chat interface to book services
- **Multi-Language Support**: English, Hindi, Tamil, Telugu, Kannada, Malayalam
- **Easy Rescheduling**: Change appointments anytime
- **Secure Payments**: Razorpay integration for safe transactions
- **Automated Reminders**: SMS/Email reminders 24h and 1h before appointment + follow-up
- **Promotions & Discounts**: Receive special offers personalized to you

### For Salon Owners
- **Unified Dashboard**: See everything at a glance - appointments, revenue, staff, inventory
- **Appointment Management**: View, create, reschedule, and cancel appointments
- **Financial Tracking**: Real-time income and expense tracking with P&L reports
- **Staff Management**: Manage staff schedules, track attendance, calculate payroll
- **Inventory Control**: Track consumables, automate low-stock alerts, record restocks
- **Customer Relationship**: Customer history, preferences, rebooking encouragement
- **Promotions Engine**: Create and send offers to drive rebookings
- **Reports & Analytics**: Daily revenue, staff performance, service popularity

---

## 🚀 Quick Start (Flask — production path)

```powershell
cd groooomit
python -m pip install -r requirements.txt
copy .env.flask.example .env
python run_flask.py
```

Open **http://127.0.0.1:5000**

| Role  | Email                    | Password  |
|-------|--------------------------|-----------|
| Owner | owner@groomit360.demo    | owner123  |
| Staff | staff@groomit360.demo    | staff123  |

```powershell
python -m pytest tests/ -q
```

Full Flask setup, deployment, and API notes: **[FLASK_README.md](./FLASK_README.md)**

> **Legacy stack (deprecated):** `backend/` (Node/Express), `frontend/` (React/Vite), and `docker-compose.yml` describe an older PostgreSQL + Redis architecture. They are kept for reference only — do not use them for new work unless you are explicitly maintaining that stack. See [backend/README.md](./backend/README.md) and [frontend/README.md](./frontend/README.md).

---

## 📋 Technology Stack (active)

- **Flask 3** — web app, sessions, CSRF
- **Jinja2** — owner dashboard and public booking UI
- **SQLite** — database (`data/groomit360.db`, auto-seeded on first run)
- **Vanilla JS/CSS** — `static/`; Chart.js via CDN on dashboard
- **bcrypt** — password hashing; Flask-WTF CSRF on forms

### Legacy (not maintained as production)

Node 20, Express, React 18, PostgreSQL, Redis, Docker Compose — see `backend/`, `frontend/`, [docs/SETUP.md](./docs/SETUP.md) for historical docs only.

---

## 📊 Data Model Highlights

### Financial Accuracy
- All monetary values stored as **integers** (paise, not rupees) to avoid floating-point errors
- Immutable transaction log for audit trail
- Atomic operations for payment + appointment confirmation

### Appointment Management
- Staff cannot be double-booked (unique constraint)
- Status machine: pending → confirmed → in_progress → completed
- Automatic refund processing on cancellation
- Available slot calculation considering service duration

### Chat & Booking
- Conversation state persistence across sessions
- NLU (Natural Language Understanding) intent detection
- Automatic service/date/time extraction
- Multi-language support built-in

### Staff & Payroll
- Flexible commission-based compensation
- Monthly payroll calculation with bonuses/deductions
- Attendance tracking
- Automatic expense recording

---

## 🔒 Security

- ✅ Passwords hashed with bcrypt (12 rounds)
- ✅ JWT tokens with expiry
- ✅ RBAC (Role-Based Access Control)
- ✅ Razorpay webhook signature verification (always!)
- ✅ Rate limiting on API endpoints
- ✅ Parameterized queries (no SQL injection)
- ✅ HTTPS enforced in production
- ✅ Environment variables for secrets

---

## 📁 Project Structure

```
groooomit/
├── app.py, run_flask.py, wsgi.py   # Flask app entry
├── db.py, config.py, utils.py      # SQLite, seed, auth helpers
├── blueprints/                     # auth, dashboard, booking, api routes
├── templates/, static/             # Jinja2 UI + CSS/JS
├── tests/test_smoke.py             # pytest (Flask test client)
├── FLASK_README.md                 # Detailed Flask docs
├── backend/                        # LEGACY Node API (see backend/README.md)
├── frontend/                       # LEGACY React SPA (see frontend/README.md)
└── docker-compose.yml              # LEGACY full stack — not Flask quick-start
```

---

## 🌐 API Endpoints

All endpoints require JWT authentication (except `/auth/register` and `/auth/login`).

### Authentication
```
POST   /auth/register           - Register new salon owner
POST   /auth/login              - Login and get token
GET    /auth/me                 - Get current user
POST   /auth/logout             - Logout
```

### Appointments
```
GET    /bookings                - List appointments (filtered)
POST   /bookings                - Create appointment
GET    /bookings/:id            - Get appointment details
PUT    /bookings/:id            - Update appointment
POST   /bookings/:id/cancel     - Cancel appointment
GET    /bookings/stats/today    - Today's stats
```

### Chat (Conversational Booking)
```
POST   /bookings/chat/start     - Start chat session
POST   /bookings/chat/message   - Send message (NLU processing)
```

### Payments
```
POST   /payments/initiate       - Create Razorpay order
POST   /payments/verify         - Verify payment signature
POST   /payments/webhook        - Razorpay webhook (auto-called)
POST   /payments/refund         - Refund payment
GET    /payments/:id/status     - Check payment status
```

### Financial Reports
```
GET    /financials/dashboard    - Overview (today/month/year revenue, top services)
GET    /financials/transactions - Transaction log (filters: type, date range)
GET    /financials/report/:range - P&L report (today/week/month/quarter/year)
GET    /financials/daily-chart  - Daily revenue for 30 days
GET    /financials/expense-breakdown - Expense distribution by category
GET    /financials/staff-earnings - Staff commission report
```

---

## 🛠️ Development Workflow

1. Change routes in `blueprints/`, queries in `db.py`, templates in `templates/`.
2. Run `python -m pytest tests/ -q` before committing.
3. Deploy with Waitress/Gunicorn per [FLASK_README.md](./FLASK_README.md) (not legacy `docker-compose` unless you maintain the Node stack).

---

## 📈 Performance

- **Database**: Indexed queries on frequently accessed columns (salon_id, staff_id, appointment date)
- **Caching**: Redis caches services, staff, and salon settings
- **Connection Pooling**: Database uses connection pooling
- **Async Processing**: Reminders and email sent via Bull job queue
- **Frontend**: Code splitting, lazy loading, tree shaking with Vite

---

## 📞 Support

For issues, questions, or feature requests:
1. See [FLASK_README.md](./FLASK_README.md) and [OPERATIONS_GUIDE.md](./OPERATIONS_GUIDE.md)
2. Review [ARCHITECTURE.md](./ARCHITECTURE.md) for design context
3. Run `python -m pytest tests/ -q` to verify the Flask app

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](./docs/LICENSE) file for details.

## Contributing
See [CONTRIBUTING.md](./docs/CONTRIBUTING.md) for contribution guidelines and test instructions.
Proprietary - All rights reserved

---

## 🎉 What Makes This Production-Ready

✅ **Complete End-to-End**: Customer booking → Payment → Confirmation → Reminder → Payroll  
✅ **No Placeholder Code**: Every feature fully implemented with error handling  
✅ **Database Integrity**: Foreign keys, constraints, unique indexes, immutable audit trail  
✅ **Financial Accuracy**: All money as integers, transactional consistency  
✅ **Security**: Auth, RBAC, webhook verification, rate limiting  
✅ **Error Handling**: Graceful failures, retry logic, comprehensive logging  
✅ **Easy Setup**: One Docker command to start, under 5 minutes  
✅ **Tested**: Unit tests for critical paths (booking, payment, financial)  
✅ **Documented**: Architecture, API, setup, troubleshooting  
✅ **Scalable**: Horizontally scalable backend, separate frontend build  

---

## 🚀 Deployment Checklist

- [ ] Set up production PostgreSQL database
- [ ] Set up production Redis instance
- [ ] Configure Razorpay production keys
- [ ] Set JWT_SECRET to strong random value
- [ ] Set up email service (SendGrid)
- [ ] Set up SMS service (Twilio)
- [ ] Enable HTTPS/SSL certificate
- [ ] Set up database backups
- [ ] Configure CDN for frontend assets
- [ ] Set up monitoring (Sentry, DataDog)
- [ ] Configure Docker registries
- [ ] Set up CI/CD pipeline (GitHub Actions, GitLab CI)

---

Ready to launch your salon's digital transformation? 🎊
