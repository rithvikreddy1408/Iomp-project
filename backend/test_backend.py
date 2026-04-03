import httpx
import asyncio
import cv2
import numpy as np

async def test():
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.imwrite("dummy.jpg", img)
    
    with open("dummy.jpg", "rb") as f:
        files = {"user_image": ("dummy.jpg", f, "image/jpeg")}
        data = {"outfit_id": "1"}
        
        async with httpx.AsyncClient() as client:
            resp = await client.post("http://localhost:8000/api/apply-outfit-mask", files=files, data=data, timeout=10.0)
            print("Status:", resp.status_code)
            try:
                print("Response keys:", resp.json().keys())
                if 'error' in resp.json():
                    print("Error:", resp.json()['error'])
            except Exception as e:
                print("Raw Response:", resp.text[:500])

if __name__ == "__main__":
    asyncio.run(test())
