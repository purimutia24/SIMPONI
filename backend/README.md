# Backend Setup

## Install and run

From this directory, create a virtual environment and install the pinned dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, set a unique `SECRET_KEY`, then start the API:

```bash
cp .env.example .env
uvicorn app.main:app --reload
```

The default database is local SQLite. To use MySQL, set `DATABASE_URL` in `.env` and make sure the database exists. The MySQL driver is included in `requirements.txt`.
For TiDB Cloud, use a `mysql+pymysql` URL with TLS enabled. On Linux, supply
the system CA bundle with `ssl_ca=/etc/ssl/certs/ca-certificates.crt` and
`ssl_verify_cert=true`. Keep database credentials in `.env` or the deployment
platform's secret settings, never in source control. TiDB URLs using the
`mysql://` scheme are automatically switched to the installed PyMySQL driver.

To generate a signing key, run `python -c 'import secrets; print(secrets.token_urlsafe(48))'` and put its output in `.env`. Set `APP_ENV=production` in production; the API rejects a missing or short `SECRET_KEY` in that mode.

## Deploy to Vercel

Import the repository into Vercel and set **Root Directory** to `backend`.
Vercel detects the FastAPI app in `app/main.py`; `.python-version` pins the
Python runtime and `vercel.json` excludes local data, uploads, and test files
from the function bundle.

Create and connect a **private** Vercel Blob store to the project. Vercel
provides `BLOB_STORE_ID` and its runtime identity when the store is connected.
The backend stores report evidence, profile photos, and updated statistics in
that private store. API responses provide signed download links that expire
after five minutes.
Do not use a public Blob store for these uploads.

Set these environment variables for Production (and separate Preview values
where appropriate):

- `APP_ENV=production`
- `DATABASE_URL`: the deployed TiDB `mysql+pymysql` URL, including its TLS
  query parameters (SQLite is rejected on Vercel because its filesystem is
  ephemeral)
- `SECRET_KEY`: a unique random value of at least 32 characters
- `FRONTEND_RESET_URL=https://simponifrontend.vercel.app/reset-password`
- `FRONTEND_VERIFY_URL=https://simponifrontend.vercel.app/verify-email`
- Email provider settings (`SMTP_*`, or `EMAIL_PROVIDER=resend`,
  `RESEND_API_KEY`, and `EMAIL_FROM`) if registration and recovery emails are
  enabled

The CORS allowlist permits `https://simponifrontend.vercel.app`,
`https://simponi-frontend.vercel.app`, and the local Vite origins
`http://localhost:5173` and `http://127.0.0.1:5173`.
For local Blob testing, link the backend project with the Vercel CLI and run
it with `vercel dev` so the Blob development credentials are available. Use a
separate private Blob store for Preview and Production data.

## SMTP password reset

For Gmail, enable 2-Step Verification and create an App Password in the Google Account security settings. Use that App Password as `SMTP_PASSWORD`, not the regular Google account password. Set `SMTP_USER` and `SMTP_FROM` to the sending address, `SMTP_HOST=smtp.gmail.com`, and `SMTP_PORT=587` for STARTTLS. Port `465` uses implicit TLS. Never commit `.env` or paste its values into source code.

`FRONTEND_RESET_URL` is the frontend page that reads the `token` query parameter from the reset email. `FRONTEND_VERIFY_URL` is the page that reads the token from the registration email. The verification page submits it to `POST /api/v1/auth/verify-email?token=...`; after verification, the user can log in. The reset page submits the token and new password to `POST /api/v1/auth/reset-password`. The API returns the same response for registered and unregistered addresses from `POST /api/v1/auth/forgot-password` to avoid revealing which emails have accounts.

## Authentication routes

- `POST /api/v1/auth/login`: public accounts only.
- `POST /api/v1/auth/verify-email`: activate a public account using its one-time email token.
- `POST /api/v1/auth/resend-verification`: resend a verification email for an unverified public account.
- `POST /api/v1/auth/login/admin-pemda`: Admin Pemda only.
- `POST /api/v1/auth/login/admin-pemprov`: Admin Pemprov only.
- `POST /api/v1/auth/logout`: revoke the current bearer token.
- `POST /api/v1/auth/forgot-password` and `POST /api/v1/auth/reset-password`: email recovery flow.

## Admin Pemda officer management

Admin Pemprov can manage Admin Pemda accounts using a bearer token:

- `PATCH /api/v1/admin/officers/{officer_id}` updates supplied fields (`nip`,
  `full_name`, `email`, `kode_kabupaten`, and optionally `password`). Omit
  `password` to keep the current password.
- `DELETE /api/v1/admin/officers/{officer_id}` permanently removes the account.
  Active tokens are deleted and report history is retained with the actor
  identity cleared.

## Report attachments

Submit report attachments as `multipart/form-data` to `POST /api/v1/reports`.
Use `foto_bukti_awal` (or the legacy alias `foto_bukti`) for the initial
evidence photo, and `dokumen_pendukung_lain` (or `dokumen_pendukung`) for a
supporting document. Each uploaded file is limited to 2 MiB; the API rejects
oversized uploads with HTTP 413. The report chronology must contain at least
100 non-whitespace characters. The API saves file paths separately as
`foto_bukti_awal` and `dokumen_pendukung` on the report. Existing databases
gain the nullable `foto_bukti_awal` column automatically when the API starts.
Uploaded images are served inline at `/uploads/{filename}`; other files are
served as downloads.

Report jurisdiction is taken from the selected incident district (`kode_kabupaten`),
not the reporter's NIK. The selected district code must match its location name.
On startup, reports with recognized legacy district names are re-routed to that
district; ambiguous or unrecognized locations are left unchanged.

A report is accepted when at least one prospective spouse is under 19 years old.
Reports where both prospective spouses are 19 or older are rejected.

## Tests

Run isolated authentication tests without connecting to the configured database or SMTP server:

```bash
python -m unittest tests.test_auth_flow
```

## Berita publik

`GET /api/v1/news?limit=6` mengambil berita terbaru dari Google News RSS
dengan topik pernikahan dini, perkawinan anak, dan dispensasi kawin. Response
hanya berisi metadata dan cuplikan feed (`title`, `link`, `source`,
`description`, `published_at`, dan `image`); detail artikel tetap dibuka dari
`link` sumber asli. URL dideduplikasi dan hasil diurutkan dari yang terbaru.
Timeout feed dapat diubah melalui `NEWS_REQUEST_TIMEOUT`. CORS hanya
mengizinkan `https://simponifrontend.vercel.app`,
`https://simponi-frontend.vercel.app`, dan frontend lokal pada
`http://localhost:5173` atau `http://127.0.0.1:5173`.

## Pusat Bantuan (FAQ)

FAQ disimpan di tabel `faqs`, yang dibuat otomatis saat API dimulai. Instalasi
baru mendapatkan daftar awal berisi pertanyaan umum; daftar tersebut dapat
dikelola Admin Pemprov dan tidak akan ditambahkan ulang setelah tabel berisi
data.

- `GET /api/v1/faqs` menampilkan FAQ aktif berdasarkan `order_index` dan
  mendukung filter opsional `search` serta `category`.
- `GET /api/v1/admin/faqs` menampilkan seluruh FAQ, termasuk draf.
- `POST /api/v1/admin/faqs`, `PUT /api/v1/admin/faqs/{faq_id}`, dan
  `DELETE /api/v1/admin/faqs/{faq_id}` mengelola pertanyaan. Semua endpoint
  admin memerlukan bearer token Admin Pemprov. Urutan diatur melalui
  `order_index`, sedangkan `is_active: false` menyimpan pertanyaan sebagai draf.

Run the full API integration suite in an isolated temporary database and port:

```bash
bash run_test.sh
```

## Locust smoke test

Start the API locally first, then run a small smoke test from this directory:

```bash
source venv/bin/activate
locust -f locustfile.py --headless -u 1 -r 1 -t 20s --host http://127.0.0.1:8000
```

The report should show zero failures for the summary and map endpoints. Locust
also marks invalid JSON or an unexpected response shape as a failure. The map
response is large and may take several seconds; increase user count gradually
and run load tests only against a development or test server you control.

## Endpoint smoke test

Jalankan API terlebih dahulu, lalu dari direktori `backend/`:

```bash
python scripts/test_endpoints.py
```

Script mengambil daftar endpoint dari `/openapi.json`, menjalankan endpoint
`GET`, dan mencatat method, endpoint, parameter, status HTTP, waktu respons,
content type, serta ringkasan response ke `endpoint-report.json`. Token dapat
diberikan melalui `--token "$API_TOKEN"` atau environment variable `API_TOKEN`.

Untuk mencoba endpoint mutasi juga, gunakan hanya pada database pengujian:

```bash
python scripts/test_endpoints.py --include-write --output endpoint-report.json --csv endpoint-report.csv
```

Mode `--include-write` dapat membuat, mengubah, atau menghapus data. Response
tidak dicetak penuh dan nilai sensitif seperti token/password disamarkan.