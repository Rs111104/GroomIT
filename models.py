"""GroomIT360 Database Models"""
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
from enum import Enum


class AppointmentStatus(str, Enum):
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    NO_SHOW = 'no_show'


class PaymentStatus(str, Enum):
    PENDING = 'pending'
    COMPLETED = 'completed'
    FAILED = 'failed'
    REFUNDED = 'refunded'


class UserRole(str, Enum):
    OWNER = 'owner'
    MANAGER = 'manager'
    STAFF = 'staff'


class TransactionType(str, Enum):
    INCOME_APPOINTMENT = 'income_appointment'
    INCOME_PROMOTION = 'income_promotion'
    EXPENSE_INVENTORY = 'expense_inventory'
    EXPENSE_PAYROLL = 'expense_payroll'
    REFUND = 'refund'


class Salon:
    def __init__(self, id, name, email, phone, city='', is_active=True, created_at=None):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.city = city
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class User:
    def __init__(self, id, salon_id, name, email, phone, role=UserRole.STAFF, password_hash=None, is_active=True, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.name = name
        self.email = email
        self.phone = phone
        self.role = role
        self.password_hash = password_hash
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class Service:
    def __init__(self, id, salon_id, name, price_in_paise, duration_minutes=30, description='', is_active=True, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.name = name
        self.price_in_paise = price_in_paise  # Integer, no floating point
        self.duration_minutes = duration_minutes
        self.description = description
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class StaffMember:
    def __init__(self, id, salon_id, name, email, phone, specializations='', is_active=True, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.name = name
        self.email = email
        self.phone = phone
        self.specializations = specializations
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class Customer:
    def __init__(self, id, salon_id, name, phone, email='', created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.name = name
        self.phone = phone
        self.email = email
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class Appointment:
    def __init__(self, id, salon_id, customer_id, service_id, staff_id, start_time, 
                 status=AppointmentStatus.PENDING, notes='', reminders_sent=False, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.customer_id = customer_id
        self.service_id = service_id
        self.staff_id = staff_id
        self.start_time = start_time
        self.status = status
        self.notes = notes
        self.reminders_sent = reminders_sent
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    @property
    def end_time(self):
        """End time calculated from service duration (set in actual DB query)"""
        return None  # Populated from service duration


class Payment:
    def __init__(self, id, salon_id, appointment_id, amount_in_paise, status=PaymentStatus.PENDING, 
                 razorpay_order_id=None, razorpay_payment_id=None, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.appointment_id = appointment_id
        self.amount_in_paise = amount_in_paise
        self.status = status
        self.razorpay_order_id = razorpay_order_id
        self.razorpay_payment_id = razorpay_payment_id
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = datetime.utcnow()


class Transaction:
    def __init__(self, id, salon_id, type, amount_in_paise, description='', reference_id=None, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.type = type
        self.amount_in_paise = amount_in_paise
        self.description = description
        self.reference_id = reference_id
        self.created_at = created_at or datetime.utcnow()


class ChatSession:
    def __init__(self, id, salon_id, customer_id, created_at=None):
        self.id = id
        self.salon_id = salon_id
        self.customer_id = customer_id
        self.created_at = created_at or datetime.utcnow()
        self.last_message_at = datetime.utcnow()


class ChatMessage:
    def __init__(self, id, session_id, role, message, intent=None, extracted_entity=None, created_at=None):
        self.id = id
        self.session_id = session_id
        self.role = role  # role string, e.g. 'user' or 'agent'
        self.message = message
        self.intent = intent
        self.extracted_entity = extracted_entity
        self.created_at = created_at or datetime.utcnow()
