import requests
import time

# JSON data
data = [
    {"_id": "695deaa760361e0a8746618f", "requestUUID": ["CA15c6fa3f15e776653dd6dd758fcc5f60"]},
    {"_id": "69649e3ab6efc5db2df7677c", "requestUUID": ["CA5be53386019438e2f83039f551c65dcb"]},
    {"_id": "695dea9f5aaaa64f7e12931c", "requestUUID": ["CA67ed5887d069f0d70b329a256f012c69"]},
    {"_id": "695df72ab4824293a9d6e1d0", "requestUUID": ["CAbf1a6bcdbfca2d20d3da85c0eb090c7c"]},
    {"_id": "69649e394fe8c194760546bb", "requestUUID": ["CA86d32165a760120ce7d108a8534bcb33"]},
    {"_id": "69649e38fe69071212e0ac62", "requestUUID": ["CA4aa825bca081d59a32eb6e0a8ffa1e0f"]},
    {"_id": "69649e3a4fe8c194760546e1", "requestUUID": ["CA21956d05de979fe4ca83be2e22b4b7af"]},
    {"_id": "69649e3a4fe8c194760546eb", "requestUUID": ["CAdbc5434dd37fa12da1a25db03b5ba2f6"]},
    {"_id": "69649e3a2f63b5d64f1567e6", "requestUUID": ["CAd1baaf3e300b81a05d5be0899ad87f9f"]},
    {"_id": "69649e37b6efc5db2df7671b", "requestUUID": ["CA5e1dda45cf98a618637f5f7b032492a5"]},
    {"_id": "69649e38b6efc5db2df7673b", "requestUUID": ["CA79712cde3f961da475e5f55976fc864b"]},
    {"_id": "69649e3bb6efc5db2df767a4", "requestUUID": ["CAfc0b3c2860e2b618f83f42818011bb4b"]},
    {"_id": "69649e38b6efc5db2df76739", "requestUUID": ["CAd5c01dd5ddde4a2bb805b1177088531f"]},
    {"_id": "69649e38fe69071212e0ac83", "requestUUID": ["CAa1735e9691289681e6c5867586b508de"]},
    {"_id": "695deaa760361e0a87466180", "requestUUID": ["CA18b568873798daa52dc0b6b73fd76f8b"]}
  ]

BASE_URL = "https://api.weya.live/producer/api/v1/upload-data-crm"

for item in data:
    callId = item["_id"]
    for reqUUID in item["requestUUID"]:
        url = f"{BASE_URL}?callId={callId}&requestUUID={reqUUID}"

        print(f"\nSending → {url}")

        try:
            response = requests.get(url)
            print("Status:", response.status_code)
            print("Response:", response.text)
        except Exception as e:
            print("Error:", str(e))

        print("Waiting 30 seconds before next request...\n")
        time.sleep(30)
