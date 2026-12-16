# Rahul Datta Juturu — Portfolio

A responsive personal portfolio built with **FastAPI + Jinja2**. It includes a public portfolio and a protected admin area at `/admin`.

## Features
- Responsive, dark editorial-style portfolio
- About, skills, education, creative interests and contact sections
- Admin login and editable profile content
- Project cards editable from the admin page
- SQLite database (created automatically)
- Contact links for email, WhatsApp and Instagram (fill these in through Admin)

## Run locally (Windows PowerShell)

1. Open this folder in VS Code / terminal.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`, then set a strong password and secret.
   The app reads environment variables directly. You can set them in PowerShell:

   ```powershell
   $env:ADMIN_USERNAME="rahul"
   $env:ADMIN_PASSWORD="use-a-long-unique-password"
   $env:SESSION_SECRET="a-long-random-secret-value"
   ```

5. Start the server:

   ```powershell
   uvicorn app.main:app --reload
   ```

6. Visit:
   - Portfolio: http://127.0.0.1:8000
   - Admin: http://127.0.0.1:8000/admin

## Admin
Sign in with the username/password configured in environment variables. Update your bio, education, skills and social/contact links. You can also add or remove project cards.

## Before publishing
- Replace the placeholder email, WhatsApp number and Instagram URL in Admin.
- Change the admin password and `SESSION_SECRET`.
- Deploy behind HTTPS. Do not use the development server in production.
- Add real project thumbnails and descriptions as you create work.
- The Behance reference page could not be loaded by the browsing tool, so this implementation uses a contemporary dark editorial portfolio direction rather than claiming a pixel-perfect copy.
