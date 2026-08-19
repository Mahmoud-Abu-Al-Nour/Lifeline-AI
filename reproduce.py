import subprocess, time, requests

p = subprocess.Popen(['python', '-m', 'uvicorn', 'main:app', '--port', '8001'], cwd='backend', stdout=subprocess.PIPE, stderr=subprocess.PIPE)
time.sleep(5)
r = requests.post('http://127.0.0.1:8001/api/v1/chat', json={'message': 'What should I do for severe bleeding?'}, headers={'Origin': 'http://localhost:4200'})
print('STATUS:', r.status_code)
print('BODY:', r.text)
p.terminate()
stdout, stderr = p.communicate()
print('STDOUT:', stdout.decode('utf-8'))
print('STDERR:', stderr.decode('utf-8'))
