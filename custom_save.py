def run_cv_process(NUM_POINTS):
    import cv2
    import numpy as np

    points_list = []

    def mouse_click(event, x, y, flags, param):
        nonlocal points_list, display_image
        
        if event == cv2.EVENT_LBUTTONDOWN and len(points_list) < NUM_POINTS:
            points_list.append((x, y))

            cv2.circle(display_image, (x, y), 5, (0, 0, 255), -1)

            cv2.putText(display_image,
                        str(len(points_list)),
                        (x+5, y-5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (255,0,0),
                        1)

            cv2.imshow("Select Points", display_image)

            if len(points_list) == NUM_POINTS:
                print("All points selected. Press 's' to save.")

    # Load image
    image_upload = cv2.imread("im_2.jpeg")

    if image_upload is None:
        print("Image not loaded")
        return None, None, None

    image = cv2.resize(image_upload, (600, 600))

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Background mask
    lower_bg = np.array([0, 0, 170])
    upper_bg = np.array([180, 40, 255])
    bg_mask = cv2.inRange(hsv, lower_bg, upper_bg)

    # Shape mask
    shape_mask = cv2.bitwise_not(bg_mask)

    # ✅ Morphology (important)
    kernel = np.ones((3, 3), np.uint8)
    shape_mask = cv2.morphologyEx(shape_mask, cv2.MORPH_CLOSE, kernel)
    shape_mask = cv2.morphologyEx(shape_mask, cv2.MORPH_OPEN, kernel)

    # Contours
    contours, _ = cv2.findContours(shape_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if len(contours) == 0:
        print("No cloth detected")
        return None, None, None

    cloth_contour = max(contours, key=cv2.contourArea)

    # Display
    display_image = image.copy()
    cv2.drawContours(display_image, [cloth_contour], -1, (0,255,0), 2)

    cv2.imshow("Select Points", display_image)
    cv2.setMouseCallback("Select Points", mouse_click)

    print("Click", NUM_POINTS, "bonding points.")
    print("Press 'Enter' to save template.")

    # Wait
    while True:
        key = cv2.waitKey(1) & 0xFF
        if (key == 13 or key == 10) and len(points_list) == NUM_POINTS:
            break

    cv2.destroyAllWindows()

    return cloth_contour, points_list, shape_mask, image_upload