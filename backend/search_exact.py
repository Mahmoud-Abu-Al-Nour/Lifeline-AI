import yt_dlp

titles = [
    "First aid for someone who is unresponsive and not breathing British Red Cross",
    "First aid for heavy bleeding British Red Cross",
    "First aid for burns British Red Cross",
    "First aid for a broken bone British Red Cross"
]

search_opts = {'quiet': True, 'extract_flat': False, 'default_search': 'ytsearch1'}
with yt_dlp.YoutubeDL(search_opts) as ydl_search:
    for title in titles:
        try:
            info = ydl_search.extract_info(title, download=False)
            entry = info['entries'][0]
            print(f"Found: {entry.get('id')} - {entry.get('title')} - {entry.get('duration')} sec")
        except Exception as e:
            print(f"Error for {title}")
