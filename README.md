# whiteboard

A webcam-based **air whiteboard** built with **Python**, **OpenCV**, and **MediaPipe**.

Draw in the air by pinching your thumb and index finger together. Release the pinch to lift the pen. Use two fingers to erase. Make a fist to clear the canvas.

Basically: your hand becomes the mouse.

---

## demo

![Whiteboard Demo](assets/demo.gif)

---

## wat dat mean?

Whiteboard turns your webcam into a gesture-controlled drawing board.

The app:

- opens your webcam
- detects your hand using MediaPipe
- tracks hand landmarks in real time
- detects pinch gestures using your thumb + index finger
- draws while pinching
- stops drawing when you release the pinch
- erases with an index + middle finger pose
- clears the canvas when you hold a fist
- smooths hand movement so strokes don’t look insanely jittery
- displays the final drawing directly on top of the webcam feed

Simple idea:

```text
pinch thumb + index finger → pen down
release pinch              → pen up
move hand while pinching   → draw stroke
index + middle fingers up  → eraser
fist                       → clear canvas
```

---

## features

- real-time webcam input
- hand tracking using MediaPipe
- pinch-to-draw interaction
- two-finger eraser mode
- fist-to-clear gesture
- smooth stroke rendering
- anti-jump protection for messy hand tracking
- adjustable pen width
- adjustable smoothing
- pen up / drawing / erasing / clearing mode display
- lightweight Python codebase
- Windows `run.bat` included

---

## tech stack

- Python
- OpenCV
- MediaPipe
- NumPy

---

## how it works

MediaPipe detects hand landmarks from the webcam.

The app mainly watches these points:

```text
thumb tip
index finger tip
middle finger tip
finger joints
```

Then it checks the hand pose:

```text
thumb + index close together → drawing mode
index + middle up            → eraser mode
all fingers down             → clear canvas
anything else                → pen up
```

When drawing mode is active, OpenCV draws a stroke between the previous hand point and the current hand point.

The canvas is then layered over the webcam feed.

---

## controls

```text
pinch thumb + index finger   draw
release pinch                pen up
index + middle fingers up    erase
fist                         clear canvas

[                            decrease pen width
]                            increase pen width

,                            decrease smoothing
.                            increase smoothing

q / ESC                      quit
```

---

## install

Clone the repo:

```bash
git clone https://github.com/oaln04/whiteboard.git
cd whiteboard
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the app:

```bash
python app.py
```

---

## quick run on Windows

After setting it up once, just double-click:

```text
run.bat
```

or run:

```bash
run.bat
```

---

## requirements

Pinned versions are used so the project runs consistently.

```txt
opencv-python==4.10.0.84
mediapipe==0.10.21
numpy==1.26.4
```

---
