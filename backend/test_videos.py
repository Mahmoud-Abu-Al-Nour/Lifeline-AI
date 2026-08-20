import requests

def test_query(query, lang='EN'):
    try:
        r = requests.post('http://127.0.0.1:8000/api/v1/chat', json={'message': query, 'language': lang})
        if r.status_code == 200:
            data = r.json()
            print(f'--- Query: {query} ({lang}) ---')
            videos = data.get('videos', [])
            for v in videos:
                print(f'Video: {v.get("title")} - {v.get("video_id")}')
            if not videos:
                print('No video returned.')
        else:
            print(f'Failed: {r.text}')
    except Exception as e:
        print(f'Exception: {e}')

test_query('Someone is choking')
test_query('شخص شرق', 'AR')
test_query('شخص بيختنق', 'AR')
test_query('How do I treat a burn injury?')
