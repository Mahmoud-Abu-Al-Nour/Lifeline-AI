import urllib.request
import re

video_ids = [
    "ewmbiHraztk",
    "sD92Y3iH6jQ",
    "h1hVn-8J-6A",
    "3IaMuyz_zzY",
    "4c7Z_bN4G24",
    "7Ee1o05x5kw"
]

for vid in video_ids:
    url = f"https://www.youtube.com/watch?v={vid}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html = urllib.request.urlopen(req).read().decode('utf-8')
        m = re.search(r'"lengthSeconds":"(\d+)"', html)
        if m:
            print(f"{vid}: {m.group(1)} seconds")
        else:
            print(f"{vid}: Not found")
    except Exception as e:
        print(f"{vid}: Error {e}")
