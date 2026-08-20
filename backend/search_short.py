import yt_dlp

search_opts = {
    'quiet': True,
    'extract_flat': False,
    'match_filter': yt_dlp.utils.match_filter_func("duration <= 59"),
    'default_search': 'ytsearch15'
}
with yt_dlp.YoutubeDL(search_opts) as ydl_search:
    info = ydl_search.extract_info("choking first aid short British Red Cross", download=False)
    for entry in info['entries']:
        if entry:
            print(f"Found: {entry.get('id')} - {entry.get('title')} - {entry.get('duration')} sec")
