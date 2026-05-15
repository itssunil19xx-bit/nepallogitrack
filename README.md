# nepellogitrack
NepalLogiTrack – A logistics tracking platform connecting shippers and freight forwarders. Manage shipments, quotes, invoices, and real‑time tracking with role‑based access (shipper/forwarder/admin).

# NepalLogiTrack – Logistics & Shipment Tracking System

NepalLogiTrack is a web‑based platform that streamlines freight forwarding and shipment management. It connects shippers and forwarders, automates quoting, tracks shipments in real time, handles invoicing, and provides analytics – all with role‑based access control.

## Core Features

- **User Management** – Registration, verification, roles (shipper/forwarder/admin), and profiles.
- **Shipment Management** – Create, assign, track shipments with detailed cargo information (weight, volume, HS code). Each shipment gets a unique tracking number.
- **Real‑time Tracking** – Immutable location/status updates with timestamps and geolocation.
- **Quote & Pricing** – Shipper requests quotes; forwarders respond with dynamic pricing (base rate + surcharges). Quotes expire after validity date.
- **Invoicing & Payments** – Generate invoices per shipment, itemised line items, track payments (credit card, bank transfer, Nagarik App, cash).
- **Document Management** – Upload invoices, packing lists, bills of lading, customs documents per shipment.
- **Notifications** – In‑app notifications for status changes, payments, quotes, and alerts.
- **Analytics & Reporting** – Daily shipment analytics, forwarder performance metrics (on‑time delivery rate, avg delivery time, satisfaction score).

## Technology Stack

- **Backend:** Django 5.0, Django REST Framework (DRF)
- **Database:** PostgreSQL (with psycopg2)
- **Authentication:** JWT (djangorestframework‑simplejwt) + django‑allauth
- **File Storage:** AWS S3 (via django‑storages)
- **Background Tasks:** Celery + Redis
- **API Documentation:** drf‑spectacular (OpenAPI)
- **CORS:** django‑cors‑headers
- **Environment Variables:** python‑decouple
- **Production Server:** Gunicorn + WhiteNoise

## Data Model Highlights

The system is built around these core entities (see full ERD in repository):

- User & UserProfile
- Shipment, ShipmentItem, ShipmentTracking, ShipmentDocument
- QuoteRequest & Quote
- Invoice, InvoiceItem, Payment
- Notification
- ShipmentAnalytics & PerformanceMetrics

## Business Rules

- Only verified users can create shipments.
- Forwarders see only shipments assigned to them.
- Shipment tracking updates are timestamped and immutable.
- Invoices can be paid only once.
- Quotes automatically expire after validity date.
- Notifications are generated on all status changes.

## Getting Started

### Prerequisites
- Python 3.10+
- PostgreSQL
- Redis (for Celery)
- AWS S3 bucket (optional, for file uploads)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/nepallogitrack.git
cd nepallogitrack/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables (.env)
cp .env.example .env
# Edit .env with your DB, Redis, AWS credentials

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver