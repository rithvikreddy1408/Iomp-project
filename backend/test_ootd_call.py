from gradio_client import Client, handle_file
import numpy as np
import cv2

def test():
    img = np.zeros((768, 512, 3), dtype=np.uint8)
    cv2.imwrite("dummy_user.jpg", img)
    cv2.imwrite("dummy_garm.jpg", img)
    
    try:
        c = Client("levihsu/OOTDiffusion")
        res = c.predict(
            vton_img=handle_file("dummy_user.jpg"),
            garm_img=handle_file("dummy_garm.jpg"),
            n_samples=1,
            n_steps=20,
            image_scale=2.0,
            seed=-1,
            api_name="/process_hd"
        )
        print("RESULT HD:")
        print(res)
    except Exception as e:
        print("Error HD", e)

if __name__ == "__main__":
    test()
