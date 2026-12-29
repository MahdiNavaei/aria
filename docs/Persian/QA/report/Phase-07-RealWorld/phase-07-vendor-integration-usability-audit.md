# Phase 07 Vendor Integration Usability Audit

```json
{
  "timestamp": "2026-02-25T23:38:36.038400+00:00",
  "vendor_dir": "D:\\Projects\\WorkFinder\\vendor",
  "vendor_count": 21,
  "inventory_sample": [
    "vendor\\agentql",
    "vendor\\aihawk",
    "vendor\\browser-use",
    "vendor\\browser-use-web-ui",
    "vendor\\browser_use",
    "vendor\\crawl4ai",
    "vendor\\mcp-playwright",
    "vendor\\notte",
    "vendor\\open-operator-evals",
    "vendor\\openadapt",
    "vendor\\playwright-mcp",
    "vendor\\promptfoo",
    "vendor\\python-sdk",
    "vendor\\pywinauto",
    "vendor\\rpaframework",
    "vendor\\servers",
    "vendor\\skyvern",
    "vendor\\UI-TARS",
    "vendor\\UI-TARS-desktop",
    "vendor\\WinAppDriver",
    "vendor\\Windows-MCP"
  ],
  "submodule_cmd": {
    "args": [
      "git",
      "submodule",
      "status"
    ],
    "returncode": 128,
    "stdout": "fatal: no submodule mapping found in .gitmodules for path 'vendor/UI-TARS'\n"
  },
  "matrix": [
    {
      "vendor": "vendor\\mcp-playwright",
      "kind": "node",
      "present": true,
      "expected_path_match": true,
      "git_submodule_state": "",
      "used_by_phase7": true,
      "blocking_if_broken": true,
      "importable": true,
      "runtime_smoke": "package_json_present",
      "verdict": "PASS"
    },
    {
      "vendor": "vendor\\playwright-mcp",
      "kind": "node",
      "present": true,
      "expected_path_match": true,
      "git_submodule_state": "",
      "used_by_phase7": false,
      "blocking_if_broken": false,
      "importable": true,
      "runtime_smoke": "package_json_present",
      "verdict": "PASS"
    },
    {
      "vendor": "vendor\\aihawk",
      "kind": "python",
      "present": true,
      "expected_path_match": true,
      "git_submodule_state": "",
      "used_by_phase7": false,
      "blocking_if_broken": false,
      "importable": true,
      "runtime_smoke": "importlib.find_spec",
      "verdict": "PASS"
    },
    {
      "vendor": "vendor\\servers",
      "kind": "mixed",
      "present": true,
      "expected_path_match": true,
      "git_submodule_state": "",
      "used_by_phase7": false,
      "blocking_if_broken": false,
      "importable": true,
      "runtime_smoke": "package_json_present",
      "verdict": "PASS"
    }
  ]
}
```
