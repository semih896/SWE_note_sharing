from pathlib import Path

from dotenv import load_dotenv

from note_sharing import create_app

# Load server-local .env before creating the Flask app (required under WSGI).
load_dotenv(Path(__file__).resolve().parent / ".env")

application = create_app()
