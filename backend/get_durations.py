import yt_dlp

video_ids = [
    "ewmbiHraztk",
    "sD92Y3iH6jQ",
    "h1hVn-8J-6A",
    "3IaMuyz_zzY",
    "4c7Z_bN4G24",
    "7Ee1o05x5kw"
]

ydl_opts = {
    'quiet': True,
    'extract_flat': False,
    'force_generic_extractor': False
}

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    for vid in video_ids:
        try:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
            duration = info.get('duration')
            print(f"{vid}: {duration} seconds")
        except Exception as e:
            print(f"Error for {vid}: {e}")
            
    print("\\nSearching for short choking video...")
    try:
        search_opts = {
            'quiet': True,
            'extract_flat': False,
            'match_filter': yt_dlp.utils.match_filter_func("duration <= 59"),
            'default_search': 'ytsearch5'
        }
        with yt_dlp.YoutubeDL(search_opts) as ydl_search:
            info = ydl_search.extract_info("choking first aid British Red Cross", download=False)
            for entry in info['entries']:
                if entry:
                    print(f"Found: {entry.get('id')} - {entry.get('title')} - {entry.get('duration')} sec - {entry.get('channel')}")
    except Exception as e:
        print(f"Search error: {e}")
