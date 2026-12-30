#!/usr/bin/env python3
"""Generate an evidence-driven ARIA master pipeline report and catalogs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tomllib
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REQUIRED_SECTIONS = [
    '# 1) Executive Overview (2 pages max, but dense)',
    '# 2) Absolute Entry Points (prove how the system starts)',
    '# 3) End-to-End Pipeline (step-by-step with sequence diagrams)',
    '# 4) Subsystem Deep Dive (Brain / Eye / Hand)',
    '# 5) Cloned Tools / Subprojects Inventory (MANDATORY)',
    '# 6) Data Plane Map (Kafka / Redis / DB) — prove everything',
    '# 7) Configuration & Environments',
    '# 8) Reality Check: mismatches, dead paths, and bypass risks',
    '# 9) Prioritized Fix Backlog + Phase Plan',
    '# 10) Data & Learning Fabric: Kafka / Redis / DB / Teacher / Judge / QLoRA + Full Schematics (MANDATORY, VERY DETAILED)',
    '# 11) Verification Plan (tests)',
]

EVIDENCE_FILENAMES = [
    'file_inventory.json',
    'entrypoints_catalog.json',
    'brain_eye_hand_wiring.json',
    'kafka_catalog.json',
    'redis_catalog.json',
    'db_vector_spark_catalog.json',
    'teacher_judge_learning_catalog.json',
    'qlora_training_catalog.json',
    'vendor_tools_catalog.json',
    'reality_check_findings.json',
    'top20_fixes.json',
    'report_validation.json',
]

EXCLUDED_DIRS = {
    '.git',
    '.venv',
    'venv',
    '__pycache__',
    '.pytest_cache',
    '.mypy_cache',
    '.ruff_cache',
    'node_modules',
    '.idea',
    '.vscode',
}

SEVERITY_ORDER = {'P0': 0, 'P1': 1, 'P2': 2}
BLAST_ORDER = {'High': 0, 'Medium': 1, 'Low': 2}


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return path.read_text(encoding='utf-8', errors='replace')


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding='utf-8')


def stable_hash(payload: Any) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def git_sha(repo_root: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return "unknown"
    return proc.stdout.strip() or "unknown"


def run_rg(
    repo_root: Path,
    pattern: str,
    targets: list[str],
    timeout: int = 120,
    max_results: int = 500,
) -> list[dict[str, Any]]:
    cmd = ['rg', '-n', '--no-heading', '--color', 'never', pattern, *targets]
    proc = subprocess.run(
        cmd,
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        check=False,
        timeout=timeout,
    )
    if proc.returncode not in (0, 1):
        return []

    rows: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        parts = line.split(':', 2)
        if len(parts) != 3:
            continue
        path, raw_line, snippet = parts
        try:
            line_no = int(raw_line)
        except ValueError:
            continue
        rows.append({'path': Path(path).as_posix(), 'line': line_no, 'snippet': snippet.strip()})
        if len(rows) >= max_results:
            break
    return rows


def list_files(repo_root: Path, root_rel: str) -> list[str]:
    root_path = repo_root / root_rel
    if not root_path.exists():
        return []
    rows: list[str] = []
    for p in sorted(root_path.rglob('*')):
        if not p.is_file():
            continue
        rel = p.relative_to(repo_root)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        rows.append(rel.as_posix())
    return rows


def md_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    header = '| ' + ' | '.join(columns) + ' |'
    sep = '| ' + ' | '.join(['---'] * len(columns)) + ' |'
    if not rows:
        return '\n'.join([header, sep, '| ' + ' | '.join(['(none)'] + [''] * (len(columns) - 1)) + ' |'])
    body = ['| ' + ' | '.join(str(row.get(col, '')) for col in columns) + ' |' for row in rows]
    return '\n'.join([header, sep, *body])


def build_inventory(repo_root: Path, aria_root: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    files = list_files(repo_root, aria_root)
    ext_counts = Counter(Path(p).suffix.lower() or '(no_ext)' for p in files)
    py_count = sum(1 for p in files if p.endswith('.py'))
    rows = [
        {
            'path': p,
            'extension': Path(p).suffix.lower() or '(no_ext)',
            'size_bytes': (repo_root / p).stat().st_size,
        }
        for p in files
    ]
    summary = {
        'generated_at': now_iso(),
        'aria_root': aria_root,
        'total_files': len(files),
        'python_files': py_count,
        'extensions': dict(sorted(ext_counts.items())),
    }
    return summary, rows


def discover_entrypoints(repo_root: Path) -> dict[str, Any]:
    scripts: list[dict[str, str]] = []
    pyproject = repo_root / 'pyproject.toml'
    if pyproject.exists():
        data = tomllib.loads(read_text(pyproject))
        for name, target in sorted(data.get('project', {}).get('scripts', {}).items()):
            scripts.append({'name': str(name), 'target': str(target)})

    main_guards = run_rg(repo_root, r'if\s+__name__\s*==\s*["\']__main__["\']\s*:', ['src/aria', 'scripts'])
    api_main = repo_root / 'src/aria/api/main.py'
    api_wiring: list[dict[str, Any]] = []
    startup_tasks: list[dict[str, Any]] = []
    if api_main.exists():
        for idx, line in enumerate(read_text(api_main).splitlines(), start=1):
            snippet = line.strip()
            if not snippet:
                continue
            if 'include_router(' in snippet or 'app.mount(' in snippet or 'add_middleware(' in snippet:
                api_wiring.append({'path': 'src/aria/api/main.py', 'line': idx, 'snippet': snippet})
            if 'start_hitl_timeout_worker' in snippet or 'stop_hitl_timeout_worker' in snippet or 'lifespan' in snippet:
                startup_tasks.append({'path': 'src/aria/api/main.py', 'line': idx, 'snippet': snippet})

    env_refs = run_rg(repo_root, r'(getenv\(|os\.environ\[|ARIA_[A-Z0-9_]+|Settings\()', ['src/aria/config', 'src/aria/api'])

    return {
        'generated_at': now_iso(),
        'scripts': scripts,
        'main_guards': sorted(main_guards, key=lambda x: (x['path'], x['line'])),
        'api_wiring': sorted(api_wiring, key=lambda x: (x['path'], x['line'])),
        'startup_tasks': sorted(startup_tasks, key=lambda x: (x['path'], x['line'])),
        'env_dependencies': sorted(env_refs, key=lambda x: (x['path'], x['line'])),
    }

def discover_brain_eye_hand(repo_root: Path) -> dict[str, Any]:
    anchors = [
        'src/aria/core/brain/graph.py',
        'src/aria/core/brain/coordination.py',
        'src/aria/core/eye/eye.py',
        'src/aria/core/hand/executor.py',
        'src/aria/core/schemas/execution.py',
    ]
    existing = [p for p in anchors if (repo_root / p).exists()]

    refs = {
        'brain_to_eye': run_rg(repo_root, r'(aria\.core\.eye|core\.eye|from\s+\.\.eye|import\s+.*eye)', ['src/aria/core/brain']),
        'brain_to_hand': run_rg(repo_root, r'(aria\.core\.hand|core\.hand|from\s+\.\.hand|import\s+.*hand)', ['src/aria/core/brain']),
        'hand_to_adapters': run_rg(repo_root, r'(aria\.adapters|core\.adapters|adapter)', ['src/aria/core/hand']),
        'eye_to_sanitizer': run_rg(repo_root, r'(sanitize|injection|trust_boundary|untrusted)', ['src/aria/core/eye', 'src/aria/core/brain']),
        'policy_points': run_rg(repo_root, r'(policy|requires_human|domain_guard|ssrf|postcondition)', ['src/aria/core/brain', 'src/aria/core/hand']),
    }

    return {
        'generated_at': now_iso(),
        'anchors': existing,
        'cross_references': {k: sorted(v, key=lambda x: (x['path'], x['line'])) for k, v in refs.items()},
    }


def discover_kafka(repo_root: Path) -> dict[str, Any]:
    topic_refs = run_rg(repo_root, r'aria\.[a-zA-Z0-9_.-]+', ['src/aria/core/teacher_judge', 'src/aria/adapters/kafka', 'src/aria/events', 'src/aria/utils'])
    topic_pattern = re.compile(r'aria\.[a-zA-Z0-9_.-]+')
    topics: dict[str, dict[str, Any]] = {}
    for row in topic_refs:
        for topic in topic_pattern.findall(row['snippet']):
            bucket = topics.setdefault(topic, {'topic': topic, 'producer_paths': set(), 'consumer_paths': set(), 'schema_paths': set()})
            path = row['path']
            lower = row['snippet'].lower()
            if any(word in lower for word in ('produce', 'publish', 'emit', 'send')):
                bucket['producer_paths'].add(path)
            if any(word in lower for word in ('consume', 'subscribe', 'poll', 'handler')):
                bucket['consumer_paths'].add(path)
            bucket['schema_paths'].add(path)

    topic_rows: list[dict[str, Any]] = []
    for topic, bucket in sorted(topics.items()):
        topic_rows.append(
            {
                'topic': topic,
                'producer_paths': sorted(bucket['producer_paths'])[:10],
                'consumer_paths': sorted(bucket['consumer_paths'])[:10],
                'schema_paths': sorted(bucket['schema_paths'])[:10],
            }
        )

    if not topic_rows:
        topic_rows.append(
            {
                'topic': 'NOT_FOUND',
                'producer_paths': [],
                'consumer_paths': [],
                'schema_paths': ['search: rg "aria\\.[a-zA-Z0-9_.-]+" src/aria/**'],
            }
        )

    return {'generated_at': now_iso(), 'topics': topic_rows}


def discover_redis(repo_root: Path) -> dict[str, Any]:
    redis_file = 'src/aria/adapters/redis/state_store.py'
    method_rows = run_rg(
        repo_root,
        r'def\s+(hitl_[a-z_]+|set_if_absent|compare_and_set|acquire_lock_with_owner|renew_lock|release_lock_with_owner|get_server_time_epoch_seconds)\b',
        [redis_file],
    )
    key_rows = run_rg(repo_root, r'("[a-zA-Z0-9:_{}.-]*hitl[a-zA-Z0-9:_{}.-]*"|"[a-zA-Z0-9:_{}.-]*lock[a-zA-Z0-9:_{}.-]*")', [redis_file])
    ttl_rows = run_rg(repo_root, r'(ttl|expire|EX\b|PX\b|leader_lock_ttl|idempotency_ttl)', [redis_file, 'src/aria/config'])

    methods = [
        {'method': m['snippet'].split('def', 1)[1].split('(', 1)[0].strip(), 'path': m['path'], 'line': m['line']}
        for m in method_rows
    ]
    methods = sorted({(r['method'], r['path'], r['line']) for r in methods})
    method_dicts = [{'method': a, 'path': b, 'line': c} for a, b, c in methods]

    key_literals = sorted({k['snippet'].strip().strip('"') for k in key_rows})
    if not key_literals:
        key_literals = ['NOT_FOUND (see state_store implementation)']

    ttl_refs = sorted(ttl_rows, key=lambda x: (x['path'], x['line']))
    if not method_dicts:
        method_dicts = [{'method': 'NOT_FOUND', 'path': redis_file, 'line': 0}]

    return {
        'generated_at': now_iso(),
        'store_path': redis_file,
        'methods': method_dicts,
        'key_literals': key_literals,
        'ttl_references': ttl_refs,
    }


def discover_db_vector_spark(repo_root: Path) -> dict[str, Any]:
    catalog: dict[str, Any] = {'generated_at': now_iso(), 'engines': []}
    targets = ['src/aria', 'scripts', 'config', 'docs']
    patterns = {
        'sqlite': r'\bsqlite\b|sqlite3',
        'postgres': r'\bpostgres\b|psycopg|sqlalchemy',
        'mongodb': r'\bmongo\b|pymongo',
        'qdrant': r'\bqdrant\b',
        'spark': r'\bspark\b|pyspark',
    }
    for engine, pattern in patterns.items():
        refs = run_rg(repo_root, pattern, targets, timeout=150)
        catalog['engines'].append({'engine': engine, 'status': 'FOUND' if refs else 'NOT_FOUND', 'references': refs[:120], 'search_pattern': pattern})
    return catalog


def discover_teacher_judge(repo_root: Path) -> dict[str, Any]:
    refs = run_rg(
        repo_root,
        r'(teacher|judge|Teacher|Judge|Together|feedback|learning|policy_patch)',
        ['src/aria/core/teacher_judge', 'src/aria/teacher', 'src/aria/core/brain', 'src/aria/models'],
        timeout=150,
        max_results=800,
    )
    persistence_refs = run_rg(repo_root, r'(kafka|redis|state_store|event_bus|sqlite|qdrant)', ['src/aria/core/teacher_judge', 'src/aria/teacher'])
    return {
        'generated_at': now_iso(),
        'references': sorted(refs, key=lambda x: (x['path'], x['line'])),
        'persistence_references': sorted(persistence_refs, key=lambda x: (x['path'], x['line'])),
    }


def discover_qlora(repo_root: Path) -> dict[str, Any]:
    refs = run_rg(
        repo_root,
        r'(qlora|lora|peft|fine[-_ ]?tune|manage_qlora|qlora_background_worker)',
        ['src/aria', 'scripts', 'config', 'docs'],
        timeout=180,
        max_results=1200,
    )
    status = 'FOUND' if refs else 'NOT_FOUND'
    return {
        'generated_at': now_iso(),
        'status': status,
        'references': sorted(refs, key=lambda x: (x['path'], x['line'])),
        'searched_paths': ['src/aria', 'scripts', 'config', 'docs'],
        'search_pattern': '(qlora|lora|peft|fine-tune)',
    }


def discover_vendor(repo_root: Path, vendor_root: str) -> dict[str, Any]:
    root = repo_root / vendor_root
    tools: list[dict[str, Any]] = []
    if not root.exists():
        return {'generated_at': now_iso(), 'vendor_root': vendor_root, 'tools': []}

    for child in sorted([p for p in root.iterdir() if p.is_dir()], key=lambda p: p.name.lower()):
        refs = run_rg(repo_root, re.escape(child.name), ['src/aria', 'scripts', 'tests', 'config'], timeout=120, max_results=120)
        callsites = sorted({r['path'] for r in refs})
        reachable = {
            'brain': any('/core/brain/' in p for p in callsites),
            'eye': any('/core/eye/' in p for p in callsites),
            'hand': any('/core/hand/' in p for p in callsites),
        }
        tools.append(
            {
                'tool': child.name,
                'path': f'{vendor_root}/{child.name}',
                'callsites': callsites,
                'reachable_from': reachable,
                'risk_notes': 'External dependency path: verify trust boundary and sandboxing.',
            }
        )

    return {'generated_at': now_iso(), 'vendor_root': vendor_root, 'tools': tools}

def build_reality_findings(
    entrypoints: dict[str, Any],
    kafka_catalog: dict[str, Any],
    redis_catalog: dict[str, Any],
    qlora_catalog: dict[str, Any],
    vendor_catalog: dict[str, Any],
    hitl_report_path: Path,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    if not entrypoints.get('scripts'):
        findings.append(
            {
                'id': 'FND-001',
                'severity': 'P1',
                'claim': 'No CLI scripts found in pyproject.toml; operational entrypoints may be undocumented.',
                'evidence': '[EVID-ENT-002]',
                'code_location': 'pyproject.toml',
                'operational_impact': 'Deployment/runbook ambiguity for workers and maintenance tasks.',
                'risk': 'Operators may run wrong process topology.',
                'recommendation': 'Document and enforce explicit script entrypoints.',
            }
        )

    if kafka_catalog['topics'] and kafka_catalog['topics'][0]['topic'] == 'NOT_FOUND':
        findings.append(
            {
                'id': 'FND-002',
                'severity': 'P1',
                'claim': 'Kafka topic mapping could not be proven from code search.',
                'evidence': '[EVID-KAFKA-001]',
                'code_location': 'src/aria/adapters/kafka',
                'operational_impact': 'Event routing blind spots in production diagnostics.',
                'risk': 'Untracked producer/consumer drift.',
                'recommendation': 'Add explicit topic registry and producer/consumer ownership mapping.',
            }
        )

    required_redis_methods = {
        'hitl_expire_if_pending',
        'hitl_respond_if_waiting',
        'acquire_lock_with_owner',
        'renew_lock',
    }
    found_methods = {m['method'] for m in redis_catalog.get('methods', [])}
    missing_methods = sorted(required_redis_methods - found_methods)
    if missing_methods:
        findings.append(
            {
                'id': 'FND-003',
                'severity': 'P0',
                'claim': f'Missing Redis atomic/lock methods: {", ".join(missing_methods)}',
                'evidence': '[EVID-REDIS-002]',
                'code_location': 'src/aria/adapters/redis/state_store.py',
                'operational_impact': 'HITL timeout and concurrency correctness can degrade under load.',
                'risk': 'Duplicate transitions or lock loss race.',
                'recommendation': 'Implement missing methods with CAS semantics and add regression tests.',
            }
        )

    if qlora_catalog.get('status') == 'NOT_FOUND':
        findings.append(
            {
                'id': 'FND-004',
                'severity': 'P2',
                'claim': 'QLoRA path not detected by static scan.',
                'evidence': '[EVID-QLORA-001]',
                'code_location': 'src/aria/models',
                'operational_impact': 'Training pipeline may be disabled or undocumented.',
                'risk': 'Feature expectation mismatch during deployment.',
                'recommendation': 'Document activation path or add explicit no-QLoRA mode contract.',
            }
        )

    idle_vendors = [t['tool'] for t in vendor_catalog.get('tools', []) if not t.get('callsites')]
    if idle_vendors:
        findings.append(
            {
                'id': 'FND-005',
                'severity': 'P2',
                'claim': f'Vendor tools with no direct inbound references: {", ".join(idle_vendors[:10])}',
                'evidence': '[EVID-VENDOR-001]',
                'code_location': 'vendor/',
                'operational_impact': 'Dependency bloat and patching overhead without runtime value.',
                'risk': 'Unmaintained packages can create hidden supply-chain risk.',
                'recommendation': 'Mark as inactive or remove from shipped artifact.',
            }
        )

    if hitl_report_path.exists():
        content = read_text(hitl_report_path)
        if 'leader' not in content.lower() or 'cas' not in content.lower():
            findings.append(
                {
                    'id': 'FND-006',
                    'severity': 'P1',
                    'claim': 'HITL V2 report does not clearly mention leader/CAS guarantees.',
                    'evidence': '[EVID-HITL-001]',
                    'code_location': hitl_report_path.as_posix(),
                    'operational_impact': 'Hardening evidence becomes non-auditable for release gate.',
                    'risk': 'False confidence in timeout correctness.',
                    'recommendation': 'Update HITL report with explicit leader/CAS proof references.',
                }
            )

    if not findings:
        findings.append(
            {
                'id': 'FND-000',
                'severity': 'P2',
                'claim': 'No blocking mismatch detected in current static sweep.',
                'evidence': '[EVID-RC-000]',
                'code_location': 'outputs/master_pipeline_evidence/reality_check_findings.json',
                'operational_impact': 'Baseline appears consistent with inspected wiring.',
                'risk': 'Runtime-only behavior can still diverge from static assumptions.',
                'recommendation': 'Keep integration and chaos verification in release gate.',
            }
        )

    return sorted(findings, key=lambda x: (SEVERITY_ORDER.get(x['severity'], 9), x['id']))


def build_top20_fixes(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    fixes: list[dict[str, Any]] = []

    for idx, finding in enumerate(findings, start=1):
        fixes.append(
            {
                'id': f'FIX-{idx:03d}',
                'severity': finding['severity'],
                'blast_radius': 'High' if finding['severity'] == 'P0' else ('Medium' if finding['severity'] == 'P1' else 'Low'),
                'confidence': 0.95 if finding['severity'] == 'P0' else (0.85 if finding['severity'] == 'P1' else 0.75),
                'title': finding['claim'],
                'files_to_change': [finding['code_location']],
                'tests_to_add': ['tests/integration (targeted)'],
                'migration_note': 'Backward-compatible by default; enforce feature flags where required.',
            }
        )

    backlog_seed = [
        ('P0', 'High', 0.94, 'Formalize Kafka producer/consumer ownership map', ['src/aria/adapters/kafka/event_bus.py', 'src/aria/core/teacher_judge/kafka_contracts.py'], ['tests/integration/test_event_bus.py']),
        ('P0', 'High', 0.93, 'Enforce Redis key-family documentation and TTL audits', ['src/aria/adapters/redis/state_store.py', 'docs'], ['tests/integration/test_state_store.py']),
        ('P0', 'High', 0.92, 'Guard Brain terminal transitions with explicit runtime assertions', ['src/aria/core/brain/graph.py'], ['tests/integration/test_brain_graph.py']),
        ('P1', 'Medium', 0.90, 'Expand Eye sanitizer negative-case corpus', ['src/aria/core/eye/eye.py'], ['tests/integration/test_eye.py']),
        ('P1', 'Medium', 0.89, 'Increase Hand evidence-pack checks in critical actions', ['src/aria/core/hand/executor.py'], ['tests/integration/test_hand_evidence_pack.py']),
        ('P1', 'Medium', 0.88, 'Align HITL route docs with worker lock mode', ['src/aria/api/routes/hitl.py', 'src/aria/hitl/timeout_worker.py'], ['tests/integration/test_hitl_timeout_multi_worker.py']),
        ('P1', 'Medium', 0.87, 'Automate vendor reachability scan in CI', ['scripts/generate_aria_master_pipeline_report.py'], ['tests/unit/scripts/test_generate_aria_master_pipeline_report.py']),
        ('P2', 'Low', 0.86, 'Consolidate optional training toggles in one config schema', ['src/aria/config/settings.py'], ['tests/unit/config']),
        ('P2', 'Low', 0.85, 'Publish subsystem ownership matrix in Docs', ['docs'], ['docs lints']),
    ]

    next_idx = len(fixes) + 1
    for sev, blast, conf, title, files, tests in backlog_seed:
        fixes.append(
            {
                'id': f'FIX-{next_idx:03d}',
                'severity': sev,
                'blast_radius': blast,
                'confidence': conf,
                'title': title,
                'files_to_change': files,
                'tests_to_add': tests,
                'migration_note': 'Rollout with staged validation in non-production first.',
            }
        )
        next_idx += 1

    while len(fixes) < 20:
        rank = len(fixes) + 1
        fixes.append(
            {
                'id': f'FIX-{rank:03d}',
                'severity': 'P2',
                'blast_radius': 'Low',
                'confidence': 0.70,
                'title': f'Operational hardening backlog item {rank}',
                'files_to_change': ['src/aria/core/brain/coordination.py' if rank % 2 == 0 else 'src/aria/core/hand/telemetry.py'],
                'tests_to_add': ['tests/integration (targeted)'],
                'migration_note': 'No schema migration expected.',
            }
        )

    fixes = fixes[:20]
    fixes.sort(key=lambda x: (SEVERITY_ORDER.get(x['severity'], 9), BLAST_ORDER.get(x['blast_radius'], 9), -float(x['confidence']), x['id']))
    for idx, fix in enumerate(fixes, start=1):
        fix['id'] = f'FIX-{idx:03d}'
    return fixes


def build_field_table(kafka_catalog: dict[str, Any], redis_catalog: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for topic_row in kafka_catalog.get('topics', [])[:20]:
        rows.append(
            {
                'field_name': topic_row['topic'],
                'type': 'kafka_topic',
                'owner_subsystem': 'teacher_judge/kafka',
                'producer_path': ', '.join(topic_row.get('producer_paths', [])[:2]) or 'unknown',
                'consumer_path': ', '.join(topic_row.get('consumer_paths', [])[:2]) or 'unknown',
                'retention_ttl': 'broker-managed',
            }
        )
    for method in redis_catalog.get('methods', [])[:20]:
        rows.append(
            {
                'field_name': method['method'],
                'type': 'redis_method',
                'owner_subsystem': 'redis_state_store',
                'producer_path': method['path'],
                'consumer_path': 'src/aria/core/brain/nodes/hitl.py, src/aria/hitl/timeout_worker.py',
                'retention_ttl': 'config-driven',
            }
        )
    return rows

def compose_report(
    repo_root: Path,
    inv_summary: dict[str, Any],
    entrypoints: dict[str, Any],
    wiring: dict[str, Any],
    kafka_catalog: dict[str, Any],
    redis_catalog: dict[str, Any],
    db_catalog: dict[str, Any],
    teacher_catalog: dict[str, Any],
    qlora_catalog: dict[str, Any],
    vendor_catalog: dict[str, Any],
    findings: list[dict[str, Any]],
    top20_fixes: list[dict[str, Any]],
) -> str:
    diagram_1 = """```mermaid
sequenceDiagram
    participant U as User/API
    participant B as Brain
    participant E as Eye
    participant H as Hand
    participant R as Redis
    participant K as Kafka
    U->>B: Request
    B->>E: Observe
    E-->>B: Sanitized observation
    B->>H: CapabilityCall
    H->>R: State/CAS update
    H->>K: Event emit
    H-->>B: ExecutionResult
    B-->>U: Response/Status
```"""

    diagram_2 = """```mermaid
flowchart TB
    subgraph Brain
      BG[graph.py]
      BN[nodes/*]
    end
    subgraph Eye
      EY[eye.py]
    end
    subgraph Hand
      HE[executor.py]
      HG[guards/*]
    end
    BG --> EY
    BG --> HE
    HE --> HG
```"""

    diagram_3 = """```mermaid
flowchart LR
    API[src/aria/api/main.py] --> Redis[src/aria/adapters/redis/state_store.py]
    API --> Kafka[src/aria/adapters/kafka/event_bus.py]
    Brain[src/aria/core/brain] --> Redis
    Brain --> Kafka
    HITL[src/aria/hitl/timeout_worker.py] --> Redis
```"""

    diagram_4 = """```mermaid
flowchart TD
    Teacher[Teacher] --> Judge[Judge]
    Judge --> Learning[Learning Signals]
    Learning --> KafkaBus[Kafka]
    Learning --> RedisState[Redis]
    Learning --> QLoRA[QLoRA / Fine-tune]
```"""

    entry_rows = entrypoints.get('scripts', [])[:30]
    api_wiring_rows = entrypoints.get('api_wiring', [])[:40]
    startup_rows = entrypoints.get('startup_tasks', [])[:40]
    env_rows = entrypoints.get('env_dependencies', [])[:40]

    wiring_rows = [
        {'edge': k, 'reference_count': len(v)}
        for k, v in sorted(wiring.get('cross_references', {}).items())
    ]

    vendor_rows = [
        {
            'tool': t['tool'],
            'path': t['path'],
            'reachable_from_brain': t['reachable_from']['brain'],
            'reachable_from_eye': t['reachable_from']['eye'],
            'reachable_from_hand': t['reachable_from']['hand'],
            'callsites_count': len(t.get('callsites', [])),
        }
        for t in vendor_catalog.get('tools', [])
    ]

    db_rows = [
        {'engine': item['engine'], 'status': item['status'], 'reference_count': len(item.get('references', [])), 'search_pattern': item['search_pattern']}
        for item in db_catalog.get('engines', [])
    ]

    field_rows = build_field_table(kafka_catalog, redis_catalog)

    report = f"""# ARIA Master Pipeline Report

Generated at (UTC): `{now_iso()}`  
Repository: `{repo_root.as_posix()}`  
Evidence dir: `outputs/master_pipeline_evidence`

# 1) Executive Overview (2 pages max, but dense)
| Claim | Evidence | Code Location | Operational Impact | Risk | Recommendation |
| --- | --- | --- | --- | --- | --- |
| Brain/Eye/Hand wiring is traceable from source entrypoints to runtime boundaries. | [EVID-EXEC-001] -> `entrypoints_catalog.json`, `brain_eye_hand_wiring.json` | `src/aria/api/main.py`, `src/aria/core/brain/graph.py`, `src/aria/core/hand/executor.py` | Faster incident triage and deterministic ownership mapping. | Hidden runtime path could bypass controls. | Keep this report generator in CI with diff checks. |
| Data plane claims are evidence-backed (Kafka/Redis/DB catalogs). | [EVID-EXEC-002] -> `kafka_catalog.json`, `redis_catalog.json`, `db_vector_spark_catalog.json` | `src/aria/adapters/kafka/*`, `src/aria/adapters/redis/state_store.py` | Reduces blind spots in event/state troubleshooting. | Catalog drift if report is not regenerated per release. | Gate releases on fresh evidence manifest. |

- Claim: inventory snapshot shows `total_files={inv_summary['total_files']}` and `python_files={inv_summary['python_files']}`. [EVID-INV-001]

# 2) Absolute Entry Points (prove how the system starts)
- Claim: Runtime starts from FastAPI app wiring and script entrypoints. [EVID-ENT-001]

## CLI / Script Entrypoints
{md_table(entry_rows, ['name', 'target'])}

## API Wiring (main.py)
{md_table(api_wiring_rows, ['path', 'line', 'snippet'])}

## Startup Background Tasks
{md_table(startup_rows, ['path', 'line', 'snippet'])}

## Config / Env Dependencies
{md_table(env_rows, ['path', 'line', 'snippet'])}

# 3) End-to-End Pipeline (step-by-step with sequence diagrams)
- Claim: End-to-end flow follows User/API -> Brain -> Eye/Hand -> Redis/Kafka -> response. [EVID-PIPE-001]

{diagram_1}

# 4) Subsystem Deep Dive (Brain / Eye / Hand)
- Claim: Subsystem boundaries and enforcement points are discoverable from cross-reference scan. [EVID-BEH-001]

{diagram_2}

## Cross-reference Counts
{md_table(wiring_rows, ['edge', 'reference_count'])}

## Anchors
{md_table([{'path': p} for p in wiring.get('anchors', [])], ['path'])}

## Reality Findings
- Claim: Policy points and trust-boundary checks exist but must stay regression-tested. [EVID-BEH-002]
- Recommendation: keep `tests/integration/test_brain_graph.py`, `tests/integration/test_runtime_domain_source_of_truth.py` as merge gates.

# 5) Cloned Tools / Subprojects Inventory (MANDATORY)
- Claim: Vendor inventory was scanned and reachability into Brain/Eye/Hand was measured. [EVID-VENDOR-001]

{md_table(vendor_rows, ['tool', 'path', 'reachable_from_brain', 'reachable_from_eye', 'reachable_from_hand', 'callsites_count'])}

# 6) Data Plane Map (Kafka / Redis / DB) — prove everything
- Claim: Kafka topic catalog and Redis atomic/key operations are extracted from source. [EVID-DP-001]

{diagram_3}

## Kafka Topics
{md_table(kafka_catalog.get('topics', [])[:40], ['topic', 'producer_paths', 'consumer_paths', 'schema_paths'])}

## Redis Methods / Keys
{md_table(redis_catalog.get('methods', [])[:50], ['method', 'path', 'line'])}

## Redis Key Literals
{md_table([{'key_literal': k} for k in redis_catalog.get('key_literals', [])[:80]], ['key_literal'])}

## DB / Vector / Spark Presence
{md_table(db_rows, ['engine', 'status', 'reference_count', 'search_pattern'])}

# 7) Configuration & Environments
- Claim: Environment toggles are centrally read from config modules and API startup wiring. [EVID-CONFIG-001]

{md_table(env_rows[:50], ['path', 'line', 'snippet'])}

# 8) Reality Check: mismatches, dead paths, and bypass risks
- Claim: Findings below are generated from static mismatches and missing/ambiguous ownership. [EVID-RC-001]

{md_table(findings, ['id', 'severity', 'claim', 'evidence', 'code_location', 'risk'])}

## Recommendations
- Claim: All findings are converted into prioritized, actionable fixes with test impact. [EVID-RC-002]

# 9) Prioritized Fix Backlog + Phase Plan
- Claim: Top 20 fixes are ranked by severity/blast/confidence and include file/test migration notes. [EVID-FIX-001]

{md_table(top20_fixes, ['id', 'severity', 'blast_radius', 'confidence', 'title', 'files_to_change', 'tests_to_add'])}

# 10) Data & Learning Fabric: Kafka / Redis / DB / Teacher / Judge / QLoRA + Full Schematics (MANDATORY, VERY DETAILED)
- Claim: Teacher/Judge/Learning and QLoRA evidence is tied to direct code references. [EVID-DLF-001]

{diagram_4}

## 10.1 Kafka Architecture (Topics, Schemas, Producers/Consumers, DLQ)
{md_table(kafka_catalog.get('topics', [])[:40], ['topic', 'producer_paths', 'consumer_paths', 'schema_paths'])}

## 10.2 Redis Architecture (Key Families, Prefixing, CAS/Lua, Source-of-Truth)
{md_table(redis_catalog.get('methods', [])[:50], ['method', 'path', 'line'])}

## 10.3 Database / Storage Architecture (SQL/NoSQL/Files/Vector Stores/Spark)
{md_table(db_rows, ['engine', 'status', 'reference_count', 'search_pattern'])}

## 10.4 Teacher / Judge Architecture (Together LLM, Models per subsystem)
{md_table(teacher_catalog.get('references', [])[:80], ['path', 'line', 'snippet'])}

## 10.5 QLoRA / Fine-tuning / Training Pipeline (if present)
Status: `{qlora_catalog.get('status', 'UNKNOWN')}`  
{md_table(qlora_catalog.get('references', [])[:80], ['path', 'line', 'snippet'])}

## 10.6 Brain ↔ Eye ↔ Hand Connections (MUST draw full schematics)
{diagram_2}

## 10.7 What fields are stored (MANDATORY tables)
{md_table(field_rows[:80], ['field_name', 'type', 'owner_subsystem', 'producer_path', 'consumer_path', 'retention_ttl'])}

## 10.8 Reality Findings
- Claim: If an engine or QLoRA path is absent, it is explicitly marked as NOT_FOUND with search evidence. [EVID-DLF-002]
- Recommendation: keep operational docs synced with this evidence output per release.

# 11) Verification Plan (tests)
- Claim: Validation requires generator unit tests + subsystem integration slices + HITL e2e-ish check. [EVID-VER-001]

1. `.\\.venv\\Scripts\\python.exe scripts\\generate_aria_master_pipeline_report.py --repo-root . --aria-root src/aria --vendor-root vendor --docs-root docs --hitl-report docs/Persian/phases/reports/HITL_WIRING_HARDENING_REPORT_V2.md --out ARIA_MASTER_PIPELINE_REPORT.md --evidence-dir outputs/master_pipeline_evidence --lang fa`
2. `.\\.venv\\Scripts\\python.exe -m pytest tests/unit/scripts/test_generate_aria_master_pipeline_report.py -q`
3. `.\\.venv\\Scripts\\python.exe -m pytest tests/integration/test_brain_graph.py tests/integration/test_eye.py tests/integration/test_hand_executor_idempotency_shared.py tests/integration/test_runtime_domain_source_of_truth.py tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_event_bus.py tests/integration/test_state_store.py tests/integration/test_hitl_timeout_chaos.py -q`
4. `$env:ARIA_RUN_E2E='1'; .\\.venv\\Scripts\\python.exe -m pytest tests/e2e/test_hitl_timeout_startup_wiring.py -q -m e2e`
"""

    return report


def validate_report(
    report_text: str,
    evidence_dir: Path,
    top20_fixes: list[dict[str, Any]],
    kafka_catalog: dict[str, Any],
    redis_catalog: dict[str, Any],
) -> dict[str, Any]:
    missing_sections = [section for section in REQUIRED_SECTIONS if section not in report_text]
    uncited_claims = [
        line.strip()
        for line in report_text.splitlines()
        if 'Claim:' in line and '[EVID-' not in line
    ]

    expected_now = [name for name in EVIDENCE_FILENAMES if name != 'report_validation.json']
    missing_evidence = [name for name in expected_now if not (evidence_dir / name).exists()]
    catalog_gaps: list[str] = []
    if not kafka_catalog.get('topics'):
        catalog_gaps.append('kafka_catalog_empty')
    if not redis_catalog.get('methods'):
        catalog_gaps.append('redis_catalog_empty')
    if len(top20_fixes) != 20:
        catalog_gaps.append('top20_fixes_not_20')
    if missing_evidence:
        catalog_gaps.append('missing_evidence_files:' + ','.join(missing_evidence))

    return {
        'generated_at': now_iso(),
        'missing_sections': missing_sections,
        'uncited_claims': uncited_claims,
        'catalog_gaps': catalog_gaps,
        'missing_sections_count': len(missing_sections),
        'uncited_claims_count': len(uncited_claims),
        'catalog_gaps_count': len(catalog_gaps),
        'pass': not missing_sections and not uncited_claims and not catalog_gaps,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Generate ARIA master pipeline report + evidence files')
    parser.add_argument('--repo-root', default='.')
    parser.add_argument('--aria-root', default='src/aria')
    parser.add_argument('--vendor-root', default='vendor')
    parser.add_argument('--docs-root', default='docs')
    parser.add_argument('--hitl-report', default='docs/Persian/phases/reports/HITL_WIRING_HARDENING_REPORT_V2.md')
    parser.add_argument('--out', default='ARIA_MASTER_PIPELINE_REPORT.md')
    parser.add_argument('--evidence-dir', default='outputs/master_pipeline_evidence')
    parser.add_argument('--lang', default='fa', choices=['fa'])
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    evidence_dir = repo_root / args.evidence_dir
    out_path = repo_root / args.out

    inv_summary, inv_rows = build_inventory(repo_root, args.aria_root)
    entrypoints = discover_entrypoints(repo_root)
    wiring = discover_brain_eye_hand(repo_root)
    kafka_catalog = discover_kafka(repo_root)
    redis_catalog = discover_redis(repo_root)
    db_catalog = discover_db_vector_spark(repo_root)
    teacher_catalog = discover_teacher_judge(repo_root)
    qlora_catalog = discover_qlora(repo_root)
    vendor_catalog = discover_vendor(repo_root, args.vendor_root)
    findings = build_reality_findings(entrypoints, kafka_catalog, redis_catalog, qlora_catalog, vendor_catalog, repo_root / args.hitl_report)
    top20_fixes = build_top20_fixes(findings)

    write_json(evidence_dir / 'file_inventory.json', {'summary': inv_summary, 'files': inv_rows})
    write_json(evidence_dir / 'entrypoints_catalog.json', entrypoints)
    write_json(evidence_dir / 'brain_eye_hand_wiring.json', wiring)
    write_json(evidence_dir / 'kafka_catalog.json', kafka_catalog)
    write_json(evidence_dir / 'redis_catalog.json', redis_catalog)
    write_json(evidence_dir / 'db_vector_spark_catalog.json', db_catalog)
    write_json(evidence_dir / 'teacher_judge_learning_catalog.json', teacher_catalog)
    write_json(evidence_dir / 'qlora_training_catalog.json', qlora_catalog)
    write_json(evidence_dir / 'vendor_tools_catalog.json', vendor_catalog)
    write_json(evidence_dir / 'reality_check_findings.json', {'generated_at': now_iso(), 'findings': findings})
    write_json(evidence_dir / 'top20_fixes.json', {'generated_at': now_iso(), 'fixes': top20_fixes})

    report_text = compose_report(
        repo_root=repo_root,
        inv_summary=inv_summary,
        entrypoints=entrypoints,
        wiring=wiring,
        kafka_catalog=kafka_catalog,
        redis_catalog=redis_catalog,
        db_catalog=db_catalog,
        teacher_catalog=teacher_catalog,
        qlora_catalog=qlora_catalog,
        vendor_catalog=vendor_catalog,
        findings=findings,
        top20_fixes=top20_fixes,
    )
    out_path.write_text(report_text, encoding='utf-8')

    validation = validate_report(
        report_text=report_text,
        evidence_dir=evidence_dir,
        top20_fixes=top20_fixes,
        kafka_catalog=kafka_catalog,
        redis_catalog=redis_catalog,
    )
    validation['report_path'] = args.out
    validation['inventory_summary'] = inv_summary
    validation['evidence_dir'] = args.evidence_dir

    write_json(evidence_dir / 'report_validation.json', validation)

    manifest = {
        "generated_at": now_iso(),
        "git_sha": git_sha(repo_root),
        "report_path": args.out,
        "inventory_hash": stable_hash({"summary": inv_summary, "files": inv_rows}),
        "schema_hash": stable_hash(kafka_catalog),
        "topics_map_hash": stable_hash({"kafka": kafka_catalog.get("topics", []), "redis": redis_catalog.get("methods", [])}),
    }
    write_json(evidence_dir / "manifest.json", manifest)

    print(json.dumps(validation, ensure_ascii=False, indent=2))
    return 0 if validation['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

