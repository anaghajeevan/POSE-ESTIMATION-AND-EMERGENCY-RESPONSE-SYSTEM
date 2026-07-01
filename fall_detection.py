import cv2
from mediapipe.python.solutions import pose, drawing_utils

# Initialize Pose
pose_detector = pose.Pose(
    static_image_mode=False,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)
mp_drawing = drawing_utils
POSE_CONNECTIONS = pose.POSE_CONNECTIONS

# Open webcam
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Flip for mirror view
    frame = cv2.flip(frame, 1)

    # Convert BGR to RGB
    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose_detector.process(image)

    # Convert back to BGR
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    # Draw skeleton
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            image,
            results.pose_landmarks,
            POSE_CONNECTIONS
        )

        # Fall detection
        try:
            left_shoulder = results.pose_landmarks.landmark[pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = results.pose_landmarks.landmark[pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = results.pose_landmarks.landmark[pose.PoseLandmark.LEFT_HIP]
            right_hip = results.pose_landmarks.landmark[pose.PoseLandmark.RIGHT_HIP]

            torso_angle = abs((left_shoulder.y + right_shoulder.y)/2 - (left_hip.y + right_hip.y)/2)
            if torso_angle < 0.1:
                cv2.putText(image, "FALL DETECTED", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
        except:
            pass

    # Show camera feed
    cv2.imshow("Fall Detection", image)

    # Quit on 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()