# PlacementAI

PlacementAI is a Django and SQLite version of the original static student placement dashboard. The original page markup, stylesheet, labels, layout, and hash-based navigation are retained.

## Run locally

1. Install Python 3.10 or newer.
2. From this folder, create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. (Optional) Copy `.env.example` to `.env`. Set `GEMINI_API_KEY` to enable Gemini-powered mock interview prompts and feedback. Without a key, the interview uses the original built-in questions and feedback.
5. Apply database migrations and start Django:

   ```powershell
   py manage.py migrate
   py manage.py runserver
   ```

6. Open <http://127.0.0.1:8000/>.

To access the Django admin, create an administrator with `py manage.py createsuperuser`, then visit <http://127.0.0.1:8000/admin/>.

Uploaded resumes are stored under `media/resumes/`; placement records and seeded assessment questions are stored in `db.sqlite3`.
