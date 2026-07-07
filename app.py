import cv2
import mediapipe as mp
import numpy as np
import math

def pinch_distance(hand_landmarks):
    thumb_tip = hand_landmarks.landmark[4]
    index_tip = hand_landmarks.landmark[8]
    return math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)

def is_pinching(hand_landmarks, threshold=0.05):
    return pinch_distance(hand_landmarks) < threshold

def landmark_distance(hand_landmarks, first, second):
    first_point = hand_landmarks.landmark[first]
    second_point = hand_landmarks.landmark[second]
    return math.hypot(first_point.x - second_point.x, first_point.y - second_point.y)

def pinch_point(hand_landmarks, width, height):
    thumb_tip = hand_landmarks.landmark[4]
    index_tip = hand_landmarks.landmark[8]
    x = int((thumb_tip.x + index_tip.x) * 0.5 * width)
    y = int((thumb_tip.y + index_tip.y) * 0.5 * height)
    return x, y

def screen_point(point):
    return int(round(point[0])), int(round(point[1]))

def draw_stroke(canvas, start, end, color, width):
    distance = math.hypot(end[0] - start[0], end[1] - start[1])
    steps = max(1, int(distance / STROKE_STAMP_SPACING))
    radius = max(1, width // 2)

    cv2.line(canvas, start, end, color, width, cv2.LINE_AA)
    for step in range(steps + 1):
        t = step / steps
        point = (
            int(round(start[0] + (end[0] - start[0]) * t)),
            int(round(start[1] + (end[1] - start[1]) * t)),
        )
        cv2.circle(canvas, point, radius, color, -1, cv2.LINE_AA)

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    max_num_hands=1,
    model_complexity=0,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
canvas = None
prev_point = None
smooth_point = None
pinch_active = False
missing_hand_counter = 0
draw_gap_counter = 0
jump_counter = 0
raw_jump_counter = 0
last_raw_point = None

def fingers_up(hand_landmarks):
    tips = [8, 12, 16, 20]
    fingers = []
    for tip in tips:
        fingers.append(1 if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y else 0)
    return fingers

def is_eraser_pose(hand_landmarks, fingers):
    two_finger_pose = fingers == [1, 1, 0, 0]
    hand_width = max(landmark_distance(hand_landmarks, 5, 17), 0.01)
    thumb_clear = pinch_distance(hand_landmarks) > hand_width * ERASER_THUMB_CLEAR_RATIO
    fingers_together = landmark_distance(hand_landmarks, 8, 12) < hand_width * ERASER_FINGER_SPREAD_RATIO
    return two_finger_pose and thumb_clear and fingers_together

fist_counter = 0
FIST_THRESHOLD = 32  # Number of frames to detect a fist before clearing
DRAW_SWITCH_THRESHOLD = 1  # Drawing should feel immediate once a pinch is detected
ERASE_SWITCH_THRESHOLD = 10  # Erasing should be more deliberate than drawing
PEN_UP_SWITCH_THRESHOLD = 3
NO_HAND_GRACE_FRAMES = 2
DRAW_GAP_GRACE_FRAMES = 2
CAMERA_DRAIN_FRAMES = 1
SHOW_HAND_LANDMARKS = False
PINCH_START_THRESHOLD = 0.055
PINCH_RELEASE_THRESHOLD = 0.075
ERASER_THUMB_CLEAR_RATIO = 0.75
ERASER_FINGER_SPREAD_RATIO = 0.9
POINT_SMOOTHING = 0.52
FAST_POINT_SMOOTHING = 0.82
SMOOTHING_STEP = 0.04
MIN_POINT_SMOOTHING = 0.20
MAX_POINT_SMOOTHING = 0.86
FAST_MOVE_DISTANCE = 80
LINE_JUMP_RESET_DISTANCE = 160
JUMP_RESET_FRAMES = 3
RAW_OUTLIER_DISTANCE = 140
RAW_OUTLIER_RESET_FRAMES = 3
PEN_WIDTH = 8
PEN_WIDTH_MIN = 4
PEN_WIDTH_MAX = 16
PEN_COLOR = (0, 0, 255)
STROKE_STAMP_SPACING = 3
ERASER_RADIUS = 34

MODE_DRAWING = "DRAWING"
MODE_ERASING = "ERASING"
MODE_PEN_UP = "PEN UP"
MODE_CLEARING = "CLEARING..."

active_mode = MODE_PEN_UP
draw_counter = 0
erase_counter = 0
pen_up_counter = 0
mode_colors = {
    MODE_DRAWING: (0, 0, 255),
    MODE_ERASING: (255, 255, 255),
    MODE_PEN_UP: (0, 255, 255),
    MODE_CLEARING: (0, 255, 255),
}

while True:
    for _ in range(CAMERA_DRAIN_FRAMES):
        cap.grab()

    success, frame = cap.retrieve()
    if not success:
        break

    frame = cv2.flip(frame, 1)
    if canvas is None:
        canvas = np.zeros_like(frame)
        
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    results = hands.process(rgb_frame)
    clearing = False
    cursor_point = None
    eraser_point = None

    if results.multi_hand_landmarks:
        missing_hand_counter = 0
        for hand_landmarks in results.multi_hand_landmarks:
            if SHOW_HAND_LANDMARKS:
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            h, w, _ = frame.shape
            index_tip = hand_landmarks.landmark[8]
            middle_tip = hand_landmarks.landmark[12]
            x, y = pinch_point(hand_landmarks, w, h)
            eraser_x = int((index_tip.x + middle_tip.x) * 0.5 * w)
            eraser_y = int((index_tip.y + middle_tip.y) * 0.5 * h)

            fingers = fingers_up(hand_landmarks)
            pinching = pinch_distance(hand_landmarks) < (
                PINCH_RELEASE_THRESHOLD if pinch_active else PINCH_START_THRESHOLD
            )
            pinch_active = pinching
            erasing_pose = is_eraser_pose(hand_landmarks, fingers)
            fist_pose = fingers == [0, 0, 0, 0] and not pinching

            if fist_pose:  # fist -> clear
                prev_point = None
                smooth_point = None
                pinch_active = False
                draw_gap_counter = 0
                jump_counter = 0
                raw_jump_counter = 0
                last_raw_point = None
                fist_counter += 1
                clearing = True
                active_mode = MODE_PEN_UP
                draw_counter = 0
                erase_counter = 0
                pen_up_counter = 0
                if fist_counter >= FIST_THRESHOLD:
                    canvas = np.zeros_like(frame)
                    fist_counter = 0

            else:
                fist_counter = 0

                if pinching:  # pinch -> draw
                    raw_mode = MODE_DRAWING
                elif erasing_pose:  # index + middle -> erase
                    raw_mode = MODE_ERASING
                else:  # pen up
                    raw_mode = MODE_PEN_UP

                can_draw = raw_mode == MODE_DRAWING
                if can_draw:
                    draw_gap_counter = 0
                    detected_mode = MODE_DRAWING
                elif active_mode == MODE_DRAWING:
                    draw_gap_counter += 1
                    detected_mode = MODE_DRAWING if draw_gap_counter <= DRAW_GAP_GRACE_FRAMES else MODE_PEN_UP
                    prev_point = None
                    smooth_point = None
                    jump_counter = 0
                    raw_jump_counter = 0
                    last_raw_point = None
                else:
                    draw_gap_counter = 0
                    detected_mode = raw_mode

                if detected_mode == MODE_DRAWING:
                    draw_counter += 1
                    erase_counter = 0
                    pen_up_counter = 0
                    if draw_counter >= DRAW_SWITCH_THRESHOLD:
                        if active_mode != MODE_DRAWING:
                            prev_point = None
                            jump_counter = 0
                            raw_jump_counter = 0
                            last_raw_point = None
                        active_mode = MODE_DRAWING
                elif detected_mode == MODE_ERASING:
                    erase_counter += 1
                    draw_counter = 0
                    pen_up_counter = 0
                    if erase_counter >= ERASE_SWITCH_THRESHOLD:
                        if active_mode != MODE_ERASING:
                            prev_point = None
                            smooth_point = None
                            jump_counter = 0
                            raw_jump_counter = 0
                            last_raw_point = None
                        active_mode = MODE_ERASING
                else:
                    pen_up_counter += 1
                    draw_counter = 0
                    erase_counter = 0
                    if pen_up_counter >= PEN_UP_SWITCH_THRESHOLD:
                        active_mode = MODE_PEN_UP
                        prev_point = None
                        smooth_point = None
                        jump_counter = 0
                        raw_jump_counter = 0
                        last_raw_point = None

                if can_draw:
                    raw_point = (x, y)
                    if smooth_point is None:
                        smooth_point = (float(x), float(y))
                        last_raw_point = raw_point
                        raw_jump_counter = 0
                    else:
                        if last_raw_point is None:
                            last_raw_point = raw_point

                        raw_distance = math.hypot(x - last_raw_point[0], y - last_raw_point[1])
                        if raw_distance > RAW_OUTLIER_DISTANCE:
                            raw_jump_counter += 1
                            if raw_jump_counter >= RAW_OUTLIER_RESET_FRAMES:
                                smooth_point = (float(x), float(y))
                                last_raw_point = raw_point
                                prev_point = None
                                raw_jump_counter = 0
                        else:
                            raw_jump_counter = 0
                            last_raw_point = raw_point
                            movement = math.hypot(x - smooth_point[0], y - smooth_point[1])
                            point_smoothing = (
                                FAST_POINT_SMOOTHING
                                if movement > FAST_MOVE_DISTANCE
                                else POINT_SMOOTHING
                            )
                            smooth_point = (
                                smooth_point[0] * (1 - point_smoothing) + x * point_smoothing,
                                smooth_point[1] * (1 - point_smoothing) + y * point_smoothing,
                            )
                    cursor_point = screen_point(smooth_point)
                elif raw_mode == MODE_ERASING:
                    eraser_point = (eraser_x, eraser_y)

                if active_mode == detected_mode == MODE_ERASING:
                    eraser_point = (eraser_x, eraser_y)
                    cv2.circle(canvas, (eraser_x, eraser_y), ERASER_RADIUS, (0, 0, 0), -1)
                    prev_point = None
                    smooth_point = None
                    pinch_active = False
                    draw_gap_counter = 0
                    jump_counter = 0
                    raw_jump_counter = 0
                    last_raw_point = None
                elif active_mode == detected_mode == MODE_DRAWING and can_draw:
                    draw_point = screen_point(smooth_point) if smooth_point is not None else (x, y)
                    if prev_point is not None:
                        jump_distance = math.hypot(draw_point[0] - prev_point[0], draw_point[1] - prev_point[1])
                        if jump_distance <= LINE_JUMP_RESET_DISTANCE:
                            draw_stroke(canvas, prev_point, draw_point, PEN_COLOR, PEN_WIDTH)
                            prev_point = draw_point
                            jump_counter = 0
                        else:
                            jump_counter += 1
                            if jump_counter >= JUMP_RESET_FRAMES:
                                prev_point = draw_point
                                jump_counter = 0
                    else:
                        draw_stroke(canvas, draw_point, draw_point, PEN_COLOR, PEN_WIDTH)
                        prev_point = draw_point
                        jump_counter = 0
                elif active_mode == detected_mode == MODE_PEN_UP:
                    prev_point = None
                    smooth_point = None
                    jump_counter = 0
                    raw_jump_counter = 0
                    last_raw_point = None
    else:
        fist_counter = 0
        draw_counter = 0
        erase_counter = 0
        missing_hand_counter += 1
        pen_up_counter += 1
        if missing_hand_counter >= NO_HAND_GRACE_FRAMES:
            prev_point = None
            smooth_point = None
            pinch_active = False
            draw_gap_counter = 0
            jump_counter = 0
            raw_jump_counter = 0
            last_raw_point = None
        if pen_up_counter >= PEN_UP_SWITCH_THRESHOLD:
            active_mode = MODE_PEN_UP

    combined = frame.copy()
    canvas_mask = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY) > 0
    combined[canvas_mask] = canvas[canvas_mask]

    if cursor_point is not None:
        cv2.circle(combined, cursor_point, 9, (255, 255, 255), 2)
        cv2.circle(combined, cursor_point, 5, (0, 0, 255), 1)

    if eraser_point is not None:
        cv2.circle(combined, eraser_point, ERASER_RADIUS, (255, 255, 255), 2)

    display_mode = MODE_CLEARING if clearing else active_mode
    cv2.putText(
        combined,
        display_mode,
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        mode_colors[display_mode],
        2,
        cv2.LINE_AA,
    )
    cv2.imshow("Whiteboard", combined)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break
    elif key == ord('['):
        PEN_WIDTH = max(PEN_WIDTH_MIN, PEN_WIDTH - 1)
    elif key == ord(']'):
        PEN_WIDTH = min(PEN_WIDTH_MAX, PEN_WIDTH + 1)
    elif key == ord(','):
        POINT_SMOOTHING = max(MIN_POINT_SMOOTHING, POINT_SMOOTHING - SMOOTHING_STEP)
        FAST_POINT_SMOOTHING = max(POINT_SMOOTHING, FAST_POINT_SMOOTHING - SMOOTHING_STEP)
    elif key == ord('.'):
        POINT_SMOOTHING = min(MAX_POINT_SMOOTHING, POINT_SMOOTHING + SMOOTHING_STEP)
        FAST_POINT_SMOOTHING = min(1.0, max(POINT_SMOOTHING, FAST_POINT_SMOOTHING + SMOOTHING_STEP))

cap.release()
cv2.destroyAllWindows()
