"""Local development server: `python -m shopapp`. In production, serve `create_app()` with a WSGI server."""

from shopapp import create_app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
