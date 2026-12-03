"""Gleora 제작 기록 훅 (Claude Code hooks 에서 부른다).

  prompt  — UserPromptSubmit: 사용자 발화 원문을 docs/archive/raw/YYYY-MM.md 에 남기고,
            작업이 끝나면 제작 기록을 쓰라는 규칙을 이번 턴 맥락에 넣는다.
  stop    — Stop: 이 턴의 마지막 답변과 바뀐 파일을 raw 로그에 남긴다. 파일이 바뀌었는데
            docs/archive/production-log.md 가 그대로면 한 번 멈춰 세워 기록을 쓰게 한다.

raw 로그는 git 에서 뺀다 (붙여넣은 내용에 비밀값이 섞일 수 있어서). 이메일·웹훅·토큰은 가린다.
"""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = 'C:/Users/user/Desktop/AIA/Gleora'
ARCHIVE = ROOT + '/docs/archive'
RAW = ARCHIVE + '/raw'
LOG = ARCHIVE + '/production-log.md'
STATE = RAW + '/.state.json'
SKIP_PREFIX = ('<task-notification', '<side-sessions', '<ci-monitor', '<local-command', '<command-name',
               'Another Claude session sent a message', '<agent-message', '[SYSTEM NOTIFICATION')

SECRETS = [
    (re.compile(r'https://hooks\.slack\.com/\S+'), '[webhook]'),
    (re.compile(r'\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}'), '[token]'),
    (re.compile(r'\b(?:ghp|gho|github_pat|xox[abprs])[-_][A-Za-z0-9_-]{10,}'), '[token]'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '[email]'),
]


def redact(text):
    for pattern, mask in SECRETS:
        text = pattern.sub(mask, text)
    return text


def now():
    return datetime.datetime.now()


def append(text):
    os.makedirs(RAW, exist_ok=True)
    path = f'{RAW}/{now():%Y-%m}.md'
    with open(path, 'a', encoding='utf-8') as f:
        f.write(text)


def load_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    os.makedirs(RAW, exist_ok=True)
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(state, f)


def mtime(path):
    try:
        return os.stat(path).st_mtime
    except OSError:
        return 0


# 작업 폴더에서 바뀐 파일마다 (수정 시각, 크기). 기록 폴더 자체는 뺀다.
def snapshot():
    try:
        out = subprocess.run(
            ['git', '-C', ROOT, 'status', '--porcelain', '-uall'],
            capture_output=True, text=True, encoding='utf-8', timeout=20,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    files = {}
    for line in out.splitlines():
        path = line[3:].strip().strip('"')
        if ' -> ' in path:
            path = path.split(' -> ')[1]
        if path.startswith('docs/archive/'):
            continue
        try:
            st = os.stat(f'{ROOT}/{path}')
            files[path] = [st.st_mtime, st.st_size]
        except OSError:
            files[path] = None  # 지워진 파일
    return files


# 트랜스크립트 끝부분에서 마지막 사용자 발화 이후의 마지막 답변 텍스트
def last_reply(transcript):
    try:
        with open(transcript, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 3_000_000))
            lines = f.read().decode('utf-8', 'replace').splitlines()
    except OSError:
        return ''
    reply = ''
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get('isSidechain'):
            continue
        content = (entry.get('message') or {}).get('content')
        if entry.get('type') == 'user' and isinstance(content, str):
            break
        if entry.get('type') == 'assistant' and not reply and isinstance(content, list):
            texts = [c.get('text', '') for c in content if c.get('type') == 'text' and c.get('text', '').strip()]
            if texts:
                reply = texts[-1].strip()
    return reply


def on_prompt(data):
    prompt = (data.get('prompt') or '').strip()
    if not prompt or prompt.startswith(SKIP_PREFIX):
        return
    session = (data.get('session_id') or '')[:8]
    append(f'\n### {now():%Y-%m-%d %H:%M} · {session}\n**사용자**\n\n{redact(prompt)}\n')
    state = load_state()
    state[session] = {'files': snapshot(), 'log': mtime(LOG)}
    save_state(state)
    rule = (
        '[Gleora 제작 기록] 이 발화 원문은 docs/archive/raw 에 자동 저장됐다. '
        '이번 턴에 의미 있는 의도·수정 요청이 있었고 작업했다면, 마치기 전에 '
        'docs/archive/production-log.md 의 오늘 날짜 섹션에 항목을 추가한다 '
        '(형식·태그 규칙: docs/archive/README.md — 의도 원문 인용, 응답, 결과물 변화, 기여 태그, 근거). '
        '단순 확인 질문은 기록하지 않는다.'
    )
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': rule}}, ensure_ascii=False))


def on_stop(data):
    session = (data.get('session_id') or '')[:8]
    state = load_state()
    before = state.get(session)
    if before is None:
        return
    after = snapshot()
    changed = sorted(p for p in set(before['files']) | set(after) if before['files'].get(p) != after.get(p))
    reply = last_reply(data.get('transcript_path') or '')
    text = f'\n**답변 ({now():%H:%M})**\n\n{redact(reply[:1200])}\n' if reply else ''
    if changed:
        text += '\n**바뀐 파일**: ' + ', '.join(f'`{p}`' for p in changed[:40]) + '\n'
    if text:
        append(text)
    logged = mtime(LOG) != before['log']
    state[session] = {'files': after, 'log': mtime(LOG)}
    save_state(state)
    if changed and not logged and not data.get('stop_hook_active'):
        print(json.dumps({
            'decision': 'block',
            'reason': (
                '이번 턴에 Gleora 파일이 바뀌었는데 docs/archive/production-log.md 에 기록이 없다. '
                'docs/archive/README.md 형식대로 오늘 날짜 섹션에 항목을 추가하고 마친다. '
                '의미 없는 변경(오타 등)이라 기록할 것이 없으면 그렇다고 한 줄만 쓰고 마친다.'
            ),
        }, ensure_ascii=False))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    payload = json.loads(sys.stdin.buffer.read().decode('utf-8') or '{}')
    {'prompt': on_prompt, 'stop': on_stop}[sys.argv[1]](payload)
