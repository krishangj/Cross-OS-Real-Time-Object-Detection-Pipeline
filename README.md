# PROJECT TITLE: Cross-OS Real Time Object Detection Pipeline
## TAGLINE: A Real-Time Cross-OS Object Detection Streaming Pipeline
### **VIDEO LINK: https://youtu.be/6LRS_Qkm_dI

### CHALLENGE

This was submitted as the final project for the Harvard CS50X Introduction to Computer Science Online Course. The challenge was to make a foundational framework for decoupling hardware camera control from the real-time object detection and streaming functions.

In practice, computers with different Operating Systems and hardware need to leverage socket programming to cross OS and hardware gaps. I decided to address this challenge by implementing my project in its Minimum Viable Product form on a laptop with Windows host operating system and Windows Subsystem for Linux installed on it. It can be further developed by me in the future for various use cases.

### Tech Stack

Language: Python 3.14.4\
Computer Vision: LibreYOLO, OpenCV, numpy\
Concurrency and Networking: Python's modules (socket, socketserver, struct, subprocess, threading, time)\
Web Framework: Flask\
Environments: Microsoft Windows 11 Home (Host) & Windows Subsystem for Linux (WSL2)

### Getting Started and Installation Instructions

### Pre-requisites
* Python 3.14.7 or later
* pip (Python package manager)
* Windows Host OS (Windows 11 or later)
* Windows Subsystem for Linux (WSL2)
* Web camera

#### Installation Instructions
Once you have installed Python, pip and Windows Subsystem for Linux, it is necessary to set up and activate a Python virtual environment on WSL to create an isolated environment to keep this project's specific WSL-side dependencies separate from the global Python installation and your other folder dependencies.

1. Open your terminal inside the directory you have made for this project's WSL-side scripts and run the following commands:
   >python -m venv venv
   >source venv/bin/activate

   Note: The first command creates a folder named venv in your project directory holding a dedicated copy of the Python interpreter and package manager, while the second command activates this virtual environment.\
   Tip: Once your virtual environment is activated successfully, your terminal prompt will change to show "(venv)" at the beginning, indicating that you are within the isolated environment.

2. Install the required packages and dependencies on Windows.
   >pip install -r requirements-windows.txt

3. Install the required packages and dependencies on WSL.
   >pip install -r requirements-wsl.txt

4. On Windows, run this command to start up the server that will access your camera.
   >python win_camera_streamer.py

5. On WSL, run this command to start up the multithreaded proxy server that will receive camera frames from the Windows server and process them through the pretrained imported LibreYOLO9s model.
   >python wsl_vision_proxy.py

6. Navigate to http://localhost:5001 or the link that pops up to view the MJPEG footage.

7. Once done, press Ctrl + C for the WSL server followed by pressing Ctrl + C for the Windows server.

### System Architecture and Concurrency Model

#### System Layout

- Windows Host Layer (win_camera_streamer.py and win_capture_utils.py): Acts as the hardware capture server exposing raw laptop camera image frames
- WSL Proxy Layer (wsl_vision_proxy.py and wsl_stream_utils.py): Runs the multithreaded processing and streaming pipeline

 #### Thread Synchronisation Pipeline
<ins>Thread 1</ins>\
Frame Receiver Thread (Daemon Thread) that continuously receives raw frames from the server on Windows and updates the shared raw frame buffer

<ins>Thread 2</ins>\
Frame Processor Thread (Daemon Thread) that continuously pulls the latest raw frame from the shared raw frame buffer and executes LibreYOLO object detection on it using the LibreYOLO9s model (which is pretrained and imported). The image is annotated with box-bounding around objects, class labelling and a certainty score. The thread then updates the shared processed frame buffer.

<ins>Thread 3</ins>\
Main Flask Thread which continuously accesses the latest annotated frame from the shared processed frame buffer and serves it as an HTTP MJPEG video stream to the browser.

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

Note:
The codebase isolates lower-level hardware capture and socket management into win_capture_utils.py and wsl_stream_utils.py.
This modular approach allows the main execution scripts to focus on control flow and threading coordination with the help of custom functions
imported from the utils scripts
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

1. Request-Receive Pull Model Architecture (Communication between both servers)
   - Using a simple custom API, the Windows server is designed to only send a frame to the WSL server upon being requested.
   - This allows the proxy server carrying out the computer vision processing task to dictate the flow of data between the servers.
   - A form of rate limiting is introduced, preventing the Windows server from wasting CPU cycles to serialise and send frames that might not be processed by the WSL server
   - TCP buffer bloat is eliminated where the receiver WSL server is slower than the Windows server.
   - Network bandwidth is used efficiently and only when the processing end is ready to receive further frames

2. 3-Stage Producer-Consumer Pipeline Architecture
   - Frame receiving, frame processing and Flask MJPEG streaming over HTTP are decoupled, with thread-safe buffers used to ensure that only the latest frame is accessed by the frame processing and Flask thread.
   - Lag accumulation is thus prevented as the buffers are constantly being updated by each producer thread for the consumer threads downstream to access.
   - The buffers are implemented by defining a SharedFrameBuffer class with thread locks abstracted away.
   - The main Flask thread also always remains unblocked by the processing and frame receiving tasks handled separately in the server.

3. MJPEG Streaming with Flask Main Thread over HTTP
   - Many legacy browsers support MJPEG streaming over HTTP.
   - No plugins, extensions or JavaScript processing is required generally by clients viewing the footage, thus allowing footage to be streamed with low latency and low power on client devices
  
#### Limitations

1. Currently, this MVP application cannot support more than 1 user accessing the HTTP server to view the MJPEG footage. Hence, further configuration of the server and Flask application would be necessary to allow support for multiple users concurrently.

2. Given that this project is implemented on developmental servers, the true limits of frame processing are difficult to estimate. Furthermore, for further use of this framework in the future to cater to more specific use cases, further guards against invalid or malicious user input would be necessary.

3. This project, in its current version, was tested on a consumer laptop and operated across the Windows host OS and a virtual machine-based Ubuntu OS. Implementing this project across 2 separate machines running different Operating Systems presents a scaling challenge, especially with regards to establishing secure connections and dealing with fluctuations in power and socket network availability.

### Acknowledgements

#### AI Usage

* Special thanks to CS50's Duck Debugger AI and Gemini (Google's AI Collaborator) for assistance with debugging and structuring project documentation
* All AI usage was conducted in accordance with the CS50x Course's Academic Honesty clause, with non-negotiable emphasis on amplifying and NOT supplanting my productivity with AI. This is also aligned with my belief that AI should be a helpful programming tool and NOT the driver of application programming decisionmaking.

#### TO CS50x Staff at Harvard
* The programming knowledge you have imbued me with extends far beyond the languages and tech stacks covered in the course syllabus. I am grateful to the CS50 Staff for demystifying the world of full-stack programming and giving me the chance to build my maiden project.
* Beyond academics, the patience and commitment displayed by the CS50x Staff will stick with me for a long time.

### Further citations and notices can be viewed in the THIRD-PARTY-NOTICES.md file in accordance with licensing requirements as well as the comments on my code in my codebase.

### Please refer to LICENSE.md for permissions and copyright matters, thank you.
