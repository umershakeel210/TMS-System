import threading
import webbrowser
import time
from app import app


def run_flask():
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)


if __name__ == "__main__":
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    time.sleep(2)

    webbrowser.open("http://127.0.0.1:5000")

    while True:
        time.sleep(1)