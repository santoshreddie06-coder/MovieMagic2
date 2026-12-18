# MovieMagic — Local SQLite Edition

This edition runs the MovieMagic Flask app locally on Windows using SQLite. It does **not** require Docker, WSL, AWS credentials, DynamoDB, or an SNS topic. The existing HTML templates and application pages are retained.

## Features
- Register and sign in; password hashes are stored in SQLite.
- Browse the seeded Hyderabad movie catalogue and showtimes.
- Browse theatres by default, with a separate Movies page.
- Matching catalogue posters for the seeded sample movies; admins can upload local replacements.
- View seat layouts and book/cancel tickets.
- View booking confirmations and booking history.
- Admin dashboard and admin account creation command.
- SQLite transactions are used for booking and cancellation updates.

**Local edition limitations:** Amazon SNS email notifications are disabled. Booking confirmations remain available inside the website. The included SQLite adapter is intended for local development and coursework, not production deployment or multi-server hosting.

## Windows PowerShell setup

1. Extract this ZIP into a new folder, for example `C:\Users\YourName\Downloads\MovieMagic_SQLite_Local`.
2. Open that folder in VS Code.
3. Open the VS Code terminal (PowerShell) and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Important for Windows Application Control / PowerShell users:** use the
`python.exe -m pip` commands above. They avoid launching the blocked
`pip.exe` command shim. You do not need to activate the virtual environment.

4. Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace `FLASK_SECRET_KEY` with a long random value. The sample value is only for local testing.

5. Initialize the SQLite database and insert sample movies/showtimes:

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app seed-data
```

6. Start MovieMagic:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open **http://127.0.0.1:5000** in your browser. Keep the terminal open while using the site. Press `Ctrl+C` to stop it.

The default page is the Theatres directory. Use **Movies** in the navigation to open the movie catalogue. Seeded sample movie posters use remote image URLs and require an internet connection; uploaded poster files are served locally.

## Admin account

Create an administrator from the activated terminal:

```powershell
.\.venv\Scripts\python.exe -m flask --app app create-admin
```

Enter the email, full name, and a password of at least 8 characters containing letters and numbers. Then sign in using that account.

## Database

The database is created as `moviemagic.db` in this folder. It is persistent between runs. To reset all local data, stop the server and delete `moviemagic.db`, then rerun `init-db` and `seed-data`.

## Notes
- Keep `.env` private; do not upload it to GitHub.
- Do not delete `localdb.py`; it provides the SQLite storage layer.
- The `boto3` package remains in requirements because the original app's DynamoDB data serialization helpers use its type utilities; this local edition does not create an AWS client or contact AWS for database operations.


## Multi-city location selector
The top navigation now lets users switch between Hyderabad, Tirupati, Rajampet, Bengaluru, Chennai and Vijayawada. The selected city is saved in the browser session and movie/showtime listings are filtered to that city.

After replacing the project files, run the idempotent seed command once to add sample showtimes for the additional cities (existing records are preserved):

```powershell
.\.venv\Scripts\python.exe -m flask --app app seed-data
```

The non-Hyderabad theatre names and areas in `static/theater_catalog.json` are starter/demo entries, not live-verified show listings. Rajampet is configured as PY Cinemas, Old Bus Stand.


## Public Theatres directory and theatre management
- The top navigation now includes **Theatres**. Visitors can filter by city/area, select a theatre, see movies with upcoming active showtimes, and open seat booking from a showtime.
- Admin Dashboard includes a separate **Theatres** management panel to add a theatre in an existing or new city/area. Theatre catalog changes are stored in `static/theater_catalog.json`.
- To remove a movie from a theatre, deactivate its future showtimes for that theatre; confirmed bookings and past show records are retained.
- Starter theatre names/locations are editable sample catalog entries and should be verified by the administrator before publishing.


## Admin movie-to-theatre assignment and cinema-screen trailer fix

- In **Admin → Add New Movie**, use **Assign movie to theatres** to choose one or more theatres. On Windows, hold **Ctrl** while selecting multiple theatres.
- A movie assigned to a theatre appears on the public **Theatres** page immediately. It will show a note that showtimes are pending until an admin schedules at least one show.
- In **Schedule Showtime**, choose the movie and theatre, then create a showtime. The public theatre page will then display bookable showtime buttons. Scheduling a show also adds that theatre to the movie's assignments.
- The movie-detail preview trailer remains in **Manage Movie Trailers** and uses `trailer_url`.
- The separate **Manage Cinema Screen Trailers** section saves `cinema_trailer_url`. It is displayed muted on the auditorium screen in the seat-selection page.
- Removing a movie from a theatre removes that theatre assignment and deactivates its future shows; booking history is preserved.

Keep your existing `.env`, `.venv`, and `moviemagic.db` when replacing the project source.


## Package hygiene and local data

The source ZIP intentionally excludes `.venv`, `.env`, Python bytecode, and
personal account/booking records. Create your own `.env` from `.env.example`
and create your own admin account using the command above. The included
SQLite database retains the sample movie/show catalogue but has its user and
booking tables cleared.
