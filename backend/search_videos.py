import yt_dlp
import json

queries = [
    "CPR British Red Cross",
    "severe bleeding British Red Cross",
    "burns British Red Cross",
    "fracture first aid British Red Cross",
    "CPR FAST Rescue OHS",
    "severe bleeding first aid FAST Rescue OHS",
    "burns first aid FAST Rescue OHS",
    "fracture first aid FAST Rescue OHS"
]

search_opts = {'quiet': True, 'extract_flat': False, 'default_search': 'ytsearch10'}

results = {}
with yt_dlp.YoutubeDL(search_opts) as ydl_search:
    for q in queries:
        try:
            info = ydl_search.extract_info(q, download=False)
            valid = []
            for entry in info.get('entries', []):
                if entry and entry.get('duration') and entry['duration'] <= 90:
                    valid.append({
                        'id': entry.get('id'),
                        'title': entry.get('title'),
                        'duration': entry.get('duration'),
                        'description': entry.get('description', '')[:100],
                        'views': entry.get('view_count'),
                        'channel': entry.get('channel')
                    })
            results[q] = valid
        except Exception:
            results[q] = []
        
print(json.dumps(results, indent=2))
