from gradio_client import Client

def trace_api():
    c = Client("levihsu/OOTDiffusion")
    print(c.view_api(print_info=False, return_format='dict'))

if __name__ == "__main__":
    trace_api()
