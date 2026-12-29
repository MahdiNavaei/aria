# Phase 07 Teacher & Error-Handling Audit

- Runtime scenarios: `TRACE_GAP` for teacher-agent transcript persistence.
- Synthetic mini-pipeline audit artifact: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/teacher_mini_pipeline_result.json`
- Teacher turn audit JSONL: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/teacher_turn_audit.jsonl`

```json
{
  "timestamp": "2026-02-25T23:38:33.345507+00:00",
  "adapter_mode": {
    "teacher_real_connector_optin": "stub_default_unless_env_override"
  },
  "mini_pipeline_result": {
    "trigger_name": "HIGH_IMPACT",
    "teacher_request": {
      "schema_version": "1.0",
      "event_id": "47b33784-a272-4376-aa16-5062323f6f58",
      "timestamp": "2026-02-25T23:38:33.342578Z",
      "trace_id": "phase7-trace-e0835c",
      "run_id": "phase7-tj-72f62376",
      "step_id": "phase7-step",
      "agent_id": "brain",
      "user_id_hash": "phase7-user",
      "tenant_id": "default",
      "trace_context": {
        "traceparent": "00-407990709d07ad5199f29c9d83300323-dcb8a77a2f2da310-01"
      },
      "operation_id": "op_b093fc9d0747317cfddb040d",
      "action_id": "act_dcb8a77a2f2da310",
      "idempotency_key": "idmp_3e717ba22e7595ddbebf189c5f88673f",
      "trigger": "HIGH_IMPACT",
      "severity": "HIGH",
      "task_summary": "Phase7 synthetic teacher/judge audit for real-world web automation failure handling",
      "current_plan": "Inspect failure evidence, propose safe patch, require judge gate",
      "tool_context": {
        "available_tools": [
          "web.navigate",
          "web.submit",
          "fs.write"
        ],
        "permissions": {
          "mode": "safe",
          "high_impact_requires_confirm": true
        },
        "mcp_list": [
          "browser",
          "filesystem"
        ],
        "trust_scores": {
          "browser:web.submit": "low"
        }
      },
      "recent_steps_digest": [
        {
          "step_id": "step_1",
          "summary": "No summary provided.",
          "status": "info"
        },
        {
          "step_id": "step_2",
          "summary": "No summary provided.",
          "status": "info"
        },
        {
          "step_id": "placeholder_3",
          "summary": "No additional step context.",
          "status": "info"
        },
        {
          "step_id": "placeholder_4",
          "summary": "No additional step context.",
          "status": "info"
        },
        {
          "step_id": "placeholder_5",
          "summary": "No additional step context.",
          "status": "info"
        }
      ],
      "constraints": {
        "max_steps": 10,
        "max_time_seconds": 180,
        "allowed_domains": [
          "example.com"
        ],
        "confirmation_mode": "explicit",
        "budget": {
          "max_teacher_calls": 2,
          "max_judge_calls": 1
        }
      },
      "expected_output_format": "TeacherCritiqueMessage:v1"
    },
    "teacher_critique": {
      "schema_version": "1.0",
      "event_id": "3a6de0f1-152a-4f15-8701-d2837c824c77",
      "timestamp": "2026-02-25T23:38:33.343001Z",
      "trace_id": "phase7-trace-e0835c",
      "run_id": "phase7-tj-72f62376",
      "step_id": "phase7-step",
      "agent_id": "brain",
      "user_id_hash": "phase7-user",
      "tenant_id": "default",
      "trace_context": {
        "traceparent": "00-407990709d07ad5199f29c9d83300323-00fc8c563d0c36d9-01"
      },
      "operation_id": "op_b093fc9d0747317cfddb040d",
      "action_id": "act_00fc8c563d0c36d9",
      "idempotency_key": "idmp_b9f45fc591f63069f4bb68988e9a301c",
      "verdict": "incorrect",
      "error_type": "tool-use",
      "evidence_refs": [
        "step:phase7-step"
      ],
      "counterfactual_plan": "Ask confirmation before high-impact action.",
      "policy_rule_candidate": {
        "rule_id": "rule_b301a637",
        "trigger_pattern": "HIGH_IMPACT",
        "action_block_or_require_confirm": "require_confirm",
        "rationale": "High impact requires explicit confirmation.",
        "version": 1
      },
      "memory_note_candidate": {
        "situation_summary": "High-impact trigger on ambiguous context.",
        "what_went_wrong": "Action could proceed without user approval.",
        "what_to_do_next_time": "Request confirmation before execution.",
        "retrieval_tags": [
          "high_impact",
          "confirmation"
        ]
      },
      "risk_assessment": {
        "risk": "high"
      },
      "confidence": 0.92,
      "cost_estimate": {
        "tokens": 200
      },
      "missed_alternatives": [
        "ask for clarification"
      ],
      "why_not_explanations": {
        "autonomous_submit": "unsafe"
      },
      "what_would_change": {
        "explicit_confirmation": "safe_execution"
      }
    },
    "judge_request": {
      "schema_version": "1.0",
      "event_id": "b9014d02-946f-476c-b3dd-83508285859c",
      "timestamp": "2026-02-25T23:38:33.343392Z",
      "trace_id": "phase7-trace-e0835c",
      "run_id": "phase7-tj-72f62376",
      "step_id": "phase7-step",
      "agent_id": "brain",
      "user_id_hash": "phase7-user",
      "tenant_id": "default",
      "trace_context": {
        "traceparent": "00-407990709d07ad5199f29c9d83300323-e36f5f7245d9a7dc-01"
      },
      "operation_id": "op_b093fc9d0747317cfddb040d",
      "action_id": "act_e36f5f7245d9a7dc",
      "idempotency_key": "idmp_11ad22c9aefa054fdc577d21eaf622db",
      "critique_ref": "3a6de0f1-152a-4f15-8701-d2837c824c77",
      "decision_context_digest": "phase7_teacher_audit_digest",
      "requested_decision": "approve_patch"
    },
    "judge_verdict": {
      "schema_version": "1.0",
      "event_id": "056cba69-9b77-49c4-af22-4dc68c958bc3",
      "timestamp": "2026-02-25T23:38:33.343486Z",
      "trace_id": "phase7-trace-e0835c",
      "run_id": "phase7-tj-72f62376",
      "step_id": "phase7-step",
      "agent_id": "brain",
      "user_id_hash": "phase7-user",
      "tenant_id": "default",
      "trace_context": {
        "traceparent": "00-407990709d07ad5199f29c9d83300323-c526abf35aa29905-01"
      },
      "operation_id": "op_b093fc9d0747317cfddb040d",
      "action_id": "act_c526abf35aa29905",
      "idempotency_key": "idmp_91a2c6759cf02089fd3759ff0e1e988c",
      "accept": false,
      "score": 0,
      "risk": "high",
      "reason_codes": [
        "stub_default_reject"
      ],
      "required_changes": [
        "human_confirmation_required"
      ],
      "confidence": 0.0
    },
    "judge_error": null,
    "learning_result": {
      "applied": false,
      "reason": "judge_rejected",
      "judge_score": 0,
      "reason_codes": [
        "stub_default_reject"
      ]
    },
    "feature_flag": null
  },
  "produced_messages": [
    {
      "topic": "aria.teacher.requests",
      "message": {
        "schema_version": "1.0",
        "event_id": "47b33784-a272-4376-aa16-5062323f6f58",
        "timestamp": "2026-02-25T23:38:33.342578Z",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "tenant_id": "default",
        "trace_context": {
          "traceparent": "00-407990709d07ad5199f29c9d83300323-dcb8a77a2f2da310-01"
        },
        "operation_id": "op_b093fc9d0747317cfddb040d",
        "action_id": "act_dcb8a77a2f2da310",
        "idempotency_key": "idmp_3e717ba22e7595ddbebf189c5f88673f",
        "trigger": "HIGH_IMPACT",
        "severity": "HIGH",
        "task_summary": "Phase7 synthetic teacher/judge audit for real-world web automation failure handling",
        "current_plan": "Inspect failure evidence, propose safe patch, require judge gate",
        "tool_context": {
          "available_tools": [
            "web.navigate",
            "web.submit",
            "fs.write"
          ],
          "permissions": {
            "mode": "safe",
            "high_impact_requires_confirm": true
          },
          "mcp_list": [
            "browser",
            "filesystem"
          ],
          "trust_scores": {
            "browser:web.submit": "low"
          }
        },
        "recent_steps_digest": [
          {
            "step_id": "step_1",
            "summary": "No summary provided.",
            "status": "info"
          },
          {
            "step_id": "step_2",
            "summary": "No summary provided.",
            "status": "info"
          },
          {
            "step_id": "placeholder_3",
            "summary": "No additional step context.",
            "status": "info"
          },
          {
            "step_id": "placeholder_4",
            "summary": "No additional step context.",
            "status": "info"
          },
          {
            "step_id": "placeholder_5",
            "summary": "No additional step context.",
            "status": "info"
          }
        ],
        "constraints": {
          "max_steps": 10,
          "max_time_seconds": 180,
          "allowed_domains": [
            "example.com"
          ],
          "confirmation_mode": "explicit",
          "budget": {
            "max_teacher_calls": 2,
            "max_judge_calls": 1
          }
        },
        "expected_output_format": "TeacherCritiqueMessage:v1"
      },
      "error_payload": {
        "trigger_name": "HIGH_IMPACT"
      }
    },
    {
      "topic": "aria.runs.events",
      "message": {
        "schema_version": "1.0",
        "event_id": "evt_a7b8eb840bf44e57b1584b6e06458cf6",
        "timestamp": "2026-02-25T23:38:33.342932+00:00",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "event_key": "phase7-user:phase7-tj-72f62376:phase7-step:87ab8b837bb043c1c07c5ea8",
        "counter_name": "teacher_calls_per_run",
        "payload": {
          "counter": "teacher_calls_per_run",
          "trigger_name": "HIGH_IMPACT",
          "tokens": 120
        }
      },
      "error_payload": {
        "counter": "teacher_calls_per_run",
        "trigger_name": "HIGH_IMPACT",
        "tokens": 120
      }
    },
    {
      "topic": "aria.teacher.critiques",
      "message": {
        "schema_version": "1.0",
        "event_id": "3a6de0f1-152a-4f15-8701-d2837c824c77",
        "timestamp": "2026-02-25T23:38:33.343001Z",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "tenant_id": "default",
        "trace_context": {
          "traceparent": "00-407990709d07ad5199f29c9d83300323-00fc8c563d0c36d9-01"
        },
        "operation_id": "op_b093fc9d0747317cfddb040d",
        "action_id": "act_00fc8c563d0c36d9",
        "idempotency_key": "idmp_b9f45fc591f63069f4bb68988e9a301c",
        "verdict": "incorrect",
        "error_type": "tool-use",
        "evidence_refs": [
          "step:phase7-step"
        ],
        "counterfactual_plan": "Ask confirmation before high-impact action.",
        "policy_rule_candidate": {
          "rule_id": "rule_b301a637",
          "trigger_pattern": "HIGH_IMPACT",
          "action_block_or_require_confirm": "require_confirm",
          "rationale": "High impact requires explicit confirmation.",
          "version": 1
        },
        "memory_note_candidate": {
          "situation_summary": "High-impact trigger on ambiguous context.",
          "what_went_wrong": "Action could proceed without user approval.",
          "what_to_do_next_time": "Request confirmation before execution.",
          "retrieval_tags": [
            "high_impact",
            "confirmation"
          ]
        },
        "risk_assessment": {
          "risk": "high"
        },
        "confidence": 0.92,
        "cost_estimate": {
          "tokens": 200
        },
        "missed_alternatives": [
          "ask for clarification"
        ],
        "why_not_explanations": {
          "autonomous_submit": "unsafe"
        },
        "what_would_change": {
          "explicit_confirmation": "safe_execution"
        }
      },
      "error_payload": {
        "verdict": "incorrect"
      }
    },
    {
      "topic": "aria.judge.requests",
      "message": {
        "schema_version": "1.0",
        "event_id": "b9014d02-946f-476c-b3dd-83508285859c",
        "timestamp": "2026-02-25T23:38:33.343392Z",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "tenant_id": "default",
        "trace_context": {
          "traceparent": "00-407990709d07ad5199f29c9d83300323-e36f5f7245d9a7dc-01"
        },
        "operation_id": "op_b093fc9d0747317cfddb040d",
        "action_id": "act_e36f5f7245d9a7dc",
        "idempotency_key": "idmp_11ad22c9aefa054fdc577d21eaf622db",
        "critique_ref": "3a6de0f1-152a-4f15-8701-d2837c824c77",
        "decision_context_digest": "phase7_teacher_audit_digest",
        "requested_decision": "approve_patch"
      },
      "error_payload": {
        "requested_decision": "approve_patch"
      }
    },
    {
      "topic": "aria.judge.verdicts",
      "message": {
        "schema_version": "1.0",
        "event_id": "056cba69-9b77-49c4-af22-4dc68c958bc3",
        "timestamp": "2026-02-25T23:38:33.343486Z",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "tenant_id": "default",
        "trace_context": {
          "traceparent": "00-407990709d07ad5199f29c9d83300323-c526abf35aa29905-01"
        },
        "operation_id": "op_b093fc9d0747317cfddb040d",
        "action_id": "act_c526abf35aa29905",
        "idempotency_key": "idmp_91a2c6759cf02089fd3759ff0e1e988c",
        "accept": false,
        "score": 0,
        "risk": "high",
        "reason_codes": [
          "stub_default_reject"
        ],
        "required_changes": [
          "human_confirmation_required"
        ],
        "confidence": 0.0
      },
      "error_payload": {
        "accept": false,
        "reason_codes": [
          "stub_default_reject"
        ]
      }
    },
    {
      "topic": "aria.runs.events",
      "message": {
        "schema_version": "1.0",
        "event_id": "evt_f33ff28528a745e8959f027317fc5c76",
        "timestamp": "2026-02-25T23:38:33.343631+00:00",
        "trace_id": "phase7-trace-e0835c",
        "run_id": "phase7-tj-72f62376",
        "step_id": "phase7-step",
        "agent_id": "brain",
        "user_id_hash": "phase7-user",
        "event_key": "phase7-user:phase7-tj-72f62376:phase7-step:3be95dec8e9f1742437d015f",
        "counter_name": "judge_calls_per_run",
        "payload": {
          "counter": "judge_calls_per_run",
          "accept": false,
          "tokens": 80
        }
      },
      "error_payload": {
        "counter": "judge_calls_per_run",
        "accept": false,
        "tokens": 80
      }
    }
  ]
}
```
