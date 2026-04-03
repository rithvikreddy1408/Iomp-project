from gradio_client import Client, handle_file

def test_vton():
    try:
        client = Client("yisol/IDM-VTON")
        result = client.predict(
            dict={"background":handle_file('../dataset/outfits/mens_casual_tee.png'),"layers":[],"composite":None},
            handle_file('../dataset/outfits/mens_formal_suit.png'),
            "Hello!!",
            True,
            True,
            30,
            42,
            api_name="/tryon"
        )
        print("Success:", result)
    except Exception as e:
        print("Error:", e)

if __name__ == '__main__':
    test_vton()
