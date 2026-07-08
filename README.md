# whiteboard

A simple webcam-based **air whiteboard** built with **Python**, **OpenCV**, and **MediaPipe**.

The app tracks your hand through the webcam and lets you draw on a digital canvas by pinching your fingers together. When your fingers are apart, the pen lifts up. Basically: draw in the air using hand gestures.

---

## demo

![Whiteboard Demo](assets/demo.gif)

---

## wat Dat Mean?

Whiteboard turns your webcam into a gesture-controlled drawing board.

The app:

- opens your webcam
- detects your hand using MediaPipe
- tracks hand landmarks in real time
- detects when your thumb and index finger are pinching
- draws on the canvas while pinching
- stops drawing when you release the pinch
- displays the webcam feed with drawing feedback

Simple idea:

```text
pinch fingers together   → pen down
release fingers          → pen up
move hand while pinching → draw stroke
index & middle fingers up → eraser
fist → clear canvas
```

---

## features

- Real-time webcam input
- Hand tracking using MediaPipe
- Pinch detection using thumb + index finger landmarks
- Air drawing with hand movement
- Smooth stroke rendering
- Pen up / pen down state display
- OpenCV drawing canvas
- Lightweight Python codebase
- Windows run script included

---

## tech Stack

- Python
- OpenCV
- MediaPipe
- NumPy

---

## how To Use?

clone repo
double click run.bat
gg

---

## required

The dependency versions are pinned so the project runs consistently.

```txt
opencv-python==4.10.0.84
mediapipe==0.10.21
numpy==1.26.4
```

---
