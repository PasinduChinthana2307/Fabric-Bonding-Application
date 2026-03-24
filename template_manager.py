import os
import numpy as np
import cv2



def save_template(part_number, cloth_contour, points_list, shape_mask,image_upload):
    base_path = "data"
    part_path = os.path.join(base_path, part_number)

    os.makedirs(part_path, exist_ok=True)
    cv2.imwrite(os.path.join(part_path, "image.jpg"), image_upload)
    np.save(os.path.join(part_path, "contour.npy"), cloth_contour)
    np.save(os.path.join(part_path, "points.npy"), points_list)
    np.save(os.path.join(part_path, "mask.npy"), shape_mask)

    print("Template saved at:", part_path)