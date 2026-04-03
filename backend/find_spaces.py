import httpx
import asyncio

async def find_spaces():
    async with httpx.AsyncClient() as client:
        resp = await client.get("https://huggingface.co/api/spaces?search=IDM-VTON&limit=10")
        if resp.status_code == 200:
            for space in resp.json():
                print(space['id'])

if __name__ == "__main__":
    asyncio.run(find_spaces())
