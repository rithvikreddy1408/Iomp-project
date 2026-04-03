from gradio_client import Client
import concurrent.futures

def check_space(s):
    try:
        c = Client(s)
        return s, True
    except Exception as e:
        return s, False

spaces = [
    "Nymbo/Virtual-Try-On",
    "levihsu/OOTDiffusion",
    "xgaoq/IDM-VTON",
    "Kwai-Kolors/Kolors-Virtual-Try-On",
    "yisol/IDM-VTON",
    "ihmignasi/IDM-VTON"
]

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as e:
    for r in e.map(check_space, spaces):
        print(r)
