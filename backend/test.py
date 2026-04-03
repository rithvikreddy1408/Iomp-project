import os
import cv2
import numpy as np
from rembg import remove

def test():
    # Load user image (use outfit as user for test)
    user_img = cv2.imread("../dataset/outfits/mens_casual_tee.png")
    outfit_img = cv2.imread("../dataset/outfits/mens_formal_suit.png")
    
    user_rgba = remove(user_img)
    mask = user_rgba[:, :, 3]
    
    y_indices, x_indices = np.where(mask > 128)
    if len(y_indices) == 0:
        print("Person not found")
        return
        
    y_min, y_max = y_indices.min(), y_indices.max()
    x_min, x_max = x_indices.min(), x_indices.max()
    user_w = x_max - x_min
    user_h = y_max - y_min

    outfit_rgba = remove(outfit_img)
    outfit_rgb = outfit_rgba[:, :, :3]
    outfit_alpha = outfit_rgba[:, :, 3] / 255.0
    
    scale = (user_w * 0.8) / outfit_img.shape[1]
    target_w = max(1, int(outfit_img.shape[1] * scale))
    target_h = max(1, int(outfit_img.shape[0] * scale))
    
    resized_outfit = cv2.resize(outfit_rgb, (target_w, target_h))
    resized_alpha = cv2.resize(outfit_alpha, (target_w, target_h))
    
    y_offset = int(y_min + user_h * 0.15)
    x_offset = int(x_min + (user_w - target_w) / 2)
    
    final_img = user_img.copy()
    
    y1, y2 = max(0, y_offset), min(final_img.shape[0], y_offset + target_h)
    x1, x2 = max(0, x_offset), min(final_img.shape[1], x_offset + target_w)
    
    oy1, oy2 = max(0, -y_offset), target_h - max(0, (y_offset + target_h) - final_img.shape[0])
    ox1, ox2 = max(0, -x_offset), target_w - max(0, (x_offset + target_w) - final_img.shape[1])
    
    if y1 < y2 and x1 < x2:
        roi = final_img[y1:y2, x1:x2]
        user_mask_roi = mask[y1:y2, x1:x2] > 128
        outfit_roi = resized_outfit[oy1:oy2, ox1:ox2]
        alpha_roi = resized_alpha[oy1:oy2, ox1:ox2]
        
        valid_pixels = (user_mask_roi) & (alpha_roi > 0)
        alpha_channel = alpha_roi[valid_pixels][:, np.newaxis]
        
        roi[valid_pixels] = (alpha_channel * outfit_roi[valid_pixels] + (1 - alpha_channel) * roi[valid_pixels]).astype(np.uint8)
        final_img[y1:y2, x1:x2] = roi

    print("Success, built final_img shape", final_img.shape)

if __name__ == '__main__':
    test()
