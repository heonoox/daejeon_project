import json, re, sys, datetime as dt
SRC, OUT = sys.argv[1], sys.argv[2]
KST = dt.timezone(dt.timedelta(hours=9))
SKIP = ('<task-notification', '[SYSTEM NOTIFICATION', 'This session is being continued', 'The built-in GitHub MCP server',
        'Caveat:', '<local-command', 'The user hasn\'t heard', '[자동 확인]')

def clean(t):
    t = re.sub(r'<system-reminder>.*?</system-reminder>', '', t, flags=re.S)
    t = re.sub(r'<command-message>.*?</command-message>\s*', '', t, flags=re.S)
    t = re.sub(r'<command-name>(.*?)</command-name>\s*(?:<command-args>(.*?)</command-args>)?', lambda m: (m.group(1) + ' ' + (m.group(2) or '')).strip(), t, flags=re.S)
    return t.strip()

def user_text(c):
    if isinstance(c, str): return clean(c)
    if any(b.get('type') == 'tool_result' for b in c): return ''
    return clean('\n'.join(b.get('text', '') for b in c if b.get('type') == 'text'))

blocks, cur = [], None  # cur = (role, time, [texts])
for line in open(SRC, encoding='utf-8'):
    try: e = json.loads(line)
    except ValueError: continue
    if e.get('type') not in ('user', 'assistant') or e.get('isMeta') or e.get('isCompactSummary'): continue
    m = e.get('message') or {}
    ts = e.get('timestamp')
    if e['type'] == 'user':
        t = user_text(m.get('content', ''))
        if not t or t.startswith(SKIP): continue
        role = 'user'
    else:
        c = m.get('content', [])
        t = clean('\n\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') == 'text')) if isinstance(c, list) else ''
        if not t or t == 'No response requested.': continue
        role = 'assistant'
    if cur and cur[0] == role == 'assistant':
        cur[2].append(t)
    else:
        cur = (role, ts, [t]); blocks.append(cur)

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('# 링앤스포크 대전 — Claude와의 대화 전문\n\n- 사용자 메시지와 Claude 답변(본문)만 담았습니다. 도구 실행 내용과 자동 알림, 자동 확인 메시지는 뺐습니다.\n- 시각은 한국 시간입니다.\n\n---\n\n')
    for role, ts, texts in blocks:
        when = dt.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(KST).strftime('%m-%d %H:%M') if ts else ''
        f.write(f"### {'🙋 사용자' if role == 'user' else '🤖 Claude'} · {when}\n\n" + '\n\n'.join(texts) + '\n\n---\n\n')
print(len(blocks), sum(1 for b in blocks if b[0] == 'user'))
