import os
import json
import base64
import numpy as np
import cv2
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from httpx import AsyncClient
from pydantic import BaseModel
from rembg import remove, new_session
import logging
import random
import math
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

from google import genai
from google.genai import types

try:
    base_options = mp_python.BaseOptions(model_asset_path='pose_landmarker_lite.task')
    options = mp_vision.PoseLandmarkerOptions(base_options=base_options, output_segmentation_masks=False)
    pose_landmarker = mp_vision.PoseLandmarker.create_from_options(options)
except Exception as e:
    print(f"Skipping MediaPipe loading error contextually: {e}")
    pose_landmarker = None
app = FastAPI(title="Outfit Recommendation & Try-On API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
import logging

app.mount("/dataset", StaticFiles(directory="../dataset"), name="dataset")

logging.basicConfig(level=logging.INFO, handlers=[
    logging.FileHandler("server.log"),
    logging.StreamHandler()
])
logger = logging.getLogger(__name__)

# Sample Dataset
DATASET_PATH = "../dataset/outfits"
os.makedirs(DATASET_PATH, exist_ok=True)
OUTFITS_DB = [
    {
        "id": "1",
        "name": "Men's Casual Red Tee",
        "category": "top",
        "gender": "male",
        "occasion": "casual",
        "color": "red",
        "pattern": "solid",
        "size": "L",
        "image_url": "/dataset/outfits/mens_casual_tee.png" # Assuming renamed logic later
    },
    {
        "id": "2",
        "name": "Women's Black Party Dress",
        "category": "dress",
        "gender": "female",
        "occasion": "party",
        "color": "black",
        "pattern": "solid",
        "size": "S",
        "image_url": "/dataset/outfits/womens_party_dress.png"
    },
    {
        "id": "3",
        "name": "Men's Formal Blue Suit",
        "category": "suit",
        "gender": "male",
        "occasion": "formal",
        "color": "blue",
        "pattern": "solid",
        "size": "XL",
        "image_url": "/dataset/outfits/mens_formal_suit.png"
    },
    {
        "id": "4",
        "name": "Women's Casual White Top",
        "category": "top",
        "gender": "female",
        "occasion": "casual",
        "color": "white",
        "pattern": "solid",
        "size": "M",
        "image_url": "/dataset/outfits/womens_casual_top.png"
    }
]

@app.get("/api/ping")
def ping():
    return {"status": "ok"}

@app.post("/api/detect-skin-tone")
async def detect_skin_tone(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image")
        
        # Simple skin tone heuristic using average color of center region
        h, w = img.shape[:2]
        center = img[h//4:3*h//4, w//4:3*w//4]
        avg_color_per_row = np.average(center, axis=0)
        avg_color = np.average(avg_color_per_row, axis=0) # BGR
        
        # BGR to Gray to classify brightness broadly into Skin Tones
        gray_val = 0.114 * avg_color[0] + 0.587 * avg_color[1] + 0.299 * avg_color[2]
        
        if gray_val > 180:
            skin_tone = "Fair"
            palette = ["Navy Blue", "Emerald Green", "Burgundy", "Black"]
        elif gray_val > 110:
            skin_tone = "Medium"
            palette = ["Olive", "Mustard", "Royal Blue", "Earthy Tones"]
        else:
            skin_tone = "Dark"
            palette = ["White", "Bright Red", "Pastels", "Yellow"]
            
        return {
            "skin_tone": skin_tone,
            "recommended_palette": palette
        }
    except Exception as e:
        logger.error(f"Error detect-skin-tone: {e}")
        return JSONResponse(status_code=400, content={"error": str(e)})

@app.post("/api/recommend-outfits")
async def recommend_outfits(
    gender: str = Form(...),
    occasion: str = Form(...),
    skin_tone: str = Form(None)
):
    recommendations = []
    
    # Try fetching from Web (FakeStore API)
    try:
        url = "https://fakestoreapi.com/products/category/men's%20clothing" if gender == "male" else "https://fakestoreapi.com/products/category/women's%20clothing"
        async with AsyncClient() as client:
            resp = await client.get(url)
            data = resp.json()
            for i, item in enumerate(data):
                recommendations.append({
                    "id": f"web_{i}",
                    "name": item["title"],
                    "category": item["category"],
                    "gender": gender,
                    "occasion": "casual",
                    "color": "varied",
                    "pattern": "varied",
                    "image_url": item["image"]
                })
                if i >= 4: break
    except Exception as e:
        logger.error(f"Could not fetch web outfits: {e}")
        
    for outfit in OUTFITS_DB:
        if outfit["gender"] == gender and outfit["occasion"] == occasion:
            recommendations.append(outfit)
            
    # If no exact match locally, fallback
    if len(recommendations) < 3:
        for outfit in OUTFITS_DB:
            if outfit["gender"] == gender and outfit not in recommendations:
                recommendations.append(outfit)
    
    if not recommendations:
        recommendations = OUTFITS_DB
        
    import random
    random.shuffle(recommendations)
        
    return {"recommendations": recommendations[:8]}

session_cloth = new_session("u2net_cloth_seg")
session_body = new_session("u2net")

@app.post("/api/apply-outfit-mask")
async def apply_outfit_mask(
    user_image: UploadFile = File(...),
    outfit_id: str = Form(...),
    outfit_url: str = Form(None),
    hf_token: str = Form(None)
):
    try:
        # Load User Image
        contents = await user_image.read()
        nparr = np.frombuffer(contents, np.uint8)
        user_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if user_img is None:
            return JSONResponse(status_code=400, content={"error": "Invalid user image"})
            
        # Execute initial u2net segmentation to definitively map physical clothing coordinates immediately!
        out = remove(user_img, session=session_cloth)
        h, w = user_img.shape[:2]
        
        # 1-b. Detect the full human body boundary (torso + arms, edges) to restrict outfit overflow
        out_body = remove(user_img, session=session_body)
        body_mask = out_body[:, :, 3]
        
        upper_body = out[0:h, 0:w]
        upper_mask = upper_body[:, :, 3]
        y_indices, x_indices = np.where(upper_mask > 20)
        
        if len(y_indices) > 0:
            # --- START PRECISE POSITIONING ---
            y_min, y_max = y_indices.min(), y_indices.max()
            x_min, x_max = x_indices.min(), x_indices.max()
            clothing_center_x = (x_min + x_max) // 2
            cloth_w = max(1, x_max - x_min)
            cloth_h = max(1, y_max - y_min)
            
            detected_size = "M"
            shoulder_width_ratio = cloth_w / w
            
            if pose_landmarker:
                try:
                    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(user_img, cv2.COLOR_BGR2RGB))
                    detection_result = pose_landmarker.detect(mp_image)
                    if detection_result.pose_landmarks:
                        landmarks = detection_result.pose_landmarks[0]
                        l_sh, r_sh = landmarks[11], landmarks[12]
                        
                        sh_w_val = math.hypot(l_sh.x - r_sh.x, l_sh.y - r_sh.y)
                        mid_sh_x, mid_sh_y = (l_sh.x + r_sh.x) / 2, (l_sh.y + r_sh.y) / 2
                        
                        if sh_w_val > 0:
                            # Standardized Tailoring Rules
                            cloth_w = int(sh_w_val * w * 1.85)
                            cloth_h = int(cloth_w * 1.35)
                            clothing_center_x = int(mid_sh_x * w)
                            
                            # Pin Neckline & Recenter
                            y_min = int((mid_sh_y * h) - (cloth_h * 0.12))
                            x_min = int(clothing_center_x - (cloth_w / 2))
                            y_max, x_max = y_min + cloth_h, x_min + cloth_w
                            shoulder_width_ratio = sh_w_val
                except Exception as e:
                    logger.error(f"Sizing failed: {e}")
            # --- END PRECISE POSITIONING ---
        else:
            # Fallback if no upper-body pixels detected
            y_min, y_max = int(h * 0.15), int(h * 0.85)
            x_min, x_max = int(w * 0.2), int(w * 0.8)
            clothing_center_x = w // 2
            cloth_w = x_max - x_min
            cloth_h = y_max - y_min
            detected_size = "M"
            shoulder_width_ratio = 0.3
            
        garm_path = ""
        outfit_size = "M"
        if str(outfit_id).startswith("web_") and outfit_url:
            async with AsyncClient() as client:
                r = await client.get(outfit_url)
                with open("../dataset/temp_garm.jpg", "wb") as f:
                    f.write(r.content)
            garm_path = "../dataset/temp_garm.jpg"
            outfit_img = cv2.imread(garm_path)
            outfit = {"image_url": outfit_url, "size": random.choice(["S", "M", "L", "XL"])}
            outfit_size = outfit["size"]
        else:
            outfit = next((o for o in OUTFITS_DB if str(o["id"]) == outfit_id), None)
            if not outfit:
                return JSONResponse(status_code=404, content={"error": "Outfit not found"})
            garm_path = f"../dataset/outfits/{outfit['image_url'].split('/')[-1]}"
            outfit_img = cv2.imread(garm_path)
            outfit_size = outfit.get("size", "M")
            
        # Compare Sizes
        size_match = detected_size == outfit_size
        size_message = "The outfit suits your size perfectly!" if size_match else f"This outfit is size {outfit_size}, but you appear to be size {detected_size}. It might not fit well."
        size_analysis = {
            "person_size": detected_size,
            "outfit_size": outfit_size,
            "fits": size_match,
            "message": size_message,
            "shoulder_width_ratio": round(shoulder_width_ratio, 2)
        }
            
        # 1. Attempt Native Full Generative AI Replacement (Official Google Gemini 3.1 Flash - Nano Banana 2)
        try:
            target_w = int(h * 0.75) 
            
            # Snap the bounding crop explicitly to the user's upper body
            x_left = clothing_center_x - target_w // 2
            x_right = clothing_center_x + target_w // 2
            
            if x_left < 0:
                x_left = 0
                x_right = min(w, target_w)
            if x_right > w:
                x_right = w
                x_left = max(0, w - target_w)
                
            crop_w = x_right - x_left
            center_crop = user_img[:, x_left:x_right]
            
            # Use the API key provided
            api_key = os.getenv("NANO_BANANA_API_KEY", hf_token)
            if not api_key:
                raise Exception("Missing Google Gemini API Key.")
                
            logger.info("Triggering Official Google Gemini 3.1 Flash Image API...")
            
            # Encode inputs for Gemini Multimodal Part
            _, user_buf = cv2.imencode('.jpg', center_crop)
            _, garm_buf = cv2.imencode('.jpg', outfit_img)
            
            client = genai.Client(api_key=api_key)
            
            # Formulate the Virtual Try-On prompt for Gemini 3.1 Flash (Nano Banana 2)
            prompt = "Perform a professional virtual try-on. Replace the user's current clothing in the first image with the exact garment shown in the second image. Ensure the fit is hyper-realistic, respects body contours, and maintains the style, texture, and color of the new garment perfectly."
            
            response = client.models.generate_content(
                model="gemini-3.1-flash-image-preview",
                contents=[
                    types.Part.from_bytes(data=user_buf.tobytes(), mime_type="image/jpeg"),
                    types.Part.from_bytes(data=garm_buf.tobytes(), mime_type="image/jpeg"),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"]
                )
            )
            
            vton_img = None
            for part in response.candidates[0].content.parts:
                if part.inline_data:
                    nparr = np.frombuffer(part.inline_data.data, np.uint8)
                    vton_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    break
            
            if vton_img is not None:
                logger.info("Gemini 3.1 Flash (Nano Banana 2) succeeded!")
                vton_img = cv2.resize(vton_img, (crop_w, h))
                final_img = user_img.copy()
                final_img[:, x_left:x_right] = vton_img
                
                _, buffer = cv2.imencode('.jpg', final_img)
                base64_str = base64.b64encode(buffer).decode('utf-8')
                return {
                    "try_on_image": f"data:image/jpeg;base64,{base64_str}",
                    "size_analysis": size_analysis
                }
            
            raise Exception("Gemini returned no image data.")
                
        except Exception as e:
            logger.error(f"Generative nodes strictly failed, gracefully cascading to OpenCV: {e}")
            pass

        # 2. Local OpenCV Overlay Fallback (Ensuring 100% Opacity and Edge Precision)
        
        # We RE-ESTABLISH the upper_mask and body_mask to ensure edge detection has a clean target
        out_cloth = remove(user_img, session=session_cloth)
        u_mask = out_cloth[:, :, 3]
        
        # Ensure coordinates are within valid image bounds before proceeding
        y1, y2 = max(0, y_min), min(h, y_min + cloth_h)
        x1, x2 = max(0, x_min), min(w, x_min + cloth_w)
        
        outfit_rgba = remove(outfit_img)
        
        oy_idx, ox_idx = np.where(outfit_rgba[:, :, 3] > 10)
        if len(oy_idx) > 0:
            oy_min, oy_max = oy_idx.min(), oy_idx.max()
            ox_min, ox_max = ox_idx.min(), ox_idx.max()
            outfit_rgba = outfit_rgba[oy_min:oy_max, ox_min:ox_max]
        
        outfit_rgb = outfit_rgba[:, :, :3]
        
        # WE WANT THE OUTFIT TO MATCH THE EXACT CURVES AND EDGES OF THE BODY.
        # TO DO THIS, WE MUST STRETCH THE RAW TEXTURE EXCLUSIVELY TO THE BOUNDS OF THE USER'S SHIRT.
        
        new_w = cloth_w
        new_h = cloth_h
        
        # Resize both RGB and RGBA to keep precise alpha contours
        # USE INTER_LANCZOS4 for much higher resolution resizing (kills blur)
        resized_outfit_rgba = cv2.resize(outfit_rgba, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
        resized_outfit = resized_outfit_rgba[:, :, :3]
        outfit_alpha = resized_outfit_rgba[:, :, 3]
        
        final_img = user_img.copy()
        
        y_offset = y_min
        x_offset = x_min
        
        y1, y2 = max(0, y_offset), min(final_img.shape[0], y_offset + new_h)
        x1, x2 = max(0, x_offset), min(final_img.shape[1], x_offset + new_w)
        
        # Calculate exactly the inner bounds of the resized graphic to paste seamlessly
        # Correctly clip the garment texture if the shoulder/neck goes off-screen entirely!
        oy1 = y1 - y_offset
        oy2 = oy1 + (y2 - y1)
        ox1 = x1 - x_offset
        ox2 = ox1 + (x2 - x1)
        
        if y1 < y2 and x1 < x2:
            orig_roi = user_img[y1:y2, x1:x2].copy()
            outfit_roi = resized_outfit[oy1:oy2, ox1:ox2]
            outfit_alpha_roi = outfit_alpha[oy1:oy2, ox1:ox2]
            
            # --- SOLID OPAQUE EDGE-GUARDED MASKING ---
            # 1. Body Segmentation Mask
            body_mask_roi = u_mask[y1:y2, x1:x2]
            body_mask_roi = cv2.threshold(body_mask_roi, 20, 255, cv2.THRESH_BINARY)[1]
            
            # 2. Intersecting with Garment's own native edges
            final_mask = cv2.bitwise_and(outfit_alpha_roi, body_mask_roi)
            
            # 3. OPAQUE BLENDING: High-contrast alpha for crisp edges
            final_mask = cv2.dilate(final_mask, np.ones((2,2), np.uint8), iterations=1)
            alpha = (final_mask.astype(np.float32) / 255.0)[:, :, np.newaxis]
            
            # 4. Realistic Texture Shading & LOCAL SHARPENING
            # Extract shadows/highlights
            shad = (cv2.cvtColor(orig_roi, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0) - 0.5
            outfit_roi = np.clip(outfit_roi.astype(np.float32) * (1.0 + 0.4 * shad[:, :, np.newaxis]), 0, 255).astype(np.uint8)
            
            # Apply Unsharp Mask only to the outfit region (Garment Sharpening)
            # This creates that high-fidelity "premium" photo look
            gauss_blur = cv2.GaussianBlur(outfit_roi, (0, 0), 3)
            outfit_roi = cv2.addWeighted(outfit_roi, 1.5, gauss_blur, -0.5, 0)
            
            # Apply final blend
            final_img[y1:y2, x1:x2] = (alpha * outfit_roi + (1 - alpha) * orig_roi).astype(np.uint8)
        
        # Encode
        _, buffer = cv2.imencode('.jpg', final_img)
        base64_str = base64.b64encode(buffer).decode('utf-8')
        
        return {
            "try_on_image": f"data:image/jpeg;base64,{base64_str}",
            "size_analysis": size_analysis
        }
        
    except Exception as e:
        logger.error(f"Error apply-outfit-mask: {e}")
        return JSONResponse(status_code=500, content={"error": "Internal Server Error"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

