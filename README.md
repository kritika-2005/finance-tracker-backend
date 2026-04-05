# Finance Tracking System

A Python-powered finance tracking backend built with FastAPI.

# Features

- User management with role-based access (Viewer, Analyst, Admin)
- Transaction CRUD operations
- Filtering transactions by type, category, date
- Financial summaries (total income, expenses, balance, category breakdown)
- JWT authentication

# Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Run the server: `uvicorn app.main:app --reload`

## API Documentation

Once running, visit http://127.0.0.1:8000/docs for interactive API docs.
## Admin Panel

Access the admin UI at http://127.0.0.1:8000/admin/login

Login with admin credentials to view and manage all users and transactions.
# Usage

- Create an admin user first (manually in DB or add endpoint)
- Login to get token
- Use token in Authorization header

# Database

Uses SQLite (finance.db)

Tables created automatically on startup.