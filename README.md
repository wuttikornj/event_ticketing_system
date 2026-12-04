# Event Ticket Creator & Offline Door Scanner

A full-stack event management, ticket distribution, and rapid check-in web application built with **Python (FastAPI)**, **PostgreSQL**, and **React**.

Designed for real-world event operations, the platform generates cryptographically signed QR tickets delivered via **Apple Wallet (`.pkpass`)** and **emailed PDFs**, paired with an **offline-first browser scanner** that validates tickets instantaneously and alerts staff on duplicate entries—even with spotty or zero venue internet.

---

## Key Features

### Ticket Management & Distribution
- **Event & Attendee Management:** Create events, issue individual or batch tickets, revoke passes, and track live attendance metrics.
- **Event-Scoped Cryptographic QR Codes:** Each QR payload encodes the event ID, ticket ID, and a digital signature (**Ed25519 / HMAC**) to prevent tampering or cross-event reuse.
- **Dual Pass Delivery:**
  - **Apple Wallet (`.pkpass`):** Native pass bundle with embedded QR barcode for one-tap access on iOS devices.
  - **Automated Email + PDF:** Clean, printable PDF tickets generated on the backend and dispatched automatically via transactional email.

### Rapid, Non-Intrusive Door Scanner (PWA)
- **Continuous Scanning Flow:** Valid tickets register silently via subtle visual/audio feedback and a live counter—no blocking pop-ups slowing down entry lines.
- **Instant Duplicate & Invalid Alerts:** Triggers an immediate visual and audio warning if a ticket has already been scanned (displaying the original check-in timestamp), belongs to a different event, or fails signature verification.
- **Offline-First Architecture:** Pre-caches the web app via **Service Workers** and stores event verification keys and ticket states in **IndexedDB**, enabling zero-latency scanning offline with automatic background sync when connectivity returns.
- **Atomic Server-Side Check-Ins:** Uses conditional SQL updates in PostgreSQL to prevent race conditions when multiple scanners operate simultaneously.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend & PWA** | React, Tailwind CSS, Service Workers, IndexedDB (`Dexie.js`), `qr-scanner` |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0, `psycopg` |
| **Database** | PostgreSQL |
| **Ticket & Pass Generation** | `qrcode`, `Pillow`, `WeasyPrint` / `ReportLab`, `cryptography` |
| **Delivery & Infrastructure** | Resend / Postmark API, Apple PassKit (`.pkpass`), HTTPS Hosting |

---

## Architecture Overview

```text
[Manager Dashboard] ──▶ [FastAPI Backend] ──▶ [PostgreSQL]
                               │
                 ┌─────────────┴─────────────┐
                 ▼                           ▼
         [PDF + Email API]          [Apple Wallet .pkpass]
                                             │
                                             ▼
[Door Scanner PWA (IndexedDB)] ◀──── [Attendee QR Code]
         │
         └──▶ Background Sync Queue ──▶ [Atomic Check-In Endpoint]
