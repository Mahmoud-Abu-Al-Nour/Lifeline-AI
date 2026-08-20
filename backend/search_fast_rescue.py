import yt_dlp
search_opts = {'quiet': True, 'extract_flat': False, 'default_search': 'ytsearch5'}
with yt_dlp.YoutubeDL(search_opts) as ydl_search:
    info = ydl_search.extract_info('choking first aid FAST Rescue OHS', download=False)
    for entry in info['entries']:
        if entry:
            print(f"Found: {entry.get('id')} - {entry.get('title')} - {entry.get('duration')} sec")
