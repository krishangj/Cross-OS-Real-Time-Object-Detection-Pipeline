from flask import Flask, Response
from wsl_stream_utils import frame_receiver_thread, frame_processor_thread, get_default_gateway_ip, mjpeg_stream, SharedFrameBuffer
import struct
import threading

# EXPLANATION: Adopting Big-Endian format, in line with networking convention.
HEADER_FORMAT = ">Q"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
WINDOWS_HOST = get_default_gateway_ip()
PORT = 65432
# EXPLANATION: Ensure that the proxy server binds to all available networking interfaces found, primarily intended
#              to bridge the OS gap between the Windows OS and Windows Subsystem for Linux on my laptop where I made
#              this final project.
ALLOWED_ORIGIN = '0.0.0.0'

raw_frame_buffer = SharedFrameBuffer()
processed_frame_buffer = SharedFrameBuffer()
""" 
This proxy server has 3 threads: 
1) Main Flask thread
2) Daemon thread for receiving frames
3) Daemon thread for processing frames
"""
# CITATION: Flask Official Documentation, Python Official Documentation

# EXPLANATION: Initialise the script server as a Flask application, thereby starting the main Flask thread
app = Flask(__name__)

# EXPLANATION: Render a single index page where the video feed is shown with annotated camera data, in MJPEG
#              format, via HTTP protocol as specified by mimetype and invoking the custom mjpeg_stream function
@app.route('/')
def video_feed():
    return Response(mjpeg_stream(processed_frame_buffer), mimetype='multipart/x-mixed-replace; boundary=frame')

# EXPLANATION: Only spins up the full server if this script is directly executed by the user, and not merely
#              imported as a module into another script 
if __name__ == '__main__':
    # EXPLANATION: Initialise the background daemon thread for frame reception
    receiver = threading.Thread(
        target=frame_receiver_thread,
        args=(WINDOWS_HOST, PORT, raw_frame_buffer, HEADER_SIZE, HEADER_FORMAT),
        daemon=True
    )
    # EXPLANATION: Initialise the second background daemon thread for frame processing
    processor = threading.Thread(
        target=frame_processor_thread,
        args=(raw_frame_buffer, processed_frame_buffer),
        daemon=True
    )
    receiver.start()
    processor.start()
    app.run(host='0.0.0.0', port=5001, debug=False)
