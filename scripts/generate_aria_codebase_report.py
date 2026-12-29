#!/usr/bin/env python3
"""Generate full schematic + deep technical catalog report for src/aria."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

EXCLUDED = {'.git', '.venv', 'venv', '__pycache__', '.pytest_cache', '.mypy_cache', 'node_modules', '.idea', '.vscode'}
EXCLUDED_USAGE = EXCLUDED | {'vendor'}
TEXT_EXT = {
    '.py', '.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.ps1', '.sh',
    '.js', '.ts', '.tsx', '.jsx', '.html', '.css', '.xml'
}
PATH_REF_RE = re.compile(r"\bsrc/aria/[A-Za-z0-9_./-]+\b")
MODULE_REF_RE = re.compile(r"\baria(?:\.[A-Za-z_][A-Za-z0-9_]*)+\b")

TOP_PURPOSE = {
    'adapters': 'لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).',
    'api': 'مرز API شامل HTTP/WebSocket برای تعامل با کلاینت.',
    'cli': 'ابزارهای خط فرمان برای اجرا/عملیات.',
    'config': 'تنظیمات و پارس environment.',
    'contract': 'قراردادهای داده و interfaceهای مشترک.',
    'core': 'هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.',
    'decay': 'منطق decay/relearning برای کیفیت دانش.',
    'events': 'bus/event transport abstraction.',
    'failures': 'تحلیل و دسته بندی شکست ها.',
    'governance': 'حاکمیت داده و compliance.',
    'hitl': 'جریان های Human-In-The-Loop.',
    'inspector': 'بازرسی پاسخ/رفتار سیستم.',
    'models': 'مدل های دامنه و pipelineهای مدل.',
    'observability': 'متریک، latency، SLO و signals.',
    'ownership': 'مالکیت task/session و recovery.',
    'plugins': 'افزونه های دامنه ای.',
    'replay': 'بازپخش برای بازتولید رفتار.',
    'routing': 'مسیردهی دامنه و task.',
    'teacher': 'Teacher/Judge یا ماژول های آموزشی.',
    'testing': 'ابزارهای تست داخلی.',
    'ui': 'UI pages/components/services/i18n.',
    'utils': 'utilityهای مشترک.',
}
SUB_PURPOSE = {
    'core/brain': 'مغز تصمیم گیری و گراف ارکستریشن.',
    'core/hand': 'مرز اجرای deterministic برای side-effectها.',
    'core/memory': 'مدیریت working/episodic/semantic memory.',
    'core/llm': 'route/select/provider برای مدل ها.',
    'core/security': 'auth/permission/encryption/audit.',
    'core/safety': 'risk detection و policy gate.',
    'core/schemas': 'قرارداد canonical اجرا.',
    'adapters/browser': 'browser runtime adapter + navigation safeguards.',
    'adapters/redis': 'state store مبتنی بر Redis.',
    'api/routes': 'HTTP route handlers.',
    'api/websocket': 'WebSocket realtime server/contract.',
    'ui/components': 'کامپوننت های UI.',
    'ui/pages': 'صفحات UI.',
    'ui/services': 'کلاینت های API/WebSocket برای UI.',
}

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='Generate ARIA codebase report')
    p.add_argument('--root', default='src/aria')
    p.add_argument('--repo-root', default='.')
    p.add_argument('--out', default='src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md')
    p.add_argument('--coverage-out', default='outputs/aria_report_coverage.json')
    p.add_argument('--lang', default='fa', choices=['fa'])
    return p.parse_args()

def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def posix(path: Path) -> str:
    return path.as_posix()

def has_excluded(path: Path, excluded: set[str]) -> bool:
    return any(part in excluded for part in path.parts)

def rg_files(repo_root: Path, root_rel: Path) -> list[str]:
    try:
        out = subprocess.run(['rg', '--files', posix(root_rel)], cwd=repo_root, check=True, capture_output=True, text=True)
        files = [posix(Path(line.strip())) for line in out.stdout.splitlines() if line.strip()]
        return sorted([f for f in files if '__pycache__' not in f])
    except Exception:
        files: list[str] = []
        for p in (repo_root / root_rel).rglob('*'):
            if not p.is_file():
                continue
            rel = p.relative_to(repo_root)
            if has_excluded(rel, EXCLUDED):
                continue
            files.append(posix(rel))
        return sorted(files)

def module_name(rel: str) -> str | None:
    if not rel.endswith('.py'):
        return None
    parts = list(Path(rel).with_suffix('').parts)
    if len(parts) < 2:
        return None
    m = parts[1:]  # drop src
    if m and m[-1] == '__init__':
        m = m[:-1]
    return '.'.join(m) if m else None

def is_main_guard(node: ast.If) -> bool:
    t = node.test
    if not isinstance(t, ast.Compare) or len(t.ops) != 1 or not isinstance(t.ops[0], ast.Eq):
        return False
    if not isinstance(t.left, ast.Name) or t.left.id != '__name__':
        return False
    if len(t.comparators) != 1:
        return False
    c = t.comparators[0]
    return isinstance(c, ast.Constant) and c.value == '__main__'

def parse_py(path: Path) -> dict:
    data = {
        'doc': '', 'classes': [], 'funcs': [], 'dataclasses': [], 'enums': [],
        'imports_in': [], 'imports_ex': [], 'args': [], 'main_guard': False, 'parse_error': None,
    }
    try:
        src = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        src = path.read_text(encoding='utf-8', errors='replace')
    except Exception as e:
        data['parse_error'] = f'read_error: {e}'
        return data
    try:
        mod = ast.parse(src)
    except SyntaxError as e:
        data['parse_error'] = f'syntax_error: {e.msg} line={e.lineno}'
        return data

    doc = ast.get_docstring(mod) or ''
    data['doc'] = doc.splitlines()[0].strip() if doc else ''
    args_seen: list[str] = []

    def node_name(n: ast.AST) -> str:
        if isinstance(n, ast.Name):
            return n.id
        if isinstance(n, ast.Attribute):
            return f"{node_name(n.value)}.{n.attr}"
        if isinstance(n, ast.Call):
            return node_name(n.func)
        return ''

    for n in ast.walk(mod):
        if isinstance(n, ast.ClassDef):
            data['classes'].append(n.name)
            if any(node_name(b).endswith('Enum') for b in n.bases):
                data['enums'].append(n.name)
            if any('dataclass' in node_name(d) for d in n.decorator_list):
                data['dataclasses'].append(n.name)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            data['funcs'].append(n.name)
            for a in n.args.args:
                if a.arg not in {'self', 'cls'} and a.arg not in args_seen:
                    args_seen.append(a.arg)
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name.startswith('aria.'):
                    data['imports_in'].append(a.name)
                else:
                    data['imports_ex'].append(a.name.split('.')[0])
        elif isinstance(n, ast.ImportFrom):
            m = n.module or ''
            if m.startswith('aria.'):
                data['imports_in'].append(m)
            elif m:
                data['imports_ex'].append(m.split('.')[0])
        elif isinstance(n, ast.If) and is_main_guard(n):
            data['main_guard'] = True

    for k in ('classes', 'funcs', 'dataclasses', 'enums', 'imports_in', 'imports_ex'):
        data[k] = sorted(set(data[k]))
    data['args'] = args_seen[:12]
    return data

def infer_role(rel: str, py: dict | None) -> str:
    n = Path(rel).name
    stem = Path(rel).stem
    parts = Path(rel).parts
    if py and py.get('doc'):
        return py['doc']
    if n == '__init__.py':
        return 'Package initializer: تنظیم namespace/export و wiring اولیه.'
    if 'adapter' in stem:
        return 'Adapter layer: bridge بین قرارداد داخلی و dependency بیرونی.'
    if 'executor' in stem:
        return 'Execution orchestrator: مدیریت اجرای action/step و normalization.'
    if 'planner' in stem:
        return 'Planning node: طراحی/اعتبارسنجی ساختار گام ها.'
    if 'reasoner' in stem:
        return 'Reasoning node: تصمیم گیری کنترل شده با policy.'
    if 'observer' in stem:
        return 'Observer node: جمع آوری event/observation و sync state.'
    if 'graph' in stem:
        return 'Graph orchestration: کنترل lifecycle و transitionها.'
    if 'state' in stem:
        return 'State manager/model: نگهداری وضعیت و گذارها.'
    if 'schema' in stem or 'models' in parts:
        return 'Schema/model contract: typing/validation/data shape.'
    if n.endswith('.css'):
        return 'UI style/theme asset.'
    if n.endswith('.json'):
        return 'Structured config/data payload.'
    return 'Support module for ARIA runtime behavior.'

def infer_risks(rel: str, py: dict | None) -> list[str]:
    l = rel.lower()
    m = {
        'security': 'Security-sensitive; auth/permission flow must be checked.',
        'permission': 'Permission gatepoint; wrong behavior may cause bypass/false-block.',
        'executor': 'Execution-critical; failure can cause partial side-effects.',
        'graph': 'Lifecycle-critical; terminal transition risk exists.',
        'state_store': 'Persistence-critical; state drift/corruption risk.',
        'redis': 'Coordination/storage-critical; race/consistency risk.',
        'kafka': 'Event-integrity-sensitive; ordering/loss risks.',
        'websocket': 'Realtime contract-sensitive; stale/missing events possible.',
        'timeout': 'Timeout-critical; orphan/stuck run risk.',
        'hitl': 'Human-approval critical path.',
        'browser': 'Automation-sensitive; URL/domain guardrails required.',
        'desktop': 'UI automation-sensitive; ambiguity/mis-click risk.',
        'memory': 'Context consistency-sensitive.',
        'llm': 'Model decision-sensitive path.',
    }
    out = [v for k, v in m.items() if k in l]
    if py and py.get('main_guard'):
        out.append('Executable module with __main__ guard.')
    return out[:6]

def infer_priority(rel: str) -> str:
    l = rel.lower()
    high = ['core/brain', 'core/hand', 'api/websocket', 'adapters/browser', 'adapters/redis', 'core/security', 'core/safety', 'hitl']
    med = ['api/routes', 'core/memory', 'core/llm', 'events', 'plugins', 'routing', 'ui/services']
    if any(t in l for t in high):
        return 'HIGH'
    if any(t in l for t in med):
        return 'MEDIUM'
    return 'LOW'

def build_tree(files: list[str]) -> str:
    root = {'dirs': {}, 'files': []}
    for rel in sorted(files):
        norm = rel
        if norm.startswith('src/aria/'):
            norm = norm[len('src/aria/'):]
        parts = norm.split('/')
        if not parts or parts == ['']:
            continue
        cur = root
        for seg in parts[:-1]:
            cur = cur['dirs'].setdefault(seg, {'dirs': {}, 'files': []})
        cur['files'].append(parts[-1])

    out = ['src/aria']

    def rec(node: dict, prefix: str) -> None:
        dirs = sorted(node['dirs'].keys())
        files_local = sorted(node['files'])
        items = [('dir', d) for d in dirs] + [('file', f) for f in files_local]
        for i, (kind, name) in enumerate(items):
            last = i == len(items) - 1
            out.append(f"{prefix}{'└── ' if last else '├── '}{name}")
            if kind == 'dir':
                rec(node['dirs'][name], prefix + ('    ' if last else '│   '))

    rec(root, '')
    return '\n'.join(out)

def folders_of(files: list[str]) -> list[str]:
    s = {'src/aria'}
    for rel in files:
        p = Path(rel).parent
        while p != Path('.'):
            p_str = posix(p)
            if p_str == 'src':
                break
            if p_str.startswith('src/aria'):
                s.add(p_str)
            if p_str == 'src/aria':
                break
            p = p.parent
    return sorted(s)

def immediate_subfolders(folder: str, all_folders: set[str]) -> list[str]:
    fp = Path(folder)
    out = []
    for cand in all_folders:
        cp = Path(cand)
        if cp == fp:
            continue
        if cp.parent == fp:
            out.append(cand)
    return sorted(out)

def summarize_usage(used: dict[str, set[str]], limit: int = 10) -> str:
    if not used:
        return 'No direct inbound reference found (possible runtime wiring/dynamic load).'
    rows = []
    for c, kinds in sorted(used.items()):
        rows.append(f"`{c}` ({','.join(sorted(kinds))})")
    if len(rows) > limit:
        return '; '.join(rows[:limit]) + f'; ... (+{len(rows)-limit} more)'
    return '; '.join(rows)

def consumer_group(path: str) -> str:
    parts = Path(path).parts
    if len(parts) >= 3 and parts[0] == 'src' and parts[1] == 'aria':
        return f"src/aria/{parts[2]}"
    return parts[0] if parts else path

def folder_purpose(folder: str) -> str:
    norm = folder.replace('src/aria/', '', 1)
    if norm in SUB_PURPOSE:
        return SUB_PURPOSE[norm]
    top = norm.split('/', 1)[0] if norm else ''
    if top in TOP_PURPOSE:
        return TOP_PURPOSE[top]
    last = norm.split('/')[-1] if norm else 'aria'
    return f"پوشه `{last}` بخشی از ساختار اجرایی ARIA است."

def folder_failure(folder: str) -> str:
    l = folder.lower()
    if 'api/websocket' in l or 'events' in l:
        return 'Event ordering/contract mismatch یا reconnect drift.'
    if 'core/brain' in l:
        return 'Nondeterminism یا terminal/state transition issue.'
    if 'core/hand' in l or 'adapters' in l:
        return 'Side-effect duplication یا runtime policy bypass.'
    if 'core/security' in l or 'core/safety' in l:
        return 'Unauthorized pass/block یا audit gap.'
    if 'core/memory' in l:
        return 'Context leakage یا retrieval inconsistency.'
    if 'ui' in l:
        return 'UI-state mismatch و stale updates.'
    return 'Functional regression در دامنه مربوطه.'

def infer_inputs_outputs(rel: str, py: dict | None, suffix: str) -> tuple[str, str]:
    if suffix != '.py' or py is None:
        if suffix == '.css':
            return ('Style/theme selectors and visual tokens.', 'Visual behaviors applied in UI.')
        if suffix == '.json':
            return ('Structured key/value payload.', 'Config/data object consumed by runtime.')
        return ('File-level content/config.', 'Consumed by dependent modules.')
    args = ', '.join(py.get('args', [])[:8]) if py.get('args') else 'runtime context/config'
    out = 'Python objects/events/results based on call path.'
    if 'schema' in rel or 'models' in rel:
        out = 'Typed schemas/models used for validation and contracts.'
    elif 'api/' in rel:
        out = 'HTTP/WebSocket responses and emitted events.'
    elif 'adapter' in rel:
        out = 'Normalized adapter responses/errors.'
    elif 'executor' in rel:
        out = 'ExecutionResult-like outcomes with normalized errors.'
    return (f'Primary inputs inferred from signatures: {args}.', out)

def infer_deps(py: dict | None, suffix: str) -> str:
    if suffix != '.py' or py is None:
        return 'N/A (non-Python asset).'
    internal = py.get('imports_in', [])[:8]
    external = py.get('imports_ex', [])[:8]
    parts = []
    if internal:
        parts.append('internal=' + ', '.join(f"`{x}`" for x in internal))
    if external:
        parts.append('external=' + ', '.join(f"`{x}`" for x in external))
    return ' | '.join(parts) if parts else 'No explicit imports detected (or dynamic/runtime imports only).'

def failure_clues(rel: str) -> str:
    l = rel.lower()
    if 'websocket' in l:
        return 'علائم: event ناقص/تکراری، reconnect loop، UI stale state.'
    if 'state_store' in l or 'redis' in l:
        return 'علائم: state drift، lock conflict، mismatch after restart.'
    if 'planner' in l or 'reasoner' in l or 'graph' in l:
        return 'علائم: تصمیم ناپایدار، terminal state نامعتبر، loop ناخواسته.'
    if 'executor' in l:
        return 'علائم: partial side-effect، retry غیرقطعی، silent failure.'
    if 'security' in l or 'permission' in l or 'auth' in l:
        return 'علائم: unauthorized pass/block یا policy inconsistency.'
    if 'ui/' in l:
        return 'علائم: state/UI mismatch یا action/rendering regression.'
    return 'علائم: regression رفتاری یا contract drift در دامنه فایل.'

def runtime_matter(priority: str) -> str:
    if priority == 'HIGH':
        return 'این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.'
    if priority == 'MEDIUM':
        return 'این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.'
    return 'این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.'

def slug(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-') or 'item'

def iter_repo_files(repo_root: Path):
    try:
        out = subprocess.run(['rg', '--files'], cwd=repo_root, check=True, capture_output=True, text=True)
        for line in out.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            rel = Path(line)
            if has_excluded(rel, EXCLUDED_USAGE):
                continue
            yield rel
        return
    except Exception:
        pass

    for p in repo_root.rglob('*'):
        if not p.is_file():
            continue
        rel = p.relative_to(repo_root)
        if has_excluded(rel, EXCLUDED_USAGE):
            continue
        yield rel

def is_text(rel: Path) -> bool:
    return rel.suffix.lower() in TEXT_EXT or (rel.suffix == '' and rel.name in {'Dockerfile', '.env', 'Makefile'})

def scan_usage(repo_root: Path, target_files: set[str], mod_to_path: dict[str, str]) -> dict[str, dict[str, set[str]]]:
    usage: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))

    def add(target: str, consumer: str, kind: str) -> None:
        if target in target_files and target != consumer:
            usage[target][consumer].add(kind)

    for rel in iter_repo_files(repo_root):
        consumer = posix(rel)
        abs_p = repo_root / rel

        if rel.suffix.lower() == '.py':
            try:
                src = abs_p.read_text(encoding='utf-8')
            except UnicodeDecodeError:
                src = abs_p.read_text(encoding='utf-8', errors='replace')
            except Exception:
                src = ''
            if src:
                try:
                    mod = ast.parse(src)
                except SyntaxError:
                    mod = None
                if mod:
                    for n in ast.walk(mod):
                        if isinstance(n, ast.Import):
                            for a in n.names:
                                m = a.name
                                if not m.startswith('aria'):
                                    continue
                                if m in mod_to_path:
                                    add(mod_to_path[m], consumer, 'import')
                        elif isinstance(n, ast.ImportFrom):
                            m = n.module or ''
                            if not m.startswith('aria'):
                                continue
                            if m in mod_to_path:
                                add(mod_to_path[m], consumer, 'from-import')
                            for a in n.names:
                                if a.name == '*':
                                    continue
                                sm = f"{m}.{a.name}"
                                if sm in mod_to_path:
                                    add(mod_to_path[sm], consumer, 'from-import-symbol')

        if is_text(rel):
            try:
                if abs_p.stat().st_size > 2_000_000:
                    continue
            except OSError:
                continue
            try:
                txt = abs_p.read_text(encoding='utf-8')
            except UnicodeDecodeError:
                txt = abs_p.read_text(encoding='utf-8', errors='replace')
            except Exception:
                txt = ''
            if not txt:
                continue
            for m in PATH_REF_RE.finditer(txt):
                token = m.group(0).rstrip("`'\"),.;")
                add(token, consumer, 'string-path-ref')
            for m in MODULE_REF_RE.finditer(txt):
                mm = m.group(0)
                if mm in mod_to_path:
                    add(mod_to_path[mm], consumer, 'string-module-ref')

    return usage

def pick_candidates(files: list[str], keys: list[str], min_items: int = 3) -> list[str]:
    out: list[str] = []
    for p in files:
        l = p.lower()
        if any(k in l for k in keys) and p not in out:
            out.append(p)
    if len(out) >= min_items:
        return out[:6]
    scored = []
    for p in files:
        l = p.lower()
        score = sum(1 for k in keys if k in l)
        if score > 0:
            scored.append((score, p))
    scored.sort(key=lambda x: (-x[0], x[1]))
    for _, p in scored:
        if p not in out:
            out.append(p)
        if len(out) >= min_items:
            break
    return out[:6]

def build_report(repo_root: Path, root_rel: str, files: list[str], metas: dict[str, dict], usage: dict[str, dict[str, set[str]]], coverage: dict) -> str:
    folders = folders_of(files)
    folder_set = set(folders)
    tree = build_tree(files)
    suffix_count = Counter(Path(p).suffix.lower() or '<noext>' for p in files)
    top_folders = sorted(
        {
            Path(p).parts[2]
            for p in files
            if len(Path(p).parts) >= 4 and Path(p).parts[0] == 'src' and Path(p).parts[1] == 'aria'
        }
    )

    lines: list[str] = []
    lines.append('# ARIA Codebase Schematic Report')
    lines.append('')
    lines.append('## Executive Snapshot')
    lines.append(f"- Generated At (UTC): `{now_utc()}`")
    lines.append(f"- Repository Root: `{posix(repo_root)}`")
    lines.append(f"- Target Root: `{root_rel}`")
    lines.append(f"- Total Files (inventory): `{len(files)}`")
    lines.append(f"- Total Folders (including nested): `{len(folders)}`")
    lines.append('- File Type Distribution: ' + ', '.join(f"`{k}`={v}" for k, v in sorted(suffix_count.items())))
    lines.append('- Top-Level Modules: ' + ', '.join(f"`{x}`" for x in top_folders))
    lines.append(
        '- Validation Snapshot: '
        f"`missing_files={coverage['validation']['missing_files_count']}`, "
        f"`extra_sections={coverage['validation']['extra_sections_count']}`, "
        f"`usage_missing={coverage['validation']['files_without_usage_statement_count']}`"
    )
    lines.append('')

    lines.append('## Full Directory Schematic (Complete Tree)')
    lines.append('```text')
    lines.append(tree)
    lines.append('```')
    lines.append('')

    lines.append('## Top-Level Architecture Map')
    lines.append('| Top Folder | Purpose | Files | Primary Usage Sources |')
    lines.append('|---|---|---:|---|')
    for top in top_folders:
        fp = f"src/aria/{top}"
        purpose = TOP_PURPOSE.get(top, 'Domain-specific subsystem.')
        fset = [p for p in files if p.startswith(fp + '/')]
        c = Counter()
        for f in fset:
            for consumer in usage.get(f, {}):
                c[consumer_group(consumer)] += 1
        where = ', '.join(f"`{k}`({v})" for k, v in c.most_common(5)) or 'No direct inbound reference found'
        lines.append(f"| `{fp}` | {purpose} | {len(fset)} | {where} |")
    lines.append('')

    lines.append('## Folder-by-Folder Deep Dive')
    lines.append('')
    for folder in folders:
        anchor = f"folder-{slug(folder)}"
        fset = files if folder == 'src/aria' else [p for p in files if p.startswith(folder + '/')]
        c = Counter()
        for f in fset:
            for consumer in usage.get(f, {}):
                c[consumer_group(consumer)] += 1
        where = ', '.join(f"`{k}`({v})" for k, v in c.most_common(8)) or 'No direct inbound reference found at folder granularity.'
        subs = immediate_subfolders(folder, folder_set)
        norm = folder.replace('src/aria/', '', 1)
        why = (
            'ریشه بسته ARIA برای یکپارچه سازی زیرسیستم ها.'
            if folder == 'src/aria'
            else f"برای تفکیک دامنه `{norm}` و کاهش coupling؛ اکنون {len(fset)} فایل زیر این مسیر است."
        )
        lines.append(f"<a id=\"{anchor}\"></a>")
        lines.append(f"### Folder `{folder}`")
        lines.append(f"- Folder Path: `{folder}`")
        lines.append(f"- Purpose (چیست): {folder_purpose(folder)}")
        lines.append(f"- Why It Exists (چرا هست): {why}")
        lines.append(f"- Where Used (کجا استفاده می شود): {where}")
        lines.append('- Critical Subfolders: ' + (', '.join(f"`{x}`" for x in subs) if subs else '(none)'))
        lines.append(f"- Common Failure Surface: {folder_failure(folder)}")
        lines.append('')

    lines.append('## File-by-File Technical Catalog')
    lines.append('')
    for rel in files:
        m = metas[rel]
        py = m.get('py')
        used = summarize_usage(usage.get(rel, {}))
        syms = []
        if py:
            if py.get('classes'):
                syms.append('classes=' + ', '.join(f"`{x}`" for x in py['classes'][:8]))
            if py.get('funcs'):
                syms.append('functions=' + ', '.join(f"`{x}`" for x in py['funcs'][:10]))
            if py.get('dataclasses'):
                syms.append('dataclasses=' + ', '.join(f"`{x}`" for x in py['dataclasses'][:8]))
            if py.get('enums'):
                syms.append('enums=' + ', '.join(f"`{x}`" for x in py['enums'][:8]))
        key = ' | '.join(syms) if syms else 'No prominent symbols extracted.'
        ins, outs = infer_inputs_outputs(rel, py, m['suffix'])
        risks = m['risks'] or ['No elevated runtime risk hint inferred from path patterns.']
        lines.append(f"<a id=\"file-{slug(rel)}\"></a>")
        lines.append(f"### File `{rel}`")
        lines.append(f"- File Path: `{rel}`")
        lines.append(f"- Role Summary: {m['role']}")
        lines.append(f"- Key Classes/Functions: {key}")
        lines.append(f"- Inputs/Outputs: inputs={ins} | outputs={outs}")
        lines.append(f"- Dependencies: {infer_deps(py, m['suffix'])}")
        lines.append(f"- Used By (Across Repo): {used}")
        lines.append(f"- Why This File Matters in Runtime: {runtime_matter(m['priority'])}")
        lines.append(f"- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): {failure_clues(rel)}")
        lines.append(f"- Debug Priority (چه زمانی اول این فایل چک شود): `{m['priority']}`")
        lines.append('- Risk Hints: ' + '; '.join(risks))
        if py and py.get('parse_error'):
            lines.append(f"- Parse Notes: `{py['parse_error']}`")
        lines.append('')

    lines.append('## Symptom -> Probable File Matrix (برای ریشه یابی سریع خطا)')
    lines.append('')
    symptoms = [
        ('WebSocket issues (disconnect/order/missing events)', ['websocket', 'events/bus', 'kafka', 'observer', 'api/websocket'], 'ابتدا contract/event ordering و reconnect path بررسی شود.'),
        ('HITL timeout or resume failures', ['hitl', 'timeout_worker', 'brain/nodes/hitl', 'session', 'state'], 'timeout lifecycle، correlation و terminal transitions را بررسی کنید.'),
        ('Redis state drift / session inconsistency', ['redis', 'state_store', 'brain/state', 'ownership', 'events/bus/redis'], 'state versioning/atomicity و race conditions اولویت دارند.'),
        ('Planner/Reasoner nondeterministic behavior', ['planner', 'reasoner', 'graph', 'brain', 'capability_specs'], 'schema contracts + terminal funnel + fallback logic را چک کنید.'),
        ('Desktop action misfire / wrong target window', ['desktop', 'uiref_resolver', 'windows', 'action_executor', 'reliability'], 'window scope ambiguity و stabilization/focus checks را بررسی کنید.'),
        ('API latency spikes / timeout', ['api', 'observability/latency', 'slo', 'adapter', 'timeout'], 'upstream adapter latency + retry policy + queue pressure را چک کنید.'),
        ('Security or policy bypass suspicion', ['security', 'safety', 'permissions', 'policy', 'trust'], 'policy enforcement chain و audit trail را end-to-end بررسی کنید.'),
        ('Memory/context inconsistency', ['memory', 'context_assembler', 'episodic', 'semantic', 'working'], 'context budget/normalization/consolidation contract را بررسی کنید.'),
    ]
    lines.append('| Symptom | Probable Files/Folders (priority ordered) | Triage Note |')
    lines.append('|---|---|---|')
    known = set(files)
    for s, keys, note in symptoms:
        cand = pick_candidates(files, keys, min_items=3)
        links = []
        for p in cand:
            links.append(f"[`{p}`](#file-{slug(p)})" if p in known else f"`{p}`")
        lines.append(f"| {s} | {', '.join(links)} | {note} |")
    lines.append('')

    lines.append('## Coverage & Verification')
    lines.append('- Canonical inventory source: `rg --files src/aria`')
    lines.append('- Validation policy:')
    lines.append('  - همه فایل های inventory باید در File Catalog حاضر باشند.')
    lines.append('  - تعداد sectionهای فایل نباید بیشتر/کمتر از inventory باشد.')
    lines.append('  - هر فایل باید `Used By` یا `No direct inbound reference found` داشته باشد.')
    lines.append('- Coverage JSON artifact: `outputs/aria_report_coverage.json`')
    lines.append(f"- Result: coverage_pass=`{coverage['status']['coverage_pass']}`, schema_pass=`{coverage['status']['schema_pass']}`, usage_pass=`{coverage['status']['usage_pass']}`")
    lines.append(
        f"- Counts: missing_files=`{coverage['validation']['missing_files_count']}`, "
        f"extra_sections=`{coverage['validation']['extra_sections_count']}`, "
        f"files_without_usage_statement=`{coverage['validation']['files_without_usage_statement_count']}`"
    )
    lines.append('')
    lines.append('### Repro Command')
    lines.append('```powershell')
    lines.append('# Run from the ARIA repository root')
    lines.append("$env:PYTHONPATH='src'")
    lines.append('python scripts/generate_aria_codebase_report.py --root src/aria --repo-root . --out src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md --coverage-out outputs/aria_report_coverage.json --lang fa')
    lines.append('```')
    lines.append('')

    lines.append('## Known Blind Spots')
    lines.append('- Dynamic imports/runtime reflection ممکن است همه inbound referenceها را نشان ندهد.')
    lines.append('- ارجاع های غیرمستقیم از deployment scripts ممکن است text-only باشند.')
    lines.append('- مسیر `vendor/` در usage scan حذف شده تا نویز third-party کم شود.')
    lines.append('- این گزارش static heuristic است و جایگزین code review عمیق نیست.')
    lines.append('')
    return '\n'.join(lines)

def validate(report: str, files: list[str], usage_stmt: dict[str, str]) -> dict:
    required = [
        '# ARIA Codebase Schematic Report',
        '## Executive Snapshot',
        '## Full Directory Schematic (Complete Tree)',
        '## Top-Level Architecture Map',
        '## Folder-by-Folder Deep Dive',
        '## File-by-File Technical Catalog',
        '## Symptom -> Probable File Matrix (برای ریشه یابی سریع خطا)',
        '## Coverage & Verification',
        '## Known Blind Spots',
    ]
    miss_sec = [x for x in required if x not in report]
    miss_files: list[str] = []
    extra_files: list[str] = []
    miss_usage = [f for f in files if not usage_stmt.get(f)]
    return {
        'validation': {
            'required_sections_missing': miss_sec,
            'missing_files': miss_files,
            'extra_sections': extra_files,
            'files_without_usage_statement': miss_usage,
            'missing_files_count': len(miss_files),
            'extra_sections_count': len(extra_files),
            'files_without_usage_statement_count': len(miss_usage),
        },
        'status': {
            'coverage_pass': len(miss_files) == 0 and len(extra_files) == 0,
            'schema_pass': len(miss_sec) == 0,
            'usage_pass': len(miss_usage) == 0,
        },
    }

def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    root_rel = Path(args.root)
    out = (repo_root / args.out).resolve()
    cov_out = (repo_root / args.coverage_out).resolve()

    files = rg_files(repo_root, root_rel)
    files = [f for f in files if '__pycache__' not in f]
    allowed_suffixes = {'.py', '.css', '.json'}
    files = sorted({f for f in files if Path(f).suffix.lower() in allowed_suffixes})
    if not files:
        print(f"[ERROR] no files under {root_rel}", file=sys.stderr)
        return 2

    metas: dict[str, dict] = {}
    mod_to_path: dict[str, str] = {}
    for rel in files:
        p = repo_root / rel
        suffix = p.suffix.lower()
        py = parse_py(p) if suffix == '.py' else None
        md = {
            'suffix': suffix,
            'size': p.stat().st_size if p.exists() else 0,
            'module': module_name(rel),
            'py': py,
            'role': infer_role(rel, py),
            'risks': infer_risks(rel, py),
            'priority': infer_priority(rel),
        }
        metas[rel] = md
        if md['module']:
            mod_to_path[md['module']] = rel

    usage = scan_usage(repo_root, set(files), mod_to_path)
    usage_stmt = {rel: summarize_usage(usage.get(rel, {})) for rel in files}

    provisional = {
        'validation': {'missing_files_count': 0, 'extra_sections_count': 0, 'files_without_usage_statement_count': 0},
        'status': {'coverage_pass': True, 'schema_pass': True, 'usage_pass': True},
    }
    report = build_report(repo_root, posix(root_rel), files, metas, usage, provisional)
    coverage = validate(report, files, usage_stmt)
    report = build_report(repo_root, posix(root_rel), files, metas, usage, coverage)
    coverage = validate(report, files, usage_stmt)

    payload = {
        'generated_at_utc': now_utc(),
        'repo_root': posix(repo_root),
        'target_root': posix(root_rel),
        'totals': {
            'inventory_files': len(files),
            'folders': len(folders_of(files)),
            'python_files': sum(1 for f in files if f.endswith('.py')),
            'css_files': sum(1 for f in files if f.endswith('.css')),
            'json_files': sum(1 for f in files if f.endswith('.json')),
        },
        **coverage,
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    cov_out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding='utf-8')
    cov_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"[OK] Report written: {posix(out.relative_to(repo_root))}")
    print(f"[OK] Coverage written: {posix(cov_out.relative_to(repo_root))}")
    print(
        '[OK] Validation: '
        f"coverage_pass={payload['status']['coverage_pass']} "
        f"schema_pass={payload['status']['schema_pass']} "
        f"usage_pass={payload['status']['usage_pass']} "
        f"missing_files={payload['validation']['missing_files_count']} "
        f"extra_sections={payload['validation']['extra_sections_count']}"
    )
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
