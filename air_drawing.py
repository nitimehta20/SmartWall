
import cv2
import mediapipe as mp
import numpy as np
import math

# Initialize MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Open webcam
camera = cv2.VideoCapture(0)

# Drawing canvas
canvas = None
previous_x, previous_y = 0, 0

# Neon colour (BGR)
NEON = (255, 0, 255)

print("SMARTWALL NEON AIR DRAWING STARTED!")
print("Raise only your index finger to draw.")
print("Press C to clear and Q to quit.")

while camera.isOpened():

    success, frame = camera.read()

    if not success:
        break

    frame = cv2.flip(frame, 1)

    height, width, _ = frame.shape

    if canvas is None:
        canvas = np.zeros_like(frame)

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)

    if results.multi_hand_landmarks:

        for hand in results.multi_hand_landmarks:

            # Get index and middle finger landmarks
            index_tip = hand.landmark[8]
            index_pip = hand.landmark[6]

            middle_tip = hand.landmark[12]
            middle_pip = hand.landmark[10]

            x = int(index_tip.x * width)
            y = int(index_tip.y * height)

            # Finger position detection
            index_up = index_tip.y < index_pip.y
            middle_up = middle_tip.y < middle_pip.y

            # Draw only when index finger is up
            # and middle finger is down
            if index_up and not middle_up:

                if previous_x == 0:
                    previous_x, previous_y = x, y

                # Draw neon line
                cv2.line(
                    canvas,
                    (previous_x, previous_y),
                    (x, y),
                    NEON,
                    8
                )

                # Add glowing effect
                cv2.circle(canvas, (x, y), 12, NEON, -1)

            else:
                previous_x, previous_y = 0, 0

            # Draw hand landmarks
            mp_draw.draw_landmarks(
                frame,
                hand,
                mp_hands.HAND_CONNECTIONS
            )

            # Highlight index fingertip
            cv2.circle(frame, (x, y), 10, (0, 255, 255), -1)

    else:
        previous_x, previous_y = 0, 0

    # Create neon glow
    glow = cv2.GaussianBlur(canvas, (21, 21), 0)

    # Combine original frame, glow and drawing
    frame = cv2.addWeighted(frame, 1, glow, 0.8, 0)
    frame = cv2.addWeighted(frame, 1, canvas, 1, 0)

    # Instructions
    cv2.putText(
        frame,
        "SMARTWALL - NEON AIR DRAWING",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        "Index finger up: DRAW | C: CLEAR | Q: EXIT",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 255),
        1
    )

    cv2.imshow("SmartWall - Air Drawing", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord('c'):
        canvas = np.zeros_like(frame)
        previous_x, previous_y = 0, 0

    elif key == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()
hands.close()

print("SMARTWALL AIR DRAWING STOPPED!")
