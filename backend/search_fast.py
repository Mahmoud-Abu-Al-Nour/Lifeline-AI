import yt_dlp, json
opts = {'quiet': True, 'extract_flat': False, 'default_search': 'ytsearch5'}
with yt_dlp.YoutubeDL(opts) as ydl:
    res = {}
    for q in ['choking', 'cpr', 'bleeding', 'burns', 'fracture', 'stroke']:
        info = ydl.extract_info(q + ' FAST Rescue OHS', download=False)
        valid = []
        for e in info.get('entries', []):
            if e and e.get('duration') and e['duration'] <= 90:
                # Let's see if the channel is actually FAST Rescue OHS or we can't find any.
                valid.append({'id': e.get('id'), 'title': e.get('title'), 'duration': e.get('duration'), 'channel': e.get('channel')})
        res[q] = valid
    print(json.dumps(res, indent=2))
