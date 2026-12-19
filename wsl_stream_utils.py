import cv2
import socket
import struct
import subprocess
import threading
import time
import numpy
from libreyolo import LibreYOLO


# EXPLANATION: Import and initialise the YOLO model for object detection. The model is loaded from a pre-trained
#              weights file "yolo26n.pt". This model will be used to process frames received from the video stream
#              and annotate them with detected objects.
# CITATION: https://www.libreyolo.com/docs/models/yolov9
model = LibreYOLO("LibreYOLO9s.pt")


# EXPLANATION: The SharedFrameBuffer class allows me to create a threadsafe buffer and introduce methods for me to 
#              use to update and retrieve latest frame data while abstracting away the underlying threading lock
#              mechanism allowed by Python's threading library. The __init__ method initialises the buffer and lock
#              objects, while the other two methods are defined within the same class to allow for locking and
#              unlocking of the buffer when updating or retrieving the latest frame data.
# CITATION: https://stackoverflow.com/questions/15209113/python-creating-a-class-that-locks-objects-using-threading-lock
#           https://docs.python.org/3/library/threading.html
class SharedFrameBuffer:
    def __init__(self):
        self._latest_frame = None
        self._frame_lock = threading.Lock()

    def update_frame(self, frame):
        with self._frame_lock:
            self._latest_frame = frame

    def get_latest_frame(self):
        with self._frame_lock:
            return self._latest_frame


# EXPLANATION: frame_receiver_thread is a function executed in a separate thread for networking. It connects to a
#              specified host and port, receives video frames over a TCP socket and updates raw_frame_buffer with
#              the latest camera image frame received. It follows a request-response streaming pull model.
# CITATION: https://stackoverflow.com/questions/2905965/creating-threads-in-python
#           https://dev.to/anubhavitis/push-vs-pull-api-architecture-1djo
def frame_receiver_thread(host, port, raw_frame_buffer, header_size, header_format):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        # EXPLANATION: setsockopt is used to set the SO_REUSEADDR option on the socket, so that it can be bound
        #              to an address that was previously used to bypass its TIME_WAIT state. This enables quick
        #              restarts of the server without waiting for the OS to release the port.
        # CITATION: https://stackoverflow.com/questions/72319941/what-do-socket-sol-socket-and-socket-so-reuseaddr-in-python
        #           https://medium.com/@prasadparit006/python-project-building-a-simple-video-streaming-server-using-opencv-c8a9d9ba86d2
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.connect((host, port))
        while True:
            try:
                # EXPLANATION: This is the request sent by this proxy server to the camera-streaming server
                s.sendall(b"1")
                # EXPLANATION: The following code executes after a response is provided by the camera-streaming server,
                #              constituting a video frame packet. exact_recv will read header_size bytes from the
                #              socket to store the header into a buffer.
                header_bytes = exact_recv(s, header_size)
                # EXPLANATION: The header_bytes contain information about the size and type of the incoming video 
                #              frame, and it is checked to ensure that it is not empty before proceeding to read it
                if not header_bytes:
                    break
                # EXPLANATION: The packet_reader function is called to read the entire following video frame packet.
                #              It also implements the exact_recv function within its logic to ensure that the entire
                #              frame is read from the socket before proceeding to process it.
                img_bytes = packet_reader(s, header_format, header_bytes)
                if not img_bytes:
                    break
                # EXPLANATION: The img_assembler function is called to convert the received bytes into a usable image
                #              format (numpy array) that is processable by OpenCV and the LibreYOLO model. The
                #              resulting frame is then updated in the raw_frame_buffer for further processing.
                frame = img_assembler(img_bytes)
                raw_frame_buffer.update_frame(frame)
            except KeyboardInterrupt:
                print("\nManual Interruption Input: Proxy Server will Stop Now")


def frame_processor_thread(raw_frame_buffer, processed_frame_buffer):
    while True:
        # EXPLANATION: There is a strong chance of the frame processor thread accessing the 
        #              raw_frame_buffer before the frame receiver thread has read an image into the buffer, which
        #              results in a TypeError because raw_frame_buffer == None before it is populated with the
        #              first frame by frame_receiver_thread. Hence, this thread is kept idle with a time.sleep 
        #              method after start up using a conditional statement.
        #  CITATION: https://stackoverflow.com/questions/92928/time-sleep-sleeps-thread-or-process
        if raw_frame_buffer.get_latest_frame() is not None:
            try:
                # EXPLANATION: reading the shared frame buffer into a local memory location within the function
                #              stack frame to avoid future race conditions and avoid triggering the CPython GIL
                #              (Global Interpreter Lock)
                # CITATION: https://docs.python.org/3/c-api/threads.html
                #           https://dev.to/dubbyding/gil-in-python-what-is-it-and-why-does-it-matter-d5p
                frame = raw_frame_buffer.get_latest_frame()
                # EXPLANATION: yolo_process applies the LibreYOLO model to process the image to annotate it for
                #              object detection by box-bounding, labelling and certainty indication
                # CITATION: https://www.libreyolo.com/docs/models/yolov9
                annotated_frame = yolo_process(frame)
                # EXPLANATION: Uses OpenCV library to encode the frame into jpeg bytes and x is a boolean value
                #              to check whether the conversion was successful
                # CITATION: https://docs.opencv.org/5.0/
                x, jpeg_buf = cv2.imencode('.jpg', annotated_frame)
                if not x:
                    continue
                # EXPLANATION: Updating processed_frame_buffer with the latest processed frame for the main Flask
                #              thread to access for rendering on browser page via MJPEG streaming
                processed_frame_buffer.update_frame(jpeg_buf.tobytes())
                # EXPLANATION: Limit the frame rate to 30 FPS to protect hardware function
                time.sleep(0.033)
            except Exception as e:
                print(f"[PROXY SERVER]Error processing frame: {e}")
        else:
            time.sleep(0.033)


def mjpeg_stream(buffer):
    while True:
        frame_bytes = buffer.get_latest_frame()
        if frame_bytes is None:
            time.sleep(0.033)
            continue
        yield(b'--frame\r\n' b'Content-Type: image/jpg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.033)


def exact_recv(socket_name, byte_count_req):
    mem_buf = b""
    if len(mem_buf) == byte_count_req:
        print("Received Data Packet of Size: 0 Bytes")
    else:
        while len(mem_buf) < byte_count_req:
            x = socket_name.recv(byte_count_req - len(mem_buf))
            if not x:
                print("Full Data Packet of 8 Bytes Received Successfully")
                return None
            mem_buf = mem_buf + x
    return mem_buf


def get_default_gateway_ip():
    # CITATION: Linux Man Page
    cmd = "ip route show | grep default | awk '{print $3}'"
    host_ip = subprocess.check_output(cmd, shell=True).decode('utf_8').strip()
    return host_ip


def img_assembler(jpg_bytes):
    img_container = numpy.frombuffer(jpg_bytes, dtype=numpy.uint8)
    frame = cv2.imdecode(img_container, cv2.IMREAD_COLOR)
    return frame


def packet_reader(socket_name, HEADER_FORMAT, header_bytes):
    data_payload_size = struct.unpack(HEADER_FORMAT, header_bytes)[0]
    img_bytes = exact_recv(socket_name, data_payload_size)
    return img_bytes


def yolo_process(frame):
    # EXPLANATION: takes a frame as input and processes it using the pretrained LibreYOLO model for box-bounding,
    #              labelling and certainty scoring
    # CITATION: https://www.libreyolo.com/docs/models/yolov9
    start_time = time.perf_counter()
    results = model(frame, imgsz=160, save=False, verbose=False)
    end_time = time.perf_counter()
    inference_time_ms = (end_time - start_time) * 1000
    print(f"[PROXY SERVER] Model Inference Time: {inference_time_ms:.2f} ms")
    annotated_frame = results.plot()
    return annotated_frame
