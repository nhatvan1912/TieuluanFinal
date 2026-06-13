import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

def test_recommend():
    url = "http://127.0.0.1:8008/api/recommend?user_id=1&format=simple"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            print("Recommend Output:", json.dumps(data, indent=2))
    except Exception as e:
        print("Recommend Error:", str(e))

def test_chatbot():
    url = "http://127.0.0.1:8008/api/chatbot"
    data = json.dumps({"user_id": 1, "message": "tìm laptop giá rẻ"}).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            print("\nChatbot Output:", json.dumps(data, indent=2, ensure_ascii=False))
    except Exception as e:
        print("Chatbot Error:", str(e))

if __name__ == "__main__":
    test_recommend()
    test_chatbot()
