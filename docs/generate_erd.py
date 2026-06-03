import requests

with open('docs/ERD.md', 'r') as f:
    content = f.read()

start = content.find('```mermaid\n')
end = content.find('\n```', start + 10)
diagram = content[start+10:end]

r = requests.post('https://mermaid.ink/img/', data=diagram.encode('utf-8'),
                  headers={'Content-Type': 'text/plain; charset=utf-8'}, timeout=30)

if r.status_code == 200:
    with open('docs/ERD.png', 'wb') as f:
        f.write(r.content)
    print(f'PNG generated: {len(r.content)} bytes')
else:
    print(f'API error: {r.status_code}')
    print(r.text[:500])
