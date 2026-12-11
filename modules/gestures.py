
import cv2
import mediapipe as mp
import math


class GestureController:

    def __init__(self):

        self.mp_hands = mp.solutions.hands

        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )

        self.pinch_threshold = 0.05

    def set_sensitivity(self, value):

        # Higher sensitivity means easier pinch detection
        self.pinch_threshold = value

    def detect(self, frame):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if not results.multi_hand_landmarks:
            return None

        hand = results.multi_hand_landmarks[0]
        landmarks = hand.landmark

        index_tip = landmarks[8]
        thumb_tip = landmarks[4]
        middle_tip = landmarks[12]
        ring_tip = landmarks[16]
        pinky_tip = landmarks[20]

        # Pinch detection
        distance = math.dist(
            (index_tip.x, index_tip.y),
            (thumb_tip.x, thumb_tip.y)
        )

        pinch = distance < self.pinch_threshold

        # Individual finger detection
        index_up = index_tip.y < landmarks[6].y
        middle_up = middle_tip.y < landmarks[10].y
        ring_up = ring_tip.y < landmarks[14].y
        pinky_up = pinky_tip.y < landmarks[18].y

        # Open palm
        open_palm = (
            index_up and
            middle_up and
            ring_up and
            pinky_up
        )

        # Drawing: index finger only
        draw = index_up and not middle_up

        # Eraser: index + middle fingers
        erase = (
            index_up and
            middle_up and
            not ring_up and
            not pinky_up
        )

        return {
            "x": index_tip.x,
            "y": index_tip.y,
            "pinch": pinch,
            "open_palm": open_palm,
            "draw": draw,
            "erase": erase
        }

    def close(self):
        self.hands.close()
