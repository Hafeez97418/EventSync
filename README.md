# EventSync

EventSync is an event management app for creating venues and events, managing RSVPs and waitlists, issuing QR check-ins, and scheduling reminders.

## What it does

- User authentication and profiles
- Venue creation and availability checks
- Event creation, editing, and deletion
- RSVP and waitlist management
- QR-based attendee check-in
- Reminder scheduling and notifications

## Project Structure

- `app/` - FastAPI backend
- `frontend/` - React + TypeScript + Vite frontend
- `scripts/` - database bootstrap helpers

## Backend

The backend exposes a versioned API under `/api/v1`.

Main areas:

- `auth` - register and login
- `users` - profile and notifications
- `venues` - venue CRUD, availability, ratings
- `events` - event CRUD, RSVP, waitlist, attendance, check-in
- `reminders` - reminder scheduling

## Frontend

The frontend is a single-page app with three main views after login:

- Events
- Venues
- Profile

## Local Setup

### Backend

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`.
4. Start the FastAPI app with your preferred ASGI server.

### Frontend

1. Install dependencies:

```bash
cd frontend
npm install
```

2. Start the development server:

```bash
npm run dev
```

3. Build for production:

```bash
npm run build
```

## Database

The `scripts/database.py` file contains the SQL bootstrap script for the schema. It is useful for understanding the table layout and relationships.

## Core Flows

### RSVP flow

1. A user creates or updates an RSVP for an event.
2. If the RSVP is `going`, the backend issues a QR token for that guest.
3. The frontend shows the token to the guest.

### Check-in flow

1. The organizer opens an event.
2. The organizer enters the guest's QR token at check-in.
3. The backend validates the token against the event guest record.
4. A check-in row is created or updated.

### Notification flow

1. An organizer schedules a reminder for an event.
2. Due reminders are marked as sent when notifications are loaded.
3. Users see sent reminders in their notifications list.

## Notes for Contributors

- The backend uses naive UTC datetimes in the database layer. Keep datetime comparisons consistent when adding new endpoints.
- Notification delivery is opportunistic in this codebase. If you add a background worker later, move reminder delivery there.
- QR check-in depends on the RSVP token. Do not treat the token as free-form input.

