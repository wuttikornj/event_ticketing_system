# Event Ticket System: Design Document

Status: draft v0.1. Edit this as decisions change.

## 1. Goal

Let an organizer create events, issue tickets with unique signed QR codes, deliver them by email (PDF now, Apple Wallet later), and scan them at the door quickly. Valid scans should be near-silent. Duplicates, wrong-event and invalid tickets should trigger a clear warning.

## 2. Users and user stories

**Organizer**
- I can register and log in.
- I can create an event (title, venue, start and end time).
- I can add attendees one by one or from a CSV and issue tickets.
- I can see check-in counts live and search attendees.
- I can revoke a ticket or resend it.
- I can review scan logs, including duplicates.

**Door staff** (in v1 this is the organizer logged in on a phone)
- I can pick the active event and scan QR codes with the phone camera.
- I get a quiet confirmation on valid scans and a loud warning otherwise.

**Attendee**
- I receive a PDF ticket by email with a QR code.
- (Later) I can add the ticket to Apple Wallet.

## 3. Out of scope for v1

Payments, refunds, seat maps, multiple organizations or teams, public ticket sales pages, separate staff accounts, Google Wallet.

## 4. Architecture

- **Frontend:** React + TypeScript + Vite + Tailwind. One app containing the dashboard and the scanner page. Becomes a PWA in Phase 6.
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, Alembic.
- **Database:** PostgreSQL 16 (Docker Compose locally).
- **Later:** WeasyPrint (PDF), Resend or Postmark (email), a job queue for email, Apple Wallet signing.

Backend layering: routers (HTTP only) -> services (business logic) -> models (database). Services must be testable without HTTP.

## 5. Data model

All primary keys are UUIDs. All tables have `created_at`. Mutable tables also have `updated_at`.

### organizers
| column | type | notes |
|---|---|---|
| id | uuid PK | |
| email | text | unique, stored lowercase |
| name | text | |
| password_hash | text | argon2 |
| created_at | timestamptz | |

### events
| column | type | notes |
|---|---|---|
| id | uuid PK | |
| organizer_id | uuid FK -> organizers | indexed |
| title | text | |
| venue | text | |
| starts_at | timestamptz | |
| ends_at | timestamptz | must be after starts_at |
| signing_secret | bytea | random 32 bytes, used for HMAC (Phase 6 replaces with a key pair) |
| created_at / updated_at | timestamptz | |

### tickets
| column | type | notes |
|---|---|---|
| id | uuid PK | appears in the QR token |
| event_id | uuid FK -> events | indexed |
| attendee_name | text | |
| attendee_email | text | |
| status | enum | `issued`, `checked_in`, `revoked` |
| checked_in_at | timestamptz | null until checked in |
| email_status | enum | `pending`, `sent`, `failed` (Phase 4) |
| created_at / updated_at | timestamptz | |

Constraint: an attendee email may hold several tickets for one event (decision: allowed, since one person may buy for a group).
Index: `(event_id, status)` for live counts.

### scan_logs
| column | type | notes |
|---|---|---|
| id | uuid PK | |
| ticket_id | uuid FK, nullable | null when the token is invalid |
| event_id | uuid FK | the event the scanner was set to |
| scanned_by | uuid FK -> organizers | |
| result | enum | `valid`, `duplicate`, `wrong_event`, `invalid`, `revoked` |
| scanned_at | timestamptz | |

Scan logs are append-only. Never update or delete them.

## 6. Ticket token

Format (version-prefixed so it can change later):

```
v1.<ticket_id>.<signature>
```

- `ticket_id`: the ticket UUID, base64url-encoded (22 characters)
- `signature`: HMAC-SHA256 over `event_id || ticket_id` using the event's `signing_secret`, truncated to 16 bytes, base64url-encoded (22 characters)

Properties:
- Short, so the QR code stays low-density and scans fast.
- Contains no personal data.
- The signature covers the event, so a ticket from event A cannot pass for event B.
- Tokens can be recomputed from the ticket and event, so resending a ticket produces the identical QR code.
- Always compare signatures with `hmac.compare_digest` (constant time).
- Phase 6: move to Ed25519 so scanners hold only a public key and can verify offline without being able to forge tickets.

## 7. Check-in logic

Single atomic statement, never SELECT then UPDATE:

```sql
UPDATE tickets
SET status = 'checked_in', checked_in_at = now()
WHERE id = :ticket_id
  AND event_id = :event_id
  AND status = 'issued'
RETURNING id, attendee_name, checked_in_at;
```

Flow for `POST /scan`:
1. Parse the token. Malformed -> `invalid`.
2. Load the ticket by id. Not found -> `invalid`.
3. Verify the signature with the ticket's event secret. Mismatch -> `invalid`.
4. Ticket belongs to a different event than the scanner's -> `wrong_event`.
5. Run the atomic UPDATE. One row -> `valid`.
6. Zero rows -> re-read the ticket: `checked_in` -> `duplicate` (include original `checked_in_at`), `revoked` -> `revoked`.
7. Write a `scan_logs` row for every outcome.

## 8. API

Auth uses a JWT (or session cookie) issued at login. All organizer routes only touch that organizer's own events.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | /health | public | liveness check |
| POST | /auth/register | public | create organizer |
| POST | /auth/login | public | returns access token |
| GET | /auth/me | organizer | current organizer |
| POST | /events | organizer | create event |
| GET | /events | organizer | list own events |
| GET | /events/{id} | organizer | event detail with check-in counts |
| POST | /events/{id}/tickets | organizer | issue one or many tickets |
| GET | /events/{id}/tickets | organizer | list/search attendees |
| POST | /tickets/{id}/revoke | organizer | revoke a ticket |
| POST | /tickets/{id}/resend | organizer | resend ticket email (Phase 4) |
| POST | /scan | organizer | check in a ticket |
| GET | /events/{id}/scan-logs | organizer | audit and duplicates |

## 9. Scan response contract

Request:
```json
{ "event_id": "uuid", "token": "v1...." }
```

Response (HTTP 200 for every scan outcome, so the scanner treats results as data, not errors):
```json
{
  "result": "valid | duplicate | wrong_event | invalid | revoked",
  "attendee_name": "string or null",
  "checked_in_at": "timestamp or null",
  "checked_in_count": 142,
  "total_tickets": 200
}
```

Scanner behavior:
- `valid`: green flash, soft chime, counter updates, no modal.
- anything else: amber/red banner and buzz, staff taps to dismiss. `duplicate` shows the original check-in time.

## 10. Security notes

- Passwords hashed with argon2. Never logged.
- Secrets live in environment variables, never in Git.
- Every query is scoped to the authenticated organizer.
- Rate limit `/auth/login` and `/scan`.
- CORS restricted to the known frontend origin.
- QR contains only the token, no personal data.
- Attendee data is personal data (UK GDPR): privacy notice, deletion on request, retention limit.

## 11. Decision log

| Decision | Reason |
|---|---|
| PostgreSQL over MySQL | Atomic `UPDATE ... RETURNING`, strong constraints, native UUID and enum types |
| FastAPI | Async, typed, automatic API docs |
| React + Vite instead of Next.js | App sits behind login, no need for SSR, simpler PWA/offline support |
| Short HMAC token containing ticket id | Small QR code, no personal data, deterministic for resends |
| Atomic conditional UPDATE for check-in | Prevents double check-in under concurrent scans |
| Append-only scan logs | Audit trail and duplicate analysis |
| Offline mode deferred to Phase 6 | Highest complexity, build on a working online system first |

## 12. Open questions

- Does the organizer need separate staff logins before v1 ships?
- How long should attendee data be kept after an event?
- Should resending a ticket be rate limited per ticket?
