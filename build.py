import json
src = open('index.src.html', encoding='utf-8').read()
data = json.load(open('contenu.json', encoding='utf-8'))
open('index.html', 'w', encoding='utf-8').write(src.replace('/*DEFAULT*/null', json.dumps(data, ensure_ascii=False)))
print('built')
