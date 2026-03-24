def auto_generate_points(image_path, margin, num_points):
    import cv2
    import numpy as np

    # Load image
    image_upload = cv2.imread(image_path)
    if image_upload is None:
        print("Image not loaded")
        return None, None, None

    image = cv2.resize(image_upload, (600, 600))

    # Convert to HSV
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Detect white background
    lower_bg = np.array([0, 0, 170])
    upper_bg = np.array([180, 40, 255])
    bg_mask = cv2.inRange(hsv, lower_bg, upper_bg)

    # Shape mask
    shape_mask = cv2.bitwise_not(bg_mask)

    # Morphology cleanup
    kernel = np.ones((3, 3), np.uint8)
    shape_mask = cv2.morphologyEx(shape_mask, cv2.MORPH_CLOSE, kernel)
    shape_mask = cv2.morphologyEx(shape_mask, cv2.MORPH_OPEN, kernel)

    # Distance transform
    dist_transform = cv2.distanceTransform(shape_mask, cv2.DIST_L2, 5)

    # Find contours
    contours, _ = cv2.findContours(shape_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

    # Output image
    output = image.copy()
    output[shape_mask > 0] = (0, 0, 0)

    points_list = []

    for cnt in contours:
        n = min(num_points, len(cnt))
        indices = np.linspace(0, len(cnt) - 1, n, dtype=int)

        for idx in indices:
            x, y = cnt[idx][0]

            # Gradient (approx)
            gx = dist_transform[y, min(x+1, dist_transform.shape[1]-1)] - dist_transform[y, max(x-1, 0)]
            gy = dist_transform[min(y+1, dist_transform.shape[0]-1), x] - dist_transform[max(y-1, 0), x]

            length = np.sqrt(gx**2 + gy**2)

            if length != 0:
                gx /= length
                gy /= length

            # Move inward
            new_x = int(x + gx * margin)
            new_y = int(y + gy * margin)

            points_list.append((new_x, new_y))

            # Draw points
            cv2.circle(output, (new_x, new_y), 5, (0, 0, 255), -1)

    print("Generated points:", points_list[:-1])

    return points_list, output, shape_mask