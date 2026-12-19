import socketserver
from win_capture_utils import access_camera, serialise, VideoHandler

# EXPLANATION: Allowing all devices on the network to connect to the server by binding to all available interfaces
# CITATION : https://realpython.com/python-sockets/
HOST = "0.0.0.0"
LISTENING_PORT = 65432

# EXPLANATION: This code only runs when the script is executed directly, but not when imported as a module,
#              so importing this script as a module for another purpose will not spin up an entire server
#              unnecessarily.
# CITATION: https://www.datacamp.com/tutorial/if-name-equals-main-python
if __name__ == "__main__":
    print(f"[SERVER] Starting : Single-Client Video Streaming Server Listening on Port {LISTENING_PORT}")
    with socketserver.TCPServer((HOST, LISTENING_PORT), VideoHandler) as server:
        # EXPLANATION: Enable rapid port reuse to avoid "Address already in use" error upon server restart
        # CITATION: https://stackoverflow.com/questions/15260558/python-tcpserver-address-already-in-use-but-i-close-the-server-and-i-use-allow
        server.allow_reuse_address = True
        try:
            # EXPLANATION: Keep the server running indefinitely to serve requests, otherwise the script will
            #              terminate after the first request is served
            # CITATION: https://websockets.readthedocs.io/en/stable/reference/sync/server.html
            server.serve_forever()
        except (KeyboardInterrupt, ConnectionAbortedError, ConnectionResetError):
            print("\n[SERVER] Stopping")
