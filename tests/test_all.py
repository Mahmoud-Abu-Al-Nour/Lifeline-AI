import requests
urls = ['http://127.0.0.1:8000/api/v1/chat', 'http://127.0.0.1:8000/api/v1/chat/']
for url in urls:
  try:
    print('TESTING', url)
    r = requests.post(url, json={'message': 'What should I do for severe bleeding?'})
    print(r.status_code)
  except Exception as e:
    print(e)
