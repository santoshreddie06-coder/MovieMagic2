MOVIE MAGIC - LOCATION SWITCH FIX

This update makes the city selector in the top navigation functional and filters the movie/showtime listings by the selected city.
Supported cities: Hyderabad, Tirupati, Rajampet, Bengaluru, Chennai, Vijayawada.
Rajampet starter listing: PY Cinemas - Old Bus Stand.

INSTALL INTO YOUR EXISTING PROJECT
1. Stop the running Flask server with Ctrl+C.
2. Extract this ZIP.
3. Copy the extracted project files into your existing MovieMagic_SQLite_Local folder and allow Windows to replace the matching source files.
4. IMPORTANT: Keep your existing .env, .venv folder and moviemagic.db file. Do not delete them.
5. Open PowerShell in the project folder and run:

   .\.venv\Scripts\python.exe -m flask --app app seed-data

   This adds sample showtimes for the other cities. It is safe to run again; existing show IDs are preserved.
6. Start the app:

   .\.venv\Scripts\python.exe app.py

7. Open http://127.0.0.1:5000 and use the city dropdown beside MovieMagic.

NOTE
The non-Hyderabad theatre records are starter/demo listings, not verified live cinema schedules. Sample showtimes are generated for local testing. Admin-entered showtimes are saved to the selected theatre's city.
