"""Build the offline single-file UI from src/template.html and src/data/*."""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

try:
    import yaml
except ImportError as exc:
    raise SystemExit('PyYAML is required; run: python3 -m pip install -r requirements.txt') from exc

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
DATA = SRC / 'data'
TEMPLATE = SRC / 'template.html'
CATALOG = DATA / 'attack-catalog.json'
COMMANDS = DATA / 'payload-commands.yaml'
OUTPUT = ROOT / 'dist' / 'site' / 'index.html'
COUNTS = {'enterprise': (227, 479), 'mobile': (78, 47), 'ics': (78, 26)}
VERSION = '0.4.0'
PHASE_COUNT = 18
PHASE_MIN = 3
PHASE_MAX = 17
GROUP_COUNT = 121
SAMPLE_COUNT = 251
TOKENS = ['LHOST', 'LPORT', 'RHOST', 'RPORT', 'USER', 'PASS', 'DOMAIN', 'PID', 'EXFIL']
# 種別・危険度の表示は type とラベル先頭の接頭辞に寄せる（本文に混ぜない）。
LABEL_PREFIXES = ('【高リスク】', '【要管理者】', '【非推奨】', '【ROE必須】', '【要確認】')
TEXT_PREFIXES = ('（note）', '（設定型）', '（成果物型）', '（シナリオ依存）', '（複数ステップ）', '（長文・note）', '（重量・note）', '（ケース依存）', '（T1548関連）', '（kernel exploit等）')


def require(ok, message):
    if not ok:
        raise ValueError(message)


REFERENCE_COUNT_MAX = 4
REFERENCE_LABEL_MAX = 80


def validate_references(references, entry_id):
    require(isinstance(references, list) and 1 <= len(references) <= REFERENCE_COUNT_MAX,
            'Invalid reference list in '+entry_id)
    seen_urls = set()
    for item in references:
        require(isinstance(item, dict) and set(item) == {'label','url'}, 'Invalid reference record in '+entry_id)
        label, url = item['label'], item['url']
        require(isinstance(label, str) and label.strip() == label and 0 < len(label) <= REFERENCE_LABEL_MAX,
                'Invalid reference label in '+entry_id)
        require(isinstance(url, str) and url and len(url) <= 2048
                and not any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7f or ch == '\\' for ch in url),
                'Invalid reference URL in '+entry_id)
        try:
            parts = urlsplit(url)
            hostname = parts.hostname
        except ValueError as exc:
            raise ValueError('Invalid reference URL in '+entry_id) from exc
        require(parts.scheme == 'https' and bool(parts.netloc) and bool(hostname)
                and parts.username is None and parts.password is None,
                'Reference URL must be https in '+entry_id)
        require(url not in seen_urls, 'Duplicate reference URL in '+entry_id)
        seen_urls.add(url)
    return references


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate mapping keys."""

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise yaml.constructor.ConstructorError(
                None, None, f'expected a mapping node, but found {node.id}', node.start_mark)
        self.flatten_mapping(node)
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as exc:
                raise yaml.constructor.ConstructorError(
                    None, None, f'unhashable key {key!r}', key_node.start_mark) from exc
            if duplicate:
                raise yaml.constructor.ConstructorError(
                    None, None, f'duplicate key {key!r}', key_node.start_mark)
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def read_commands():
    try:
        return yaml.load(COMMANDS.read_text(encoding='utf-8'), Loader=UniqueKeyLoader)
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f'Failed to load YAML src/data/payload-commands.yaml: {exc}') from exc


def read_names():
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    require(set(catalog) == set(COUNTS), 'Unexpected reference domains')
    seen = set()

    def label(row, parent=None):
        key = row['id']
        pattern = r'T[0-9]{4}' if not parent else parent + r'\.[0-9]{3}'
        require(re.fullmatch(pattern, key) and key not in seen, 'Invalid or duplicate ID '+key)
        seen.add(key)
        require(all(isinstance(row[k], str) and row[k] for k in ('en','ja')), 'Missing name')
        return {k:row[k] for k in ['id','en','ja']}

    output = {}
    for d, data in catalog.items():
        rows = data['groups']
        require((len(rows),sum(len(r['children']) for r in rows)) == COUNTS[d], 'Unexpected count in '+d)
        output[d] = [dict(**label(g), children=[label(c,g['id']) for c in g['children']]) for g in rows]
    return output


def read_phases(source):
    phases = source['phases']
    require(isinstance(phases, list) and len(phases) == PHASE_COUNT, 'Unexpected phase count')
    en_list, ja_list = [], []
    for i, phase in enumerate(phases, 1):
        require(isinstance(phase, dict) and set(phase) == {'n','en','ja'}, 'Invalid phase record')
        require(type(phase['n']) is int and phase['n'] == i, 'Unexpected phase number')
        require(all(isinstance(phase[k], str) and phase[k] for k in ('en','ja')), 'Missing phase name')
        en_list.append(phase['en'])
        ja_list.append(phase['ja'])
    return en_list, ja_list


def read_examples(source, catalog):
    require(isinstance(source, dict) and set(source) == {'meta','phases','entries'}, 'Unexpected command keys')
    meta = source['meta']
    require(isinstance(meta, dict) and set(meta) == {'version','source','tokens'}, 'Unexpected command meta')
    require(meta.get('version') == VERSION, 'Unexpected command version')
    require(meta.get('source') == 'src/data/payload-commands.yaml', 'Unexpected command source')
    require(meta.get('tokens') == TOKENS, 'Unexpected command tokens')
    phases, phases_jp = read_phases(source)
    names = {row['id']:(row['en'],row.get('ja',''))
             for g in catalog['enterprise'] for row in [g,*g['children']]}
    entries = source['entries']
    require(isinstance(entries, list) and len(entries) == GROUP_COUNT, 'Unexpected group count')
    groups = []
    parents = {}
    total = 0
    seen_sample_ids = set()
    seen_labels = set()
    seen_texts = set()
    phase_samples = {}
    last_phase = 0
    last_tech = ''
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == {'phase','technique','technique_name','references','samples'},
                'Invalid group record')
        phase = entry['phase']
        require(type(phase) is int and PHASE_MIN <= phase <= PHASE_MAX, 'Invalid phase')
        if phase != last_phase:
            require(phase > last_phase, 'Entries must be ordered by phase')
            last_phase, last_tech = phase, ''
        tid = entry['technique']
        require(isinstance(tid, str) and re.fullmatch(r'T[0-9]{4}(?:\.[0-9]{3})?', tid), 'Invalid technique ID')
        require(tid >= last_tech, 'Entries must be ordered by technique ID within phase: '+tid)
        last_tech = tid
        require(tid in names, 'Unknown technique ID: '+str(tid))
        en_name, ja_name = names[tid]
        require(isinstance(entry['technique_name'], str)
                and entry['technique_name'] == en_name,
                'technique_name mismatch for '+tid)
        references = validate_references(entry['references'], tid)
        # 表示名と参照情報はカタログから解決し、technique_name は完全一致を検証する。
        heading = tid+' '+en_name
        ref = {'id':tid,'en':en_name,'ja':ja_name,'references':references}
        samples = entry['samples']
        require(isinstance(samples, list) and samples, 'Missing samples in '+tid)
        rows = []
        for sample in samples:
            require(isinstance(sample, dict) and set(sample) == {'type','id','label','text'},
                    'Invalid sample record in '+tid)
            kind, key, label, desc = sample['type'], sample['id'], sample['label'], sample['text']
            require(kind in ('cmd','note','artifact'), 'Invalid kind: '+str(kind))
            require(all(isinstance(v, str) and v.strip() for v in (key, label, desc)), 'Missing sample field in '+tid)
            require(len(label) <= 60, 'Sample label too long: '+key)
            require('{{' not in label, 'Token in sample label: '+key)
            require(not any(p in label for p in TEXT_PREFIXES), 'Remove type prefix from label: '+key)
            require(all(p in LABEL_PREFIXES for p in re.findall(r'【[^】]+】', label)), 'Unknown label prefix: '+key)
            require(not any(p in desc for p in TEXT_PREFIXES), 'Remove type prefix from text: '+key)
            require(label not in seen_labels, 'Duplicate sample label: '+label)
            seen_labels.add(label)
            require(desc not in seen_texts, 'Duplicate sample text: '+key)
            seen_texts.add(desc)
            require(desc != label, 'Sample text must differ from label: '+key)
            if kind == 'cmd':
                require(not any(ch in desc for ch in '（）→') and '...' not in desc,
                        'Annotation in command text: '+key)
            for token in re.findall(r'\{\{([A-Za-z0-9_]+)\}\}', desc):
                require(token in TOKENS, 'Unknown token in '+key+': '+token)
            remainder = re.sub(r'\{\{[A-Za-z0-9_]+\}\}', '', desc)
            require('{{' not in remainder and '}}' not in remainder, 'Malformed token in '+key)
            if re.search(r'<[A-Z][A-Z0-9_]*>', desc):
                require('置換' in label, 'Label must mark placeholder replacement: '+key)
            require(re.fullmatch(rf'{phase:02d}-[0-9]{{2}}', key), 'Invalid sample ID: '+str(key))
            require(key not in seen_sample_ids, 'Duplicate sample ID: '+key)
            seen_sample_ids.add(key)
            index = phase_samples.get(phase, 0) + 1
            phase_samples[phase] = index
            require(key == f'{phase:02d}-{index:02d}', 'Sample IDs must be sequential in phase: '+key)
            rows.append([label, key, kind, desc])
        total += len(rows)
        groups.append([phase, heading, rows, ref])
        if '.' in tid:
            parent_id = tid.split('.')[0]
            require(parent_id in names, 'Missing parent technique ID: '+parent_id)
            parent_en, parent_ja = names[parent_id]
            parents.setdefault(parent_id, {
                'id': parent_id,
                'en': parent_en,
                'ja': parent_ja,
            })
    require(total == SAMPLE_COUNT, 'Unexpected sample count: '+str(total))
    require(set(phase_samples) == set(range(PHASE_MIN, PHASE_MAX+1)), 'Unexpected phase set')
    return dict(phases=phases, phasesJp=phases_jp, groups=groups, parents=parents)


def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')


def digest(content):
    return 'sha256-' + base64.b64encode(hashlib.sha256(content.encode()).digest()).decode()


def render():
    template = TEMPLATE.read_text(encoding='utf-8')
    catalog = read_names()
    source = read_commands()
    parts = {
        'DATA': encode(read_examples(source, catalog)),
    }
    for name, value in parts.items():
        require(template.count('@@'+name+'@@') == 1, 'Invalid template key '+name)
        template = template.replace('@@'+name+'@@', value)
    # Hash exact inline source bytes after substitution, not the inert JSON data.
    for tag in ('script','style'):
        blocks = re.findall(f'<{tag}>(.*?)</{tag}>', template, flags=re.S)
        require(len(blocks) == 1, 'Expected one inline '+tag)
        marker = '@@'+tag.upper()+'_HASH@@'
        require(template.count(marker) == 1, 'Invalid template hash key '+tag)
        template = template.replace(marker, digest(blocks[0]))
    require('@@' not in template and len(template.encode()) < 512*1024, 'Check template and size')
    return template.encode()


def write_output(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == content:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as target:
        temp = Path(target.name)
        target.write(content)
    try:
        temp.chmod(0o644)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1 or any(a in ('-h','--help') for a in args):
        if args and args[0] in ('-h','--help'):
            print('Usage: python3 src/build.py [output.html]')
            return 0
        raise SystemExit('Usage: python3 src/build.py [output.html]')
    output = Path(args[0]) if args else OUTPUT
    page = render()
    write_output(output, page)
    print(f'Wrote {output} ({len(page)} bytes, sha256 {hashlib.sha256(page).hexdigest()})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
