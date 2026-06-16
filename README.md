# Steuerberater Rechnungssystem

Web-basiertes Rechnungs- und Zahlungsverfolgungssystem für deutsche Steuerberater/Steuerberaterkanzleien.

## Funktionen (MVP)

- **Benutzer & Rollen**: Admin, Mitarbeiter, Abrechnung, Nur-Lesen
- **Mandantenverwaltung**: Vollständige Kundendaten inkl. USt-IdNr., Zahlungsziel, Mandantentyp
- **Leistungskatalog**: Wiederverwendbare Dienstleistungen mit MwSt.-Sätzen
- **Rechnungen**: Erstellen, PDF, E-Mail-Versand, Storno/Gutschrift, Duplizieren
- **Automatische Rechnungsnummern**: Konfigurierbares Format (`{YEAR}-{NUMBER:04d}`, `{CLIENTCODE}-{YEAR}-{NUMBER:03d}`)
- **Wiederkehrende Rechnungen**: Monatlich/Vierteljährlich/Jährlich mit Auto-Generierung
- **Zahlungsverfolgung**: Teilzahlungen, Überzahlungen, automatischer Überfällig-Status
- **Mahnwesen**: 3 Mahnstufen (DE/EN Templates), manuell + optional automatisch
- **Arbeit / Nicht abgerechnet**: Erfassung und Umwandlung in Rechnungspositionen
- **Dashboard**: KPIs, Top-Mandanten, Zahlungsverzögerer
- **Berichte**: Umsatz, offene/überfällige Rechnungen, USt, CSV-Export
- **Audit-Trail**: Protokollierung aller wichtigen Aktionen
- **Einstellungen**: Kanzleidaten, Bank, Rechnungsformat, E-Mail

## Tech Stack

| Bereich | Technologie |
|---------|-------------|
| Frontend | React 19, TypeScript, Vite, React Router, TanStack Query |
| Backend | Python 3.11+, FastAPI, SQLAlchemy, ReportLab (PDF) |
| Datenbank | SQLite (Entwicklung), PostgreSQL-kompatibel |
| Auth | JWT Bearer Token |

## Schnellstart

### Backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API-Dokumentation: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

### Demo-Zugangsdaten

| Rolle | E-Mail | Passwort |
|-------|--------|----------|
| Admin | admin@steuerberater.de | admin123 |
| Mitarbeiter | mitarbeiter@steuerberater.de | staff123 |

## Projektstruktur

```
TaxConsultantInvoicer/
├── backend/
│   ├── app/
│   │   ├── api/          # REST-Endpunkte
│   │   ├── models/       # SQLAlchemy-Modelle
│   │   ├── schemas/      # Pydantic-Schemas
│   │   ├── services/     # Geschäftslogik (PDF, E-Mail, Nummerierung)
│   │   └── utils/        # Auth-Hilfen
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/        # Seiten (Dashboard, Mandanten, Rechnungen, ...)
│       ├── components/   # Layout, Badges, ...
│       └── api/          # API-Client
└── README.md
```

## Konfiguration

Kopieren Sie `backend/.env.example` nach `backend/.env` und passen Sie an:

- `SECRET_KEY` – JWT-Geheimnis (Produktion!)
- `DATABASE_URL` – z.B. `postgresql://user:pass@localhost/taxdb`
- `SMTP_*` – E-Mail-Versand (ohne SMTP werden E-Mails nur protokolliert)

## Rechnungsnummernformat

In den Einstellungen konfigurierbar:

- `{YEAR}` – Aktuelles Jahr
- `{NUMBER:04d}` – Fortlaufende Nummer (4-stellig)
- `{CLIENTCODE}` – Mandanten-Kürzel

Beispiele: `2026-0001`, `RE-2026-0001`, `MUEL-2026-001`

## Phase 2 (geplant)

- Mandantenportal
- DATEV-Export
- XRechnung / E-Rechnung
- Logo-Upload auf Rechnungen

## DSGVO-Hinweis

Für den Produktiveinsatz: HTTPS, sichere Passwörter, regelmäßige Backups, Auftragsverarbeitungsverträge und Datenschutzerklärung implementieren.
