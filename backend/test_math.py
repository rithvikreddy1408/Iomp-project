import cv2
import numpy as np

def test():
    user_img = np.zeros((480, 640, 3), dtype=np.uint8)
    h, w = user_img.shape[:2]
    target_ratio = 0.75 # 3:4 aspect ratio required by IDM-VTON
    
    if w / h > target_ratio:
        new_h = int(w / target_ratio)
        pad_h = new_h - h
        pad_top = pad_h // 2
        pad_bottom = pad_h - pad_top
        padded_img = cv2.copyMakeBorder(user_img, pad_top, pad_bottom, 0, 0, cv2.BORDER_REPLICATE)
        crop_info = ('h', pad_top, pad_bottom)
    else:
        new_w = int(h * target_ratio)
        pad_w = new_w - w
        pad_left = pad_w // 2
        pad_right = pad_w - pad_left
        padded_img = cv2.copyMakeBorder(user_img, 0, 0, pad_left, pad_right, cv2.BORDER_REPLICATE)
        crop_info = ('w', pad_left, pad_right)
        
    print("Padded shape:", padded_img.shape)
    
    vton_img = np.zeros((1024, 768, 3), dtype=np.uint8)
    
    # 1. Resize generated image back exactly to the intermediate PADDED dimensions
    vton_img = cv2.resize(vton_img, (padded_img.shape[1], padded_img.shape[0]))
    
    # 2. Crop out the artificial padding to return the identical physical layout bounds of the webcam
    if crop_info[0] == 'h':
        pt, pb = crop_info[1], crop_info[2]
        final_img = vton_img[pt:padded_img.shape[0]-pb, :]
    else:
        pl, pr = crop_info[1], crop_info[2]
        final_img = vton_img[:, pl:padded_img.shape[1]-pr]
        
    print("Final shape:", final_img.shape)

test()
