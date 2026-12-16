# Barangay Online Feedback, Complaint & Transparency System
## Project Overview & Technology Stack

---

## 🏛️ Project Summary

A web-based system that enables residents to submit complaints and feedback with image and location-based reporting, while barangay officials can manage, respond, and publish announcements — promoting transparency and efficient governance.

---

## 🧱 Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Backend Framework** | Django 5.x (Python) | REST API, business logic, admin panel |
| **Database & Auth** | Supabase (PostgreSQL) | Data storage, authentication, real-time |
| **File Storage** | Supabase Storage | Complaint images, attachments |
| **Frontend** | HTML, CSS, JavaScript (Django Templates or React) | User interface |
| **Maps/Location** | Leaflet.js + OpenStreetMap | Location picking and display |
| **Email Notifications** | Django + Supabase Edge Functions | Status update alerts |
| **Deployment** | Railway / Render (Django) + Supabase Cloud | Hosting |

---

## 📁 Project Folder Structure

```
barangay_system/
│
├── backend/                    # Django project root
│   ├── barangay_system/        # Project config (settings, urls, wsgi)
│   ├── accounts/               # User auth, roles, profiles
│   ├── complaints/             # Complaint submission & management
│   ├── announcements/          # Public announcements module
│   ├── reports/                # Admin analytics and reports
│   └── manage.py
│
├── frontend/                   # Static assets or React app
│   ├── templates/
│   ├── static/
│   └── components/
│
├── .env                        # Environment variables (Supabase keys, etc.)
├── requirements.txt
└── README.md
```

---

## 👥 User Roles

| Role | Capabilities |
|---|---|
| **Resident (Public)** | Register, submit complaints with image/location, track status, view announcements |
| **Barangay Official** | View all complaints, update statuses, respond, publish announcements, manage records |
| **Admin (Super)** | Full system access, manage officials, view analytics |

---

## 🗺️ Development Phases

| Phase | Title | Duration (Estimated) |
|---|---|---|
| Phase 1 | Project Setup & Environment Configuration | Week 1 |
| Phase 2 | Authentication & User Management | Week 2 |
| Phase 3 | Complaint Submission with Image & Location | Week 3–4 |
| Phase 4 | Status Tracking & Notification System | Week 5 |
| Phase 5 | Announcements & Transparency Module | Week 6 |
| Phase 6 | Official Dashboard & Records Management | Week 7 |
| Phase 7 | Testing, Security & Deployment | Week 8 |

---

## 🔐 Supabase Services Used

- **Supabase Auth** — JWT-based login, registration, role management
- **Supabase Database** — PostgreSQL tables for all data models
- **Supabase Storage** — Bucket for complaint images
- **Supabase Realtime** *(optional)* — Live status updates for residents
- **Supabase Row Level Security (RLS)** — Data access control per role

---

*Start with Phase 1 →*
