import cv2
import numpy as np

def test():
    # dst: user image (e.g. 500x500 white with some noise)
    dst = np.ones((500, 500, 3), dtype=np.uint8) * 200
    cv2.randn(dst, 200, 20)
    
    # src: new shirt (e.g. 200x200 red)
    src = np.ones((200, 200, 3), dtype=np.uint8)
    src[:] = (0, 0, 255)
    
    # mask: circle 
    mask = np.zeros((200, 200), dtype=np.uint8)
    cv2.circle(mask, (100, 100), 80, 255, -1)
    
    center = (250, 250)
    
    try:
        out = cv2.seamlessClone(src, dst, mask, center, cv2.NORMAL_CLONE)
        cv2.imwrite("clone_test.jpg", out)
        print("Success!")
    except Exception as e:
        print("Failed:", e)

if __name__ == "__main__":
    test()
