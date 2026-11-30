# SHELF SCAN

SHELF SCAN is a responsive book-discovery application with the supplied brand logo, a 30-second animated splash screen, email-verified accounts, a FastAPI API, and a PostgreSQL/pgvector production configuration. The local development database defaults to SQLite.

## Project layout

- `frontend/` — React, TypeScript, Tailwind CSS, Framer Motion
- `backend/` — FastAPI, SQLAlchemy, bcrypt, JWT, PostgreSQL and pgvector
- `render.yaml` — Render API and hosted PostgreSQL blueprint

## Run locally (Windows)

Start the backend in one terminal:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The local database is created as `backend/shelfscan.db`. In development, when SMTP is not configured, registration and password reset responses include a development-only OTP so those flows can be exercised locally. The OTP and password hashes are stored as hashes; development OTPs are never returned in production.

Start the frontend in a second terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:5173. The app shows the splash screen for 30 seconds after opening or refreshing. API docs are available at http://localhost:8000/docs and health at http://localhost:8000/health.

## Production environment

Do not commit `.env` files or secrets. `.gitignore` excludes local environment files and databases.

### Render backend

Create the service from `render.yaml`, then set these secret/host-specific environment variables in Render:

- `FRONTEND_URL` — the deployed Vercel origin (defaults to `https://shelf-scan-dmq6.vercel.app`; comma-separated origins are supported)
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USERNAME`, `EMAIL_PASSWORD`, `EMAIL_FROM` — authenticated SMTP delivery
- `OPENAI_API_KEY` — bookshelf image recognition, the grounded book assistant, and semantic embeddings
- `OPENAI_CHAT_MODEL` — optional chat model override for the book assistant (default `gpt-4o-mini`)
- `GOOGLE_BOOKS_API_KEY` — optional higher-quota Google Books metadata and provider-supplied purchase data
- `ADMIN_EMAILS` — comma-separated trusted account emails to grant the administrator role; set this before deployment or before restarting to promote existing matching accounts
- `ACTIVE_USER_WINDOW_MINUTES` — activity window used for active/inactive statistics (default 30)
- `ACTIVITY_UPDATE_SECONDS` — minimum interval between persisted activity timestamp updates (default 300)

Render supplies `DATABASE_URL`; the blueprint provisions a PostgreSQL database. The API requires `JWT_SECRET_KEY` and `DATABASE_URL` when `ENVIRONMENT=production`. It enables pgvector, creates missing application tables, and applies the repeatable PostgreSQL migration in `backend/migrations/001_activity_and_book_commerce.sql` on startup.

### Vercel frontend

Set the Vercel project root directory to `frontend`. The Vercel rewrite proxies `/api/*` to the Render service, keeping browser API calls same-origin and avoiding CORS failures. No production `VITE_API_BASE_URL` is needed. For local development, the frontend uses `http://localhost:8000` by default; `frontend/.env.local` may override it.

`frontend/vercel.json` sends app routes to the SPA entry point so page refreshes do not return 404s.

### Email and AI setup

Production sign-up and password recovery require a working SMTP provider. Verification/reset codes expire after ten minutes; resending is rate-limited. Shelf scanning and the grounded book assistant require `OPENAI_API_KEY`; recognized titles are only matched to Google Books metadata when the title agrees, and uncertain detections are marked for review.

## Account activity and administrator access

- Successful password sign-ins and verified sign-ups create `login_history` session records; logout records its time and revokes that JWT.
- Authenticated API activity updates `last_active_at` at most once per `ACTIVITY_UPDATE_SECONDS`, rather than on every request.
- Active users are verified accounts with activity inside `ACTIVE_USER_WINDOW_MINUTES`; all other accounts count as inactive.
- Registration never accepts a client-supplied role. Only `ADMIN_EMAILS` may grant administrator access, and administrator APIs also check the database role.
- `GET /api/admin/dashboard`, `/api/admin/users`, `/api/admin/login-history`, and `/api/admin/analytics` require an administrator JWT and report database-backed counts and activity.

## Book discovery and shopping

- The book search page queries Google Books and Open Library by title, author, ISBN, genre, or language, and also searches Project Gutenberg and Internet Archive. Provider results are saved into the existing `books` catalogue so details, recommendations, library, wishlist/favourites, and cart use the same book IDs.
- Each discovery result reports its language and provider-reported access: Read Online, Read Preview, Download Available, External Access, or Metadata Only. Internet Archive reading remains external and subject to its lending rules. Catalogue metadata is never represented as full-text content.
- `GOOGLE_BOOKS_API_KEY` is optional; Open Library search does not require credentials. External provider calls require network access from the backend.
- Google Books purchase URLs and prices are shown only when the API returns a valid HTTPS purchase link and a positive `FOR_SALE` list price. Prices are treated as current for display for 24 hours after retrieval. Open Library is used for catalogue metadata, never as retailer proof.
- The cart is persisted per account. An estimated subtotal is shown only when all cart items have fresh prices in the same currency. A final total remains unavailable because retailer taxes, shipping, and checkout pricing are not known. Favourites are the existing wishlist.
- No Amazon/Flipkart retailer inventory or in-app payment integration is configured. The app does not invent retailer links, prices, or availability, and external purchases are not Shelf Scan orders.
- The AI Book Assistant sends the signed-in reader's question and a bounded catalogue/profile context to the configured OpenAI chat API. It validates returned book IDs against the catalogue and reports unavailable provider configuration/errors instead of fabricating an answer. Shelf personality and shelf comparisons use saved or user-entered genre lists; no other reader's private profile is exposed.

## Digital reading

- The authenticated Discover Books, Read Online, Language Explorer, My Reading, Ebook Reader, and Bookmarks pages extend the existing responsive navigation and styling.
- Readers can upload legally obtained PDF and EPUB files up to 25 MB. Files are stored as private account-owned database blobs; every metadata, content, progress, and bookmark request checks account ownership.
- PDF.js renders paginated PDFs with selectable text; EPUB.js renders EPUBs with a table of contents, saved CFI position, theme, font, and line-spacing controls. Reading positions save automatically. Session duration is calculated server-side from session timestamps.
- The reader supports selected-passage bookmarks and short, user-initiated translation/explanation requests via the existing `OPENAI_API_KEY` and `OPENAI_CHAT_MODEL`. Selected text is limited to 3,000 characters; full-book translation is not provided.
- `backend/migrations/002_digital_reading.sql` adds language/access metadata and the digital-books, progress, session, and bookmark tables. Startup creates the new tables for SQLite and PostgreSQL; uploaded content is stored in PostgreSQL/SQLite rather than an ephemeral Render filesystem.

### Reading API

- `POST /api/digital-books/upload` — validate and save a private PDF/EPUB upload.
- `GET /api/reading`, `GET /api/reading/history` — account-owned reading shelf and history.
- `GET /api/digital-books/{id}` and `GET /api/digital-books/{id}/content` — owned metadata/content only.
- `PUT /api/reading/{id}/progress` — persist position, page, completion percentage, and duration.
- `POST /api/reading/{id}/sessions`, `PATCH /api/reading/sessions/{id}` — track reading sessions and elapsed time.
- `GET/POST /api/digital-books/{id}/bookmarks`, `GET /api/bookmarks`, `DELETE /api/bookmarks/{id}` — save and manage pages/passages.
- `POST /api/ai/translate` — translate or explain one selected passage.

## Authentication and API

- Email addresses are trimmed, lowercased, and strictly validated on both client and server.
- Registration prevents duplicates, hashes passwords with bcrypt, and requires OTP verification before login.
- JWTs expire and logout revokes the active token.
- Protected API routes require a valid Bearer token.
- Forgot-password codes are time-limited and password changes replace the stored bcrypt hash.
- PostgreSQL persists users, preferences, books, scans, recommendations, library/favourites, reading history, embeddings, digital books, reading sessions/progress/bookmarks, and revoked tokens.

## Frontend pages

The authenticated app includes the dashboard, bookshelf scanner and results, book details, recommendations, reading preferences, library and favourites, shelf personality, reading twin, shelf comparison, book assistant, profile/settings, external book discovery, persistent cart, and an administrator user/activity dashboard. Shared navigation keeps the existing light-green glass styling across pages.

## Dataset-based recommendations

### Dataset preparation

The recommendation experiment uses Goodreads metadata from `dataset/books.csv` and Book-Crossing metadata and explicit ratings from `datasets/Books.csv`, `datasets/Ratings.csv`, and `datasets/Users.csv`.

1. `prepare_matching_books.py` normalizes ISBNs by removing spaces and hyphens, then matches Book-Crossing books to Goodreads metadata. The prepared `datasets/matching_books.csv` contains 3,654 matched ISBNs.
2. `prepare_ratings.py` keeps only ratings for those ISBNs, retains explicit integer ratings from 1 to 10, and removes duplicate user/ISBN pairs. This produces 22,595 cleaned ratings.
3. `filter_ratings.py` retains users with at least two ratings. `datasets/filtered_ratings.csv` contains 14,242 ratings from 3,521 users across 2,527 books.

The matching and filtering scripts can be rerun in that order from the repository root:

```powershell
python .\prepare_matching_books.py
python .\prepare_ratings.py
python .\filter_ratings.py
```

### Evaluation method and results

All three models use the same deterministic seed (`42`) and per-user 80/20 rating holdout. Each user keeps at least one training rating; test ratings are not used to fit similarities or popularity. Metrics include all 3,521 test users: Precision@10 is hits divided by 10, Recall@10 is hits divided by that user's held-out ratings, and F1 is the harmonic mean of the macro-averaged precision and recall. Coverage is the number of unique recommended training-catalog books divided by the 2,244-book training catalog.

| Model | Precision@10 | Recall@10 | F1 | Coverage | Execution time* |
|---|---:|---:|---:|---:|---:|
| User-based collaborative filtering | 0.0032 | 0.0293 | 0.0057 | 57.00% | 1.62 s |
| Item-based collaborative filtering | **0.0063** | **0.0563** | **0.0114** | 17.69% | 0.15 s |
| Popularity baseline | 0.0016 | 0.0130 | 0.0028 | 0.62% | 0.48 s |

*Times are from the confirmed comparison run. They exclude shared data loading and splitting, include each model's build and recommendation evaluation, and vary by machine.

On this split, item-based collaborative filtering has the highest F1@10. Its adjusted-cosine similarity subtracts each reader's mean rating before comparing books. An inner validation split selected a minimum of two co-ratings and shrinkage of five; parameters were selected without using the outer test ratings. Increasing the co-rating threshold reduced coverage sharply on validation. The selected shrinkage did not yield a measurable rounded-score improvement over several nearby values.

Ratings are sparse: the median reader has three ratings, 976 of 2,527 books have only one rating, and 1,667 of 3,521 readers have at most two ratings. On the final item-based test run, 2,659 readers received recommendations and 397 of 2,244 training books were recommended. The popularity baseline has lower coverage because the same globally ranked books tend to appear for every reader. These results apply to this random holdout and dataset; they do not establish future or production performance. The older `evaluate_recommendation_model.py` reports different user-based metrics because it excludes users with no recommendations and divides precision by the number returned; use `compare_recommendation_models.py` for comparable figures.

Run the evaluation, tuning, and comparison scripts from the repository root:

```powershell
python .\evaluate_item_based.py
python .\evaluate_popularity.py
python .\tune_item_based.py
python .\compare_recommendation_models.py
```

`models/recommendation_model.json`, produced by the earlier training script, contains saved user ratings and book statistics; it is not the selected, deployable item-similarity model. Generate the backend artifact from the filtered training data with:

```powershell
python .\export_recommendation_model.py
```

This writes `backend/data/recommendation_model.json`, the compact item-neighbor graph and Bayesian popularity ranking used by the API. Regenerate it after changing `datasets/filtered_ratings.csv`.

### API and frontend integration

- `GET /api/recommendations/personalized?limit=10` requires a valid JWT. Shelf Scan account IDs are not mapped to Book-Crossing user IDs; instead, the signed-in reader's saved library books and favourites are used as positive implicit item seeds. No star ratings are invented. Previously saved/favourited books are excluded from the result.
- When item neighbors are unavailable, the personalized endpoint explicitly falls back to the dataset popularity ranking. `GET /api/recommendations/popular?limit=10` exposes that authenticated baseline and excludes the reader's saved/favourited books.
- Both endpoints join dataset ISBNs to the existing `books` catalogue. Only catalogue books with matching ISBNs can be returned. If there are no matches, the API returns an empty list and an explanatory message; it does not fabricate book metadata.
- The Recommendations page offers “For your shelf”, “Popular books”, and the preserved “Reading profile” recommendations. Dataset recommendation cards display catalogue cover, title, author, and rating when available, with loading, empty, fallback, and error states.

### Verification and limitations

- Backend unittest suite: 11 tests passed, including authenticated personalized/popular endpoints, cold-start and unmatched-ISBN fallbacks, saved-book exclusion, and existing digital-reading/library/favourites/cart regressions. Tests use an isolated SQLite database; PostgreSQL connectivity has not been verified here.
- Frontend `npm run build`: passed. `npm run lint`: passed with two existing `react(set-state-in-effect)` warnings in `frontend/src/ReadingPages.tsx`.
- A local signed-in browser smoke test covered page rendering/navigation across the dashboard, scanner, discovery, reader/library, bookmarks, recommendations, favourites, settings, history, assistant, store/cart, and related pages. The scanner's missing-image validation and library/favourite/status/cart actions succeeded; logout cleared the browser token. Interactive digital-book upload/reading and image-based shelf recognition were not run; scanning requires `OPENAI_API_KEY`, and backend tests cover the digital-reading API. The assistant displayed its expected unconfigured-service message. Google Books returned HTTP 429 during discovery, while other providers returned partial results. The synthetic demo account was removed afterward. The local catalogue had 72 books after discovery testing; 35 had ISBNs and none matched the recommendation dataset, so dataset-powered recommendations correctly showed the empty-catalogue state.
- The model is limited by sparse ratings, cold-start readers/books, an ISBN-based catalogue join, and the difference between offline explicit ratings and the app's implicit saved-book signals. Future improvements include collecting explicit opt-in ratings, temporal and user-level validation, wider catalogue/ISBN coverage, and online quality monitoring.

## Deployment limitation

The repository includes Vercel/Render configuration, but a live deployment still needs your Vercel and Render projects, SMTP credentials, and provider API keys configured in their dashboards. No external accounts or production secrets are available from this workspace, so deployment itself cannot be completed here.
