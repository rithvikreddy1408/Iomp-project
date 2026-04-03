from gradio_client import Client

def test():
    for space in ["cocktailpeanut/IDM-VTON", "AlexLee01/yisol-IDM-VTON", "Sonui/yisol-IDM-VTON"]:
        try:
            print("Checking", space)
            Client(space)
            print("OK", space)
        except Exception as e:
            print("FAILED", space, e)

if __name__ == "__main__":
    test()
