from gradio_client import Client

def test():
    for m in ["levihsu/OOTDiffusion"]:
        try:
            print("Trying", m)
            c = Client(m)
            print("OK")
        except Exception as e:
            print("Error", m, e)

if __name__ == "__main__":
    test()
