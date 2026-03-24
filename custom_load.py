def run_matching(ref_image_path, ref_points_path, new_image_path):
    import cv2
    import numpy as np

    # Load reference image + points
    ref_image = cv2.imread(ref_image_path)
    ref_points = np.load(ref_points_path, allow_pickle=True)

    if ref_image is None:
        print("Reference image not loaded")
        return None, None

    ref_image = cv2.resize(ref_image, (600, 600))
    ref_gray = cv2.cvtColor(ref_image, cv2.COLOR_BGR2GRAY)

    # Load new image
    new_image = cv2.imread(new_image_path)
    if new_image is None:
        print("New image not loaded")
        return None, None

    new_image = cv2.resize(new_image, (600, 600))
    new_gray = cv2.cvtColor(new_image, cv2.COLOR_BGR2GRAY)

    # ORB detector
    orb = cv2.ORB_create(2000)

    kp1, des1 = orb.detectAndCompute(ref_gray, None)
    kp2, des2 = orb.detectAndCompute(new_gray, None)

    # Safety check
    if des1 is None or des2 is None:
        print("Feature detection failed")
        return None, None

    # Match features
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)
    matches = sorted(matches, key=lambda x: x.distance)

    # Need enough matches
    if len(matches) < 4:
        print("Not enough matches")
        return None, None

    # Extract matched points
    src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1,1,2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1,1,2)

    # Homography
    H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)

    if H is None:
        print("Homography failed")
        return None, None

    # Transform reference points
    ref_points_np = np.float32(ref_points).reshape(-1,1,2)
    transformed_points = cv2.perspectiveTransform(ref_points_np, H)
    transformed_points = transformed_points.reshape(-1,2).astype(int)

    # Draw result
    output = new_image.copy()
    for p in transformed_points:
        cv2.circle(output, tuple(p), 6, (0,0,255), -1)

    return transformed_points, output