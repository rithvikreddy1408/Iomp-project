import httpx
from gradio_client import Client, handle_file
import numpy as np
import cv2

def test_kolors():
    img = np.zeros((768, 512, 3), dtype=np.uint8)
    cv2.imwrite("dummy_user.jpg", img)
    cv2.imwrite("dummy_garm.jpg", img)
    try:
        client = Client("Kwai-Kolors/Kolors-Virtual-Try-On")
        res = client.predict(
            person_img=handle_file("dummy_user.jpg"),
            garment_img=handle_file("dummy_garm.jpg"),
            seed=0,
            randomize_seed=True,
            api_name="/tryon"
        )
        print("Success Kolors:", res)
    except Exception as e:
        print("Kolors error:", e)

if __name__ == "__main__":
    test_kolors()
