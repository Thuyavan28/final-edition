import re

with open('test_full_flow.py', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace('\u2192', '->')
content = content.replace('\u2014', '--')
content = content.replace('\u2013', '-')
content = content.replace('\u2018', "'")
content = content.replace('\u2019', "'")

with open('test_full_flow.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed unicode characters")
