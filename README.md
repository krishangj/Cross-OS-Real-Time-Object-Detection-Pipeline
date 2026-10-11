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
Environments: Microsoft Windows 11 Home (Host) & Windows Subsystem for Linux (WSL2)\

### System Architecture and Concurrency Model

#### System Layout

- Windows Host Layer (win_camera_streamer.py and win_capture_utils.py): Acts as the hardware capture server exposing raw laptop camera image frames
- WSL Proxy Layer (wsl_vision_proxy.py and wsl_stream_utils.py): Runs the multithreaded processing and streaming pipeline

 #### Thread Synchronisation Pipeline
<ins>Thread 1</ins>\
Frame Receiver Thread (Daemon Thread) that continuously receives raw frames from the server on Windows and updates the shared raw frame buffer\

<ins>Thread 2</ins>\
Frame Processor Thread (Daemon Thread) that continuously pulls the latest raw frame from the shared raw frame buffer and executes LibreYOLO object detection on it using the LibreYOLO9s model (which is pretrained and imported). The image is annotated with box-bounding around objects, class labelling and a certainty score. The thread then updates the shared processed frame buffer\

<ins>Thread 3</ins>\
Main Flask Thread which continuously accesses the latest annotated frame from the shared processed frame buffer and serves it as an HTTP MJPEG video stream to the browser\
