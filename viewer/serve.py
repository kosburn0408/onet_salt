import http.server
import socketserver
import os
import webbrowser

PORT = 8000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
# Move up one level to the project root to ensure we can access HDCL/json_output
ROOT_DIR = os.path.abspath(os.path.join(DIRECTORY, ".."))

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT_DIR, **kwargs)

def start_server():
    os.chdir(ROOT_DIR)
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Serving HDCL Viewer at http://localhost:{PORT}/viewer/")
        print("Press Ctrl+C to stop.")
        # Open browser automatically
        webbrowser.open(f"http://localhost:{PORT}/viewer/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
            httpd.server_close()

if __name__ == "__main__":
    start_server()
