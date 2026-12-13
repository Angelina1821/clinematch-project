from app import create_app
import webbrowser, threading

if __name__ == "__main__":
    app = create_app()
    threading.Timer(1, webbrowser.open, args=["http://127.0.0.1:8766"]).start()
    app.run(port=8766)
