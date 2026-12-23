"""Build and verify the single-file offline HTML tool at dist/site/index.html."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
sys.dont_write_bytecode = True
sys.path.insert(0, str(SRC))
import build
from build import render, require, digest

SITE_DIR = ROOT / 'dist' / 'site'
PAGE = SITE_DIR / 'index.html'
FIELDS = build.TOKENS


def validate(data):
    source = data.decode('utf-8')
    require(not re.search(r'/home/|[A-Za-z]:\\Users\\|\.orca/|/tmp/|file://|data-inventory|QWEN_NAMES|OWNER_NAMES|@@', source, re.I), 'Private path or build marker')
    require(source.count('<script') == 2 and source.count('</script>') == 2, 'Unexpected script blocks')
    markup = re.sub(r'<script type="application/json" id="examples">[^<]+</script>', '', source)
    require(not re.search(r'<(?:iframe|form|object|embed|base)\b|\s(?:src|srcset|action|on\w+)\s*=|\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|indexedDB|eval)\b', markup, re.I), 'Unexpected side-effect API, form or embedded resource')
    # コピー機能に必要な非同期クリップボード書き込みと、旧環境向けのコピー限定フォールバックだけを許可する。
    require('navigator.clipboard.writeText' in markup, 'Missing clipboard copy implementation')
    clipboard_rest = markup.replace('navigator.clipboard&&navigator.clipboard.writeText', '').replace('navigator.clipboard.writeText', '')
    require(not re.search(r'clipboard', clipboard_rest, re.I), 'Unexpected clipboard API use')
    command_rest = markup.replace("document.execCommand('copy')", '')
    require(not re.search(r'execCommand|ClipboardItem|readText|write\s*\(', command_rest, re.I), 'Unexpected copy or command API use')
    links = re.findall(r'\s(?:href|poster)="([^"]*)"', source)
    require(len(links) == 1 and links[0].startswith('data:image/svg+xml,'), 'Only the inline icon is allowed')
    require(len(re.findall(r'<input\b', source)) == len(build.TOKENS) - build.TOKENS.count('PASS') and 'type="password"' not in source, 'Unexpected form fields')
    fields = re.findall(r'\bdata-field="([^"]+)"', source)
    require(fields == FIELDS, 'Unexpected label order')
    require('contenteditable' not in source.lower() and 'autocomplete="on"' not in source.lower(), 'Unexpected editable element')
    require(source.count('data-field="PASS"') == 1 and '<span class="masked' in source, 'Fixed mask required')
    require(not re.search(r'<input[^>]+(?:PASS|password)', source, re.I), 'Credential input not permitted')
    require(('<title>Payload Generator v' + build.VERSION) in source and 'v03-catalog' not in source, 'Wrong version or stale reference')
    require('id="reference"' not in source and 'id="catalog"' not in source and 'ATT&CK 参照' not in source, 'Stale reference UI or catalog')
    require(source.count('<dialog id="settings"') == 1 and 'aria-labelledby="set-title"' in source and 'aria-describedby="set-desc"' in source, 'Settings dialog missing')
    require('class="settings"' in source and 'class="setstate"' in source, 'Settings control missing')
    visible_markup = re.sub(r'<script[^>]*>.*?</script>', '', source, flags=re.S)
    require('{{' not in visible_markup, 'Raw {{ in visible markup')
    require('id="examples">' in source, 'Missing examples data')
    examples = json.loads(source.split('id="examples">')[1].split('</script>')[0])
    require(isinstance(examples, dict) and set(examples) == {'phases', 'phasesJp', 'groups', 'parents'}, 'Unexpected examples shape')
    require(isinstance(examples['phases'], list) and len(examples['phases']) == build.PHASE_COUNT, 'Unexpected phase count')
    require(isinstance(examples['phasesJp'], list) and len(examples['phasesJp']) == build.PHASE_COUNT, 'Unexpected phase name count')
    require(all(isinstance(v, str) and v for v in examples['phases'] + examples['phasesJp']), 'Missing phase names')
    require(len(examples['groups']) == build.GROUP_COUNT, 'Unexpected group count')
    parents = examples['parents']
    require(isinstance(parents, dict), 'Unexpected parent map')
    for pid, pref in parents.items():
        require(isinstance(pid, str) and re.fullmatch(r'T[0-9]{4}', pid) and isinstance(pref, dict) and set(pref) == {'id', 'en', 'ja'} and pref['id'] == pid and all(isinstance(v, str) and v for v in pref.values()), 'Invalid parent reference')
    total = 0
    group_phases = set()
    sub_parents = set()
    sample_ids = set()
    labels = set()
    texts = set()
    for g in examples['groups']:
        require(len(g) == 4 and type(g[0]) is int and isinstance(g[1], str) and g[1] and isinstance(g[2], list) and type(g[3]) is dict, 'Group must have 4 elements with ref object')
        require(build.PHASE_MIN <= g[0] <= build.PHASE_MAX, 'Invalid group phase: ' + str(g[0]))
        group_phases.add(g[0])
        require(set(g[3]) == {'id', 'en', 'ja', 'references'} and all(isinstance(v, str) and v for v in (g[3]['id'], g[3]['en'], g[3]['ja'])), 'Invalid group reference')
        tid = g[3]['id']
        require(re.fullmatch(r'T[0-9]{4}(?:\.[0-9]{3})?', tid), 'Invalid group ID: ' + str(tid))
        build.validate_references(g[3]['references'], tid)
        if '.' in tid:
            sub_parents.add(tid.split('.')[0])
        rows = g[2]
        total += len(rows)
        for row in rows:
            require(len(row) == 4, 'Row must have 4 elements: label, key, kind, description')
            label, key, kind, desc = row
            require(kind in {'cmd', 'artifact', 'note'}, 'Invalid kind: ' + str(kind))
            require(all(isinstance(v, str) and v.strip() for v in (label, key, desc)), 'Empty row field: ' + str(key))
            require(len(label) <= 60 and '{{' not in label, 'Invalid label: ' + str(key))
            require(label not in labels, 'Duplicate sample label: ' + label)
            labels.add(label)
            require(desc not in texts, 'Duplicate sample text: ' + str(key))
            texts.add(desc)
            require(isinstance(key, str) and re.fullmatch(rf'{g[0]:02d}-[0-9]{{2}}', key), 'Invalid sample ID: ' + str(key))
            require(key not in sample_ids, 'Duplicate sample ID: ' + key)
            sample_ids.add(key)
    require(set(parents) <= sub_parents, 'Unused parent reference')
    require(group_phases == set(range(build.PHASE_MIN, build.PHASE_MAX + 1)), 'Unexpected phase set')
    require(total == build.SAMPLE_COUNT, 'Unexpected example count: ' + str(total))
    require("default-src 'none'" in source and "connect-src 'none'" in source, 'Missing CSP')
    for tag in ('script', 'style'):
        block, = re.findall(f'<{tag}>(.*?)</{tag}>', source, re.S)
        require(f"{tag}-src '{digest(block)}'" in source, 'CSP hash mismatched')
    return hashlib.sha256(data).hexdigest()


def check_directory():
    require(not SITE_DIR.is_symlink() and not PAGE.is_symlink() and not (ROOT / 'dist').is_symlink(), 'Output directory must not be a symlink')
    if SITE_DIR.exists():
        require(all(p.name == 'index.html' and p.is_file() and not p.is_symlink() for p in SITE_DIR.iterdir()), 'Unexpected file in dist/site folder')


def package():
    check_directory()
    page = render()
    digest_value = validate(page)
    build.write_output(PAGE, page)
    return digest_value


def check():
    check_directory()
    require(PAGE.is_file(), 'Missing dist/site/index.html; run python3 tools/package.py first')
    current = PAGE.read_bytes()
    fresh = render()
    require(current == fresh, 'dist/site/index.html differs from the current sources; run python3 tools/package.py')
    digest_value = validate(current)
    return digest_value


USAGE = 'Usage: python3 tools/package.py [--check]'

if __name__ == '__main__':
    args = sys.argv[1:]
    if args == []:
        value = package()
        print(f'Generated and verified dist/site/index.html ({PAGE.stat().st_size} bytes, sha256 {value})')
    elif args == ['--check']:
        value = check()
        print(f'Verified dist/site/index.html matches sources ({PAGE.stat().st_size} bytes, sha256 {value})')
    elif args in (['-h'], ['--help']):
        print(USAGE)
        print()
        print('Without options, build dist/site/index.html and verify the generated page.')
        print('With --check, verify the existing page matches the current sources without modifying it.')
    else:
        raise SystemExit(USAGE)
