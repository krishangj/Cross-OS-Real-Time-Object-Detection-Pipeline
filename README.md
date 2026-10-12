# PROJECT TITLE: WSL Vision Proxy
## TAGLINE: A Real-Time Cross-OS Object Detection Streaming Pipeline
### **VIDEO LINK: To Be Inserted**

### CHALLENGE

This was submitted as the final project for the Harvard CS50X Introduction to Computer Science Online Course. The challenge was to make a foundational framework for decoupling hardware camera control from the real-time object detection and streaming functions.

In practice, computers with different Operating Systems and hardware need to leverage socket programming to cross OS and hardware gaps. I decided to address this challenge by implementing my project in its Minimum Viable Product form on a laptop with Windows host operating system and Windows Subsystem for Linux installed on it. It can be further developed by me in the future for various use cases.

### Tech Stack

Language: Python 3.14.4\
Computer Vision: LibreYOLO, OpenCV, numpy\
Concurrency and Networking: Python's modules (socket, socketserver, struct, subprocess, threading, time)\
Web Framework: Flask\
Environments: Microsoft Windows 11 Home (Host) & Windows Subsystem for Linux (WSL2)

### System Architecture and Concurrency Model

#### System Layout

- Windows Host Layer (win_camera_streamer.py and win_capture_utils.py): Acts as the hardware capture server exposing raw laptop camera image frames
- WSL Proxy Layer (wsl_vision_proxy.py and wsl_stream_utils.py): Runs the multithreaded processing and streaming pipeline

 #### Thread Synchronisation Pipeline
<ins>Thread 1</ins>\
Frame Receiver Thread (Daemon Thread) that continuously receives raw frames from the server on Windows and updates the shared raw frame buffer

<ins>Thread 2</ins>\
Frame Processor Thread (Daemon Thread) that continuously pulls the latest raw frame from the shared raw frame buffer and executes LibreYOLO object detection on it using the LibreYOLO9s model (which is pretrained and imported). The image is annotated with box-bounding around objects, class labelling and a certainty score. The thread then updates the shared processed frame buffer

<ins>Thread 3</ins>\
Main Flask Thread which continuously accesses the latest annotated frame from the shared processed frame buffer and serves it as an HTTP MJPEG video stream to the browser

### Implementation Details
```
+--------------------------------------------------------------------------------------------------------------+
| WINDOWS HOST OS (WINDOWS 11)                                                                                 |
|                                                                                                              |
| Scripts                                                                                                      |
|    |-- win_camera_streamer.py (Main executable & TCP Sender)                                                 |
|    |-- win_capture_utils.py   (Helper script from which custom functions are imported into the executable)   |
|                                                                                                              |
+--------------------------------------------------------------------------------------------------------------+
                                                      |
                                                      | Network Socket / TCP Stream
                                                      |
                                                      V
+--------------------------------------------------------------------------------------------------------------+
| WINDOWS SUBSYSTEM FOR LINUX (WSL2, Ubuntu)                                                                   |
|                                                                                                              |
| Scripts                                                                                                      | 
|    |-- wsl_vision_proxy.py (Main executable)                                                                 |
|    |-- wsl_stream_utils.py (Helper script from which custom functions are imported into the executable)      |
|                                                                                                              |
+--------------------------------------------------------------------------------------------------------------+

Note: The codebase isolates lower-level hardware capture and socket management into win_capture_utils.py and wsl_stream_utils.py.
      This modular approach allows the main execution scripts to focus on control flow and threading coordination with the help of custom functions        imported from the utils scripts
```
#### Pipeline Breakdown (Life Cycle of a Single Camera Frame)

1. win_camera_streamer.py, together with win_capture_utils.py, spins up a server on Windows Host OS that accesses the laptop camera and captures an image frame from the camera.

2. wsl_vision_proxy.py, together with wsl_stream_utils.py, spins up a multithreaded server on WSL that establishes a TCP connection with the Windows OS Server. This server's daemon frame receiver thread requests the Windows server for an image frame.

3. The frame data is compressed in jpeg format, packaged, serialised and then sent over TCP by the Windows server to the WSL server.

4. The frame receiver thread of the wsl server, upon receiving the frame data payload, deserialises and unpacks it, and then updates a thread-safe buffer containing the latest raw frame.

5. The latest raw frame is retrieved from this thread-safe buffer by the daemon frame processor thread and processed through the LibreYOLO9s model, which will annotate it with bounding boxes around identified objects, labelling of object class, and certainty scores. This annotated frame is then stored in a thread-safe frame buffer containing the latest annotated frame.

6. The main Flask thread will access the latest annotated frame from the thread-safe buffer and stream it over HTTP on a browser in MJPEG format. 

This continues for further frames, with a degree of concurrency achieved using Python's native threading module to lock the frame buffers' access to other threads when one thread is accessing them. The use of these buffers to ensure that the latest possible frame is accessed at each point in time by the frame processor and main Flask threads. This thereby ensures smooth and non-laggy annotated video feed in the browser MJPEG footage.

#### Key Design Choices



