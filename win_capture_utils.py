import socketserver
import cv2
import struct

def access_camera(self):
    # EXPLANATION: Using DirectShow backend to access the camera on Windows
    # CITATION: https://docs.opencv.org/5.0/
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    # EXPLANATION: Checking if camera was opened successfully
    # CITATION: https://docs.opencv.org/5.0/
    if not cam.isOpened():
        print("[access_camera] Unable to Enable Camera")
        return None
    return cam

def serialise(frame):
    # EXPLANATION: 80% JPEG compression quality was chosen to balance between image quality and data size
    # CITATION: https://www.igcompressor.com/blog/jpeg-quality-settings-explained
    encodeable, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 50])
    if not encodeable:
        print("[serialise] Unable to Encode Frame")
        return None
    else:
        # EXPLANATION: converting buffer to bytes, and then packing the data size as a 64-bit unsigned integer in
        #              big-endian format, given its greater dominance and conventional usage in network protocols
        # CITATION: https://www.baeldung.com/cs/tcp-ip-little-big-endian-encoding
        data = buf.tobytes()
        size = len(data)
        package = struct.pack('>Q', size)
    return (package, data)

class VideoHandler(socketserver.BaseRequestHandler):
    def handle(self):
        print(f"[SERVER] New connection established with {self.client_address}")
        cam = access_camera(self)
        try:
            while True:
                # EXPLANATION: Receiving a single byte from client to determine type of request, intended to be
                #              a simple protocol for this server-client interaction. This is therefore a simple
                #              API for a request-response model. It has no overhead and is efficient for this
                #              specific use case of video streaming.
                # CITATION: https://www.digitalocean.com/community/tutorials/python-socket-programming-server-client
                req = self.request.recv(1)
                if req == b"1":
                    if not cam.isOpened():
                        print("Camera hardware disconnected, unable to proceed with request 1")
                        break
                    # EXPLANATION: Reading a frame from the camera, and checking if read was successful
                    # CITATION: https://docs.opencv.org/5.0/
                    readable, frame = cam.read()
                    if not readable:
                        print("Unable to Read Frame")
                        break
                    else:
                        packet = serialise(frame)
                        # EXPLANATION: Confirming that the serialisation was successful prior to sending the data
                        #              to client
                        if packet is None:
                            print("Error in Serialisation: Skipping Frame")
                            continue
                        # EXPLANATION: package is the 8-byte header that upon being unpacked by client, will show
                        #              the size of the upcoming data packet to be received by the client, and data
                        #              is the actual image data in bytes
                        package = packet[0]
                        data = packet[1]
                        self.request.sendall(package + data)
        except (ConnectionResetError, ConnectionAbortedError):
            print("Connection Problem: Hence, Client Disconnected")
            print(f"Address of Disconnected Client: {self.client_address}")
        finally:
            # EXPLANATION: Manually ensuring that the camera is released when the connection is unexpectedly closed
            cam.release()
            print("Device Camera has been Released Successfully")
    
