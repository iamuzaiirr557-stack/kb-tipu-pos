# KB Tipu POS

A single-computer, offline restaurant POS built with Python Flask, SQLite, Jinja2, custom CSS and vanilla JavaScript.

## Features

- Waiter-linked orders with Dine In and Takeaway options.
- Categorized menu search, item creation and editable prices.
- Read-only order details, editing and deletion.
- Customer bills with 15% GST and browser-based thermal receipt printing.
- Waiter collection reports with 15% commission calculated from the subtotal.
- Manual New Day reset and previous business sessions in History.

The configured tax and commission rates are project settings, not tax advice. Confirm applicable rates before use.

## Run locally

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in a browser. Running app.py directly creates restaurant_pos.db beside it.

On Windows, KB_TIPU_FINAL_ONE_CLICK.bat contains an embedded copy of the application and sets up its own environment. Its first setup needs internet. It stores the runtime and database in %LOCALAPPDATA%\KB_TIPU_FINAL_DAILY_2026 and opens the login page. See CLIENT_SETUP.txt. Run only one server at a time; an older process on port 5000 can display an older app version.

## Security and operational limitations

This is the existing local MVP source, not a security-hardened release. The initial login is admin / admin123, and the source contains a placeholder Flask session secret. Replace these before real deployment; there is no password-change screen in this version. Do not expose the Flask development server to the internet.

Price edits affect new orders. The existing order-save implementation also reloads current menu prices when an old order is edited, so historical editing needs review before relying on it for financial records. Closed sessions remain editable and deletable; History is not an immutable audit log.

SQLite uses WAL and full synchronous commits. Saved transactions persist locally, but unsaved browser edits can be lost and hardware failure can still cause data loss. No automatic backup feature is included. No database, customer records or order history is included in this repository.

Receipt styling targets 80mm thermal paper with 72mm content width. The Windows driver, browser print settings and a physical test receipt are still required; hardware printing is not verified by uploading this repository.

## Maintaining the launcher

The batch file embeds app.py as base64. Editing app.py alone does not update that embedded copy. Keep both synchronized before distributing a launcher update. Updating code must not replace the restaurant's live database.
