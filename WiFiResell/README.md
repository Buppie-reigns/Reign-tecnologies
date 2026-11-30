# WiFiResell

A Windows-first internet hotspot management and resale application.

## Current status

**Version 0.1.0 — Front-end prototype**

The current prototype is a static HTML interface with sample data. It is intended for layout and usability testing only.

### Included screens
- Overview dashboard
- Hotspot management (simulated state only)
- Connected devices (sample records)
- Package management (add package in the current page session)
- Payments (sample M-Pesa records only)
- Customers
- Settings
- Customer portal design will be added as a separate preview in a later iteration

## Run the prototype

Open `index.html` in a modern web browser. No build tools or dependencies are required.

## Important limitations

This prototype does **not**:
- Start or stop Windows Mobile Hotspot
- Detect or block real connected devices
- Enforce time or data allowances
- Process M-Pesa payments
- Store packages or settings persistently

These functions require the Windows desktop application, backend services, secure payment callbacks, and a tested network access-control design.

## Planned stack

- Python + PySide6 desktop application
- Flask backend and customer portal
- SQLite for local prototype data
- Safaricom Daraja API for M-Pesa
- Windows networking integration

## Project rules

- One device per purchase
- Administrator-editable package pricing
- Time-based and data-based packages
- Configurable validity and expiry
- M-Pesa as the initial payment method
