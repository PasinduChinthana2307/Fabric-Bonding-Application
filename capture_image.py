import cv2

def capture_image_live(camera_index=0):
    
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print("Could not open camera")
        return None

    ret, frame = cap.read()
    cap.release()

    if not ret:
        print("Failed to capture image")
        return None

    return frame