import cv2
import mediapipe as mp
import numpy as np
import time
import winsound
import smtplib
from email.mime.text import MIMEText
from twilio.rest import Client

# ----------------------------
# TWILIO SMS SETUP
# ----------------------------
account_sid = "ACee885adb397dddac9990e21c54a91c1d"
auth_token = "50b340f70ffe2614232d625f2667da43"
twilio_number = "+12605602582"
target_number = "+918075367114"

client = Client(account_sid, auth_token)
last_sms_time = 0

def send_sms():
    global last_sms_time

    if time.time() - last_sms_time < 30:
        return

    try:
        message = client.messages.create(
            body="🚨 FALL DETECTED! Emergency!",
            from_=twilio_number,
            to=target_number
        )
        print("SMS sent:", message.sid)
        last_sms_time = time.time()
    except Exception as e:
        print("SMS ERROR:", e)

# ----------------------------
# EMAIL FUNCTION
# ----------------------------
def send_email():
    sender_email = "meditrack35@gmail.com"
    receiver_email = "meditrack35@gmail.com"
    app_password = "bfrhrgtzwadxjncw"

    subject = "EMERGENCY ALERT!"
    body = "Fall detected! Immediate attention required."

    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = receiver_email

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(msg)
        server.quit()
        print("Email sent successfully!")
    except Exception as e:
        print("Error sending email:", e)

# ----------------------------
# CAMERA SETUP
# ----------------------------
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(3, 640)
cap.set(4, 480)
time.sleep(2)

if not cap.isOpened():
    print("ERROR: Camera not working")
    exit()

# ----------------------------
# MediaPipe Setup
# ----------------------------
mp_pose = mp.solutions.pose
pose = mp_pose.Pose()
mp_drawing = mp.solutions.drawing_utils

# ----------------------------
# VARIABLES
# ----------------------------
previous_shoulder_y = None
previous_posture = "Unknown"
posture_change_time = time.time()

fall_detected = False
fall_time = 0
alarm_played = False
email_sent = False
sms_sent = False

# ----------------------------
# ANGLE FUNCTION
# ----------------------------
def calculate_angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)

    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = abs(radians * 180.0 / np.pi)

    if angle > 180:
        angle = 360 - angle

    return angle

# ----------------------------
# MAIN LOOP
# ----------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        print("Camera not working")
        break

    frame = cv2.flip(frame, 1)

    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(image)
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    posture = "No Person"

    if results.pose_landmarks:
        lm = results.pose_landmarks.landmark

        shoulder = [lm[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                    lm[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]

        hip = [lm[mp_pose.PoseLandmark.LEFT_HIP.value].x,
               lm[mp_pose.PoseLandmark.LEFT_HIP.value].y]

        knee = [lm[mp_pose.PoseLandmark.LEFT_KNEE.value].x,
                lm[mp_pose.PoseLandmark.LEFT_KNEE.value].y]

        ankle = [lm[mp_pose.PoseLandmark.LEFT_ANKLE.value].x,
                 lm[mp_pose.PoseLandmark.LEFT_ANKLE.value].y]

        # ----------------------------
        # ANGLES
        # ----------------------------
        hip_angle = calculate_angle(shoulder, hip, knee)
        knee_angle = calculate_angle(hip, knee, ankle)
        body_angle = calculate_angle(shoulder, hip, ankle)

        # ----------------------------
        # IMPROVED POSTURE DETECTION
        # ----------------------------
        shoulder_hip_y_diff = abs(shoulder[1] - hip[1])
        shoulder_hip_x_diff = abs(shoulder[0] - hip[0])

        if hip_angle > 160 and knee_angle > 160:
            posture = "Standing"

        elif hip_angle < 140 and knee_angle < 140:
            posture = "Sitting"

        # ✅ IMPROVED LYING DETECTION
        elif shoulder_hip_y_diff < 0.1 and (shoulder_hip_x_diff > 0.15 or body_angle > 150):
            posture = "Lying Down"

        current_time = time.time()

        if posture != previous_posture:
            posture_change_time = current_time

        # ----------------------------
        # FALL DETECTION
        # ----------------------------
        if previous_shoulder_y is not None:
            drop_speed = shoulder[1] - previous_shoulder_y
            if drop_speed > 0.07:
                fall_detected = True
                fall_time = current_time

        if previous_posture == "Standing" and posture == "Lying Down":
            if current_time - posture_change_time < 5:
                fall_detected = True
                fall_time = current_time

        previous_shoulder_y = shoulder[1]
        previous_posture = posture

        mp_drawing.draw_landmarks(
            image,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS
        )

    # ----------------------------
    # DISPLAY
    # ----------------------------
    cv2.putText(image, f"Posture: {posture}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0, 255, 0), 2)

    cv2.putText(image, time.strftime("%H:%M:%S"),
                (450, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 255), 2)

    # ----------------------------
    # FALL ALERT SYSTEM
    # ----------------------------
    if fall_detected:
        cv2.putText(image,
                    "EMERGENCY! FALL DETECTED!",
                    (50, 100),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    3)

        filename = f"fall_{int(time.time())}.jpg"
        cv2.imwrite(filename, image)

        if not alarm_played:
            for i in range(5):
                winsound.Beep(2000, 200)
                winsound.Beep(800, 200)
            alarm_played = True

        if not email_sent:
            send_email()
            email_sent = True

        if not sms_sent:
            send_sms()
            sms_sent = True

        if time.time() - fall_time > 5:
            fall_detected = False
            alarm_played = False
            email_sent = False
            sms_sent = False

    cv2.imshow("Meditrack System", image)

    if cv2.waitKey(10) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()