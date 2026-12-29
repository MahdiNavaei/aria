# Phase 07 Failure Taxonomy Ledger

- Raw ledger: `Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/shared/failure_events.jsonl`
- Total failure events: `5`

## Counts
```json
{
  "F-CAPTCHA-BLOCK": 1,
  "F-AGENCY-DEADLOCK_OR_EARLY_TERMINATION": 1,
  "F-STATE-LOSS_OR_NO_COMPLETION": 1,
  "F-NONDETERMINISM-SHADOW-MISMATCH": 1,
  "F-AGENCY-DEADLOCK": 1
}
```

## Abridged Events
```json
[
  {
    "execution_id": "phase7-20260223T230754Z",
    "step_id": "scenario-01",
    "scenario_id": "scenario-01-indeed",
    "taxonomy_code": "F-CAPTCHA-BLOCK",
    "severity": "high",
    "timestamp": "2026-02-25T23:38:43.196005+00:00",
    "dom_state_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "network_trace_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "ws_trace_path": "",
    "teacher_agent_last3_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\shared\\scenario1_last3_messages.json",
    "root_cause_hypothesis": "Indeed anti-bot 403 + reverted about:blank canonicalizer crash path prevents progress.",
    "repro_hint": "Re-run scenario1 harness and inspect about:blank traceback in aria stdout log."
  },
  {
    "execution_id": "phase7-20260223T230754Z",
    "step_id": "scenario-01",
    "scenario_id": "scenario-01-indeed",
    "taxonomy_code": "F-AGENCY-DEADLOCK_OR_EARLY_TERMINATION",
    "severity": "high",
    "timestamp": "2026-02-25T23:38:43.196044+00:00",
    "dom_state_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "network_trace_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "ws_trace_path": "",
    "teacher_agent_last3_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\shared\\scenario1_last3_messages.json",
    "root_cause_hypothesis": "Scenario terminated before usable jobs/screenshot due upstream anti-bot and crash path.",
    "repro_hint": "Re-run scenario1 harness and inspect about:blank traceback in aria stdout log."
  },
  {
    "execution_id": "phase7-20260223T230754Z",
    "step_id": "scenario-01",
    "scenario_id": "scenario-01-indeed",
    "taxonomy_code": "F-STATE-LOSS_OR_NO_COMPLETION",
    "severity": "high",
    "timestamp": "2026-02-25T23:38:43.196049+00:00",
    "dom_state_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "network_trace_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-01-indeed\\playwright-skill\\.playwright-cli",
    "ws_trace_path": "",
    "teacher_agent_last3_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\shared\\scenario1_last3_messages.json",
    "root_cause_hypothesis": "Scenario terminated before usable jobs/screenshot due upstream anti-bot and crash path.",
    "repro_hint": "Re-run scenario1 harness and inspect about:blank traceback in aria stdout log."
  },
  {
    "execution_id": "phase7-20260223T230754Z",
    "step_id": "scenario-02",
    "scenario_id": "scenario-02-digikala",
    "taxonomy_code": "F-NONDETERMINISM-SHADOW-MISMATCH",
    "severity": "medium",
    "timestamp": "2026-02-25T23:38:43.196127+00:00",
    "dom_state_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\shadow\\shadow_search_start.html",
    "network_trace_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\shadow\\shadow_search_start.meta.json",
    "ws_trace_path": "",
    "teacher_agent_last3_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\shared\\scenario2_last3_messages.json",
    "root_cause_hypothesis": "Shadow HTML captured but seller rows not parseable from dynamic shell response.",
    "repro_hint": "Re-run scenario2 harness and inspect scenario2_manifest raw_result.details.collection_meta.attempts plus scenario2_final_state_snapshot execution_history.",
    "first_execution_record": {
      "step_id": "step_1",
      "capability": "web.navigate",
      "parameters": {
        "url": "https://digikala.com"
      },
      "started_at": "2026-02-25T23:11:36.309379Z",
      "completed_at": "2026-02-25T23:11:45.616315Z",
      "success": true,
      "result": {
        "url": "https://www.digikala.com/",
        "title": "فروشگاه اینترنتی دیجی‌کالا",
        "status": 200,
        "current_url": "https://www.digikala.com/",
        "redirect_chain": [
          "about:blank",
          "https://www.digikala.com/"
        ],
        "metadata": {
          "trust_boundary": "untrusted"
        },
        "evidence_pack": {
          "pack_id": "evp_4a4dc58f0006",
          "pack_version": "v1",
          "intent": {
            "run_id": "scenario-2-3902ce1751",
            "session_id": "scenario-2-3902ce1751",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "action_id": "call_9bf5714a36e5",
            "capability": "web.navigate",
            "requested_at": "2026-02-25T23:11:36.314697+00:00"
          },
          "before_state": {
            "context_digest": "6fd7d0ae7f182a4bc999841b92e62c48e516649656af74c430290c6b9c3e03e5",
            "before_url": "about:blank",
            "before_window_signature": null
          },
          "parameters": {
            "canonical": {
              "url": "https://digikala.com"
            },
            "schema_version": "v1",
            "validation_status": "valid"
          },
          "outcome": {
            "success": true,
            "status": "completed",
            "error_code": null,
            "result_digest": "a0ec9ef5f97696fea931d210610cce11b38609111d2239a4f0c24d9f2d0984c5",
            "completed_at": "2026-02-25T23:11:43.817539+00:00"
          },
          "artifacts": [],
          "policy_evaluation": {
            "decision": "allow",
            "reason_code": "allow_default",
            "remediation_hint": "No action required.",
            "evidence_refs": [],
            "details": {}
          },
          "sandbox": {
            "allowed": true,
            "reason_code": "sandbox_allow",
            "remediation_hint": "",
            "details": {
              "sandbox_mode": "container",
              "sandbox_required": false
            }
          },
          "trust": {
            "enabled": true,
            "score": 0.15750000000000017,
            "tier": "low",
            "requires_confirmation": true,
            "requires_judge": true,
            "reason_code": "trust_low_requires_guard"
          },
          "evidence_hash": "e7a9556aaf4d595a7b17cb93382f663560b05f0a882d703c19a9a45a49aa0417",
          "capability": "web.navigate",
          "before_url": "about:blank",
          "after_url": "https://www.digikala.com/",
          "redirect_chain": [
            "about:blank",
            "https://www.digikala.com/"
          ],
          "before_window_signature": null,
          "after_window_signature": null,
          "locator": null,
          "screenshot_before_hash": null,
          "screenshot_after_hash": null
        },
        "policy_evaluation": {
          "decision": "allow",
          "reason_code": "allow_default",
          "remediation_hint": "No action required.",
          "evidence_refs": [],
          "details": {}
        },
        "sandbox_decision": {
          "allowed": true,
          "reason_code": "sandbox_allow",
          "remediation_hint": "",
          "details": {
            "sandbox_mode": "container",
            "sandbox_required": false
          }
        },
        "trust_resolution": {
          "enabled": true,
          "score": 0.15750000000000017,
          "tier": "low",
          "requires_confirmation": true,
          "requires_judge": true,
          "reason_code": "trust_low_requires_guard"
        },
        "effect_fingerprint": "1fa64f6b8ca6316a8cffa3f99824ee734498c361bf55b159ab8fcadc699083f0",
        "semantic_success": true,
        "semantic_score": 1.0,
        "semantic_reason": null,
        "structured_outcome_summary": {
          "capability": "web.navigate",
          "execution_success": true,
          "payload_type": "dict",
          "payload_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status",
            "title",
            "trust_resolution",
            "url"
          ],
          "collection_lengths": {},
          "text_lengths": {},
          "stdout_length": null,
          "expected_output_keys": [
            "status"
          ],
          "file_size_before": null,
          "file_size_after": null
        },
        "unified_failure_type": "none",
        "structured_observation": {
          "domain": "web",
          "capability": "web.navigate",
          "source_kind": "execution_result",
          "result_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status",
            "title",
            "trust_resolution",
            "url"
          ],
          "observation_keys": [
            "blockers",
            "current_url",
            "dom_snapshot_ref",
            "observation_ref",
            "page_signature",
            "process_name",
            "screenshot_ref",
            "visible_ui_refs",
            "window_title"
          ],
          "text_tokens": [
            "00",
            "11",
            "1fa64f6b8ca6316a8cffa3f99824ee734498c361bf55b159ab8fcadc699083f0",
            "2026-02-25t23",
            "314697",
            "36",
            "43",
            "6fd7d0ae7f182a4bc999841b92e62c48e516649656af74c430290c6b9c3e03e5",
            "817539",
            "a0ec9ef5f97696fea931d210610cce11b38609111d2239a4f0c24d9f2d0984c5",
            "about",
            "action",
            "allow",
            "allow_default",
            "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "blank",
            "call_9bf5714a36e5",
            "com",
            "completed",
            "container",
            "digikala",
            "e7a9556aaf4d595a7b17cb93382f663560b05f0a882d703c19a9a45a49aa0417",
            "evp_4a4dc58f0006",
            "https",
            "low",
            "navigate",
            "no",
            "required",
            "sandbox_allow",
            "scenario-2-3902ce1751",
            "step_1",
            "trust_low_requires_guard",
            "untrusted",
            "v1",
            "valid",
            "web",
            "www",
            "اینترنتی",
            "دیجی",
            "فروشگاه",
            "کالا"
          ],
          "scalar_signals": {
            "success": true,
            "result_key_count": 11,
            "observation_key_count": 9,
            "collection_candidate_count": 5,
            "linkage_point_count": 2,
            "token_count": 41,
            "status": 200,
            "exit_code": null,
            "error_code": null,
            "current_url": "https://www.digikala.com/",
            "page_url": null,
            "url": "https://www.digikala.com/"
          },
          "collection_candidates": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            }
          ],
          "linkage_points": [
            "https://digikala.com",
            "https://www.digikala.com/"
          ],
          "affordance_hints": [
            "linkage",
            "navigate"
          ],
          "raw_fingerprint": "d2f28d541279b765d51cae5a83c1014d55e88c48141facf8bea1eb009171586d"
        },
        "structure_representation": {
          "domain": "web",
          "hierarchy_identifiers": [
            "collection:evidence_pack.artifacts",
            "collection:evidence_pack.policy_evaluation.evidence_refs",
            "collection:evidence_pack.redirect_chain",
            "collection:policy_evaluation.evidence_refs",
            "collection:redirect_chain",
            "observation:blockers",
            "observation:current_url",
            "observation:dom_snapshot_ref",
            "observation:observation_ref",
            "observation:page_signature",
            "observation:process_name",
            "observation:screenshot_ref",
            "observation:visible_ui_refs",
            "observation:window_title",
            "result:current_url",
            "result:effect_fingerprint",
            "result:evidence_pack",
            "result:metadata",
            "result:policy_evaluation",
            "result:redirect_chain",
            "result:sandbox_decision",
            "result:status",
            "result:title",
            "result:trust_resolution",
            "result:url"
          ],
          "collection_candidates": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            }
          ],
          "affinity_scores": {
            "cli_table": 0.0,
            "document_section": 0.0,
            "form": 0.0,
            "json_api": 0.0,
            "list": 0.55,
            "table": 0.1
          },
          "linkage_points": [
            {
              "kind": "url",
              "value": "https://digikala.com",
              "host": "digikala.com",
              "path": "/"
            },
            {
              "kind": "url",
              "value": "https://www.digikala.com/",
              "host": "www.digikala.com",
              "path": "/"
            }
          ],
          "interaction_affordances": [
            {
              "kind": "linkage",
              "label": "linkage",
              "domain": "web"
            },
            {
              "kind": "interaction",
              "label": "navigate",
              "domain": "web"
            }
          ],
          "representation_fingerprint": "f30fd89566bca8ee07026258ba5ce5e5b60f4eddef570d87e96ba0f414be6605",
          "summary": {
            "hierarchy_identifier_count": 25,
            "token_count": 41,
            "collection_count": 5,
            "linkage_count": 2,
            "affordance_count": 2,
            "top_affinity": "list"
          }
        },
        "inferred_schema": {
          "domain": "web",
          "inferred_entity_types": [
            {
              "entity_type": "item",
              "source_path": "evidence_pack.artifacts",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "evidence_pack.policy_evaluation.evidence_refs",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "evidence_pack.redirect_chain",
              "sample_keys": [],
              "confidence": 1.0
            },
            {
              "entity_type": "item",
              "source_path": "policy_evaluation.evidence_refs",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "redirect_chain",
              "sample_keys": [],
              "confidence": 1.0
            }
          ],
          "primary_key_candidates": [
            "path",
            "url"
          ],
          "collection_boundaries": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str"
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str"
            }
          ],
          "interaction_hypotheses": [],
          "confidence_scores": {
            "entity_model_confidence": 0.4,
            "schema_boundary_confidence": 1.0,
            "interaction_hypothesis_confidence": 0.2
          },
          "domain_hints": [
            "list"
          ],
          "schema_fingerprint": "c84c34d61d64f248d5e13a33df4f12fbbf17dec7bafa372655d32b16cc99c7ec"
        },
        "drift_report": null,
        "pre_action_state": {
          "domain": "web",
          "snapshot_type": "web",
          "state_fingerprint": "9d85f2a3316abfa9c485af47a95f51346abefca39bd3a091d27fc779bae6e42a",
          "primary_signature": "9feedabd80d398a85ad7eaa9e4f7308a418d1283c8141b6d94cb5ff7555d6650",
          "visible_content_hash": "3f0c8eab66950f6f33052fa0ac45124d8213924d51321f9e33449521fccbbe60",
          "affordance_signature": "47cc69335ecab86d73f92e38f89cb20889cc38eebb460e5e85ab1b135cc5ffca",
          "metadata": {
            "stage": "pre_action",
            "visible_ui_ref_count": 0,
            "blocker_count": 0,
            "collection_candidate_count": 0,
            "result_keys": [],
            "observation_keys": [
              "blockers",
              "elements",
              "error",
              "has_captcha",
              "injection_suspected",
              "page_title",
              "page_type",
              "page_url",
              "requires_login",
              "risk_flags",
              "screenshot_ref",
              "source",
              "state",
              "timestamp",
              "trust_boundary"
            ]
          },
          "url": null,
          "title": null,
          "frame_signature": "99f03cb1493f7dec7904d73484a3e89e70c932cace9ce654d64c6bb7b693ecbf",
          "dom_tree_signature": "46efd0a372b885527847978eea0cd17f830411d82780ca2df5cb666fb295c4ec",
          "dom_topology_hash": "3f96d7277e8af223c9acff1060124207f0aa6bf611dfe59905d9668a579003bb",
          "network_signature": "0ffd6abe21441039981566707c0bc7f6deff636d2f08484ffc81956ad30acbd8",
          "network_response_signature": "ec53e543e66002d978ea478938aafd2d78d2cee3ad6e18ce7b845397f4cc60e0"
        },
        "post_action_state": {
          "domain": "web",
          "snapshot_type": "web",
          "state_fingerprint": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
          "primary_signature": "a92c6903fef4a4c28be13a5660ec370f090e168c12add8cd1eae28ed1d1c5b15",
          "visible_content_hash": "af9e914c989ab3d53fa59cb1f73ef01a5c9fe3337d5f507856c34073220d74c1",
          "affordance_signature": "47cc69335ecab86d73f92e38f89cb20889cc38eebb460e5e85ab1b135cc5ffca",
          "metadata": {
            "stage": "post_action",
            "visible_ui_ref_count": 0,
            "blocker_count": 0,
            "collection_candidate_count": 1,
            "result_keys": [
              "current_url",
              "effect_fingerprint",
              "evidence_pack",
              "metadata",
              "policy_evaluation",
              "redirect_chain",
              "sandbox_decision",
              "status",
              "title",
              "trust_resolution",
              "url"
            ],
            "observation_keys": [
              "blockers",
              "current_url",
              "dom_snapshot_ref",
              "observation_ref",
              "page_signature",
              "process_name",
              "screenshot_ref",
              "visible_ui_refs",
              "window_title"
            ]
          },
          "url": "https://www.digikala.com/",
          "title": "فروشگاه اینترنتی دیجی‌کالا",
          "frame_signature": "4a467c3de80e608d88f1e9f3ed3cfffabbd4158d9a541ab317b06c72d313c332",
          "dom_tree_signature": "3a004f06ffd131811514324f58d4990cf14002e08fa70c586428b1f7ebed4df4",
          "dom_topology_hash": "8d096a2639a90dd7006b044b7cc7676f4f2d7adb3da3820e314089c751a897cd",
          "network_signature": "91237e4d50f704baabff9350a00817b5caa8266cc31a2765700ff39be70e7012",
          "network_response_signature": "82222fa18074c691ecbe3bc6580eae6e2b73d139ce6451b8d1d95feecace6027"
        },
        "state_diff_report": {
          "effect_occurred": true,
          "changes": {
            "affordances": {
              "changed": false
            },
            "dom_topology": {
              "changed": true
            },
            "network": {
              "changed": true
            },
            "title": {
              "after": "فروشگاه اینترنتی دیجی‌کالا",
              "before": null,
              "changed": true
            },
            "url": {
              "after": "https://www.digikala.com/",
              "before": null,
              "changed": true
            },
            "visible_content": {
              "changed": true
            }
          },
          "domain_hint": "web",
          "diff_fingerprint": "f0e997e74f0debfbbc940b8136259b39106135f338da58db16a00b8c64a4a988",
          "diff_type": "web",
          "significance_score": 1.0,
          "summary": "web:significant_observable_change",
          "dom_topology_changed": true,
          "network_changed": true,
          "visible_content_changed": true,
          "affordance_changed": false
        },
        "predicted_trajectory_scores": [
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              },
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "57c60bd5f677ed7c3e20453a"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "cd64d658367fa193b99337ac"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              },
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "c6e4b4ff11fb2a4e197b48c5"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "5ae393f84e1ac689e0dd4c4c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "57c60bd5f677ed7c3e20453a"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "869b604ffffd0d8a0eca2b3c"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              },
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "53153280acd07d4e55e32064"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "5ae393f84e1ac689e0dd4c4c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "a2b4466207109229e9b4730c"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              }
            ],
            "horizon": 2,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 2,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "2319bfca21eabd76891d9438"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              }
            ],
            "horizon": 1,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 1,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "3dbc47e6936b2acc7f77e7e8"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          }
        ],
        "world_model_delta_summary": {
          "model_version": "phase47.world_model.v1",
          "transition_count": 1,
          "domain_transition_counts": {
            "web": 1
          },
          "action_pattern_count": 1,
          "mean_prediction_similarity": 1.0,
          "recent_prediction_similarity": 1.0,
          "memory_retrieval_count": 1,
          "update_fingerprint": "b1dab85f9e8f1c4ef7e16bb1",
          "notes": [
            "deterministic_transition_frequency_model",
            "advisory_only_no_runtime_policy_change",
            "similar_history_retrieval_available"
          ]
        },
        "adaptive_decision_summary": {
          "enabled": false,
          "mode": "disabled",
          "selected_action": "commit_current_step",
          "reason": "adaptive_model_based_planning_disabled"
        },
        "hierarchical_planning_summary": {
          "enabled": false,
          "mode": "disabled",
          "ranked_hierarchical_path_count": 0,
          "top_hierarchical_path_id": "",
          "top_hierarchical_rank": 0,
          "top_hierarchical_composite_score": 0.0,
          "score_propagation_best_path": null,
          "world_model_planner_api_version": ""
        },
        "simulation_divergence_summary": {
          "prediction_valid": true,
          "prediction_confidence": 0.6,
          "divergence_score": 0.53,
          "divergence_severity": "medium",
          "divergence_reasons": [
            "semantic_mismatch",
            "failure_risk_mismatch",
            "effect_mismatch",
            "drift_mismatch"
          ],
          "predicted_top_path_id": null,
          "predicted_top_hierarchical_rank": null,
          "actual_observation": {
            "semantic_success": true,
            "unified_failure_type": "none",
            "observable_effect_occurred": true,
            "observable_state_diff_significance": 1.0
          },
          "delta_components": {
            "semantic": 0.5,
            "failure": 0.5,
            "effect": 0.5,
            "drift": 0.5
          },
          "world_model_similarity": 1.0,
          "hierarchical_context_present": true,
          "hierarchical_mode": "disabled",
          "hierarchical_best_path": null,
          "recovery_strategy": {
            "enabled": true,
            "enforcement_mode": "advisory",
            "selected_recovery_action": "replan",
            "triggered_thresholds": [
              "retry_with_alternative_divergence"
            ],
            "prediction_valid": true,
            "prediction_confidence": 0.6,
            "divergence_score": 0.53,
            "advisory_only": true,
            "reasons": [
              "selected:replan"
            ]
          },
          "incremental_world_model_update_loop": {
            "update_count": 1,
            "last_transition_count": 1,
            "mean_prediction_similarity": 1.0,
            "recent_prediction_similarity": 1.0,
            "last_divergence_score": 0.53,
            "divergence_streak": 1,
            "max_divergence": 0.53,
            "mean_divergence": 0.53,
            "total_divergence": 0.53
          }
        },
        "multi_view_prediction_summary": null,
        "cross_view_score_summary": null,
        "planner_policy_learning_summary": null,
        "skill_extraction_summary": null,
        "skill_admission_summary": null,
        "skill_retrieval_summary": null,
        "skill_reuse_summary": null,
        "skill_composition_summary": null,
        "api_synthesis_summary": null,
        "learning_signal_fusion_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 300,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "learning_driven_planning_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "decision_changed": false,
            "selected_action": "legacy_plan"
          },
          "diagnostics": {
            "capability": "web.navigate",
            "parameters_fingerprint": "44d838208af674ab",
            "payload_keys": [
              "current_url",
              "effect_fingerprint",
              "evidence_pack",
              "metadata",
              "policy_evaluation",
              "redirect_chain",
              "sandbox_decision",
              "status"
            ]
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "signals": {
            "execution_success": true,
            "observable_effect_occurred": false,
            "semantic_success": true
          },
          "strict_mode": false,
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 700,
            "truncated": true,
            "truncated_fields": [
              "root.diagnostics.payload_keys"
            ]
          },
          "summary_fingerprint": "05a1dc165d4e67d67bccb828",
          "summary_name": "learning_driven_planning_summary",
          "summary_schema_version": "phase53.summary.v1"
        },
        "policy_application_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "applied": false,
            "reason": "phase53_disabled"
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 357,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "skill_influence_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "can_bypass_gates": false,
            "reason": "phase53_disabled",
            "skill_selected": false
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 389,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "world_model_influence_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "reason": "phase53_disabled",
            "used": false
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 354,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "go_no_go_readiness_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "go_no_go": "go",
            "reason": "phase53_runtime_checks_passed"
          },
          "diagnostics": {
            "gate_bypass_detected": false,
            "phase53_enabled": false
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "signals": {
            "capability": "web.navigate",
            "execution_success": true
          },
          "strict_mode": false,
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 500,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "315539704b8bb0073bb0d335",
          "summary_name": "go_no_go_readiness_summary",
          "summary_schema_version": "phase53.summary.v1"
        },
        "state_sufficiency_summary": {
          "assessment": {
            "blocking_reasons": [
              "S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION"
            ],
            "capture_attempt_index": 0,
            "confidence": 0.8,
            "required_signals_present": 2,
            "sufficiency_score": 0.7,
            "verdict": "INSUFFICIENT"
          },
          "config_fingerprint": "08fbf38c551f4f87b896ef53",
          "decision": {
            "action_applied": false,
            "selected_action": "disabled"
          },
          "enabled": false,
          "engine_version": "phase54.state_sufficiency_engine.v1",
          "evaluation_mode": "disabled",
          "profile": "DETAIL_VIEW_READY",
          "rollout_mode": "disabled",
          "summary_compaction": {
            "max_bytes": 2048,
            "serialized_bytes": 584,
            "truncated": true,
            "truncated_fields": [
              "root.signals",
              "size_budget"
            ]
          },
          "summary_fingerprint": "786ae5b8bba53002aa9525ab",
          "summary_schema_version": "phase54.state_sufficiency.summary.v1"
        },
        "observation_fabric_summary": {
          "bundle_fingerprint": "41bf63300bcd3e77e09fb938",
          "bundle_id": "obs_41bf63300bcd3e77e09fb938",
          "capture": {
            "attempt_index": 0,
            "capture_sequence_index": 0,
            "capture_timestamp": "2026-02-25T23:11:43.965294+00:00",
            "repeated_capture_used": false
          },
          "capture_policy_fingerprint": "5f72bdc53a5934a89527fdcd",
          "channel_count": 3,
          "channel_set": [
            "web_navigation_state",
            "web_dom",
            "web_network_summary"
          ],
          "channels": [
            {
              "channel_fingerprint": "c5828ac97738dcca77c53c28",
              "channel_type": "web_navigation_state",
              "signal_count": 5,
              "signals": {
                "active_url_stable": null,
                "current_url": "https://www.digikala.com/",
                "observation_age_ms": null,
                "title": "فروشگاه اینترنتی دیجی کالا",
                "title_stable": null
              },
              "truncated": false
            },
            {
              "channel_fingerprint": "b76c0dc7a28024233e118027",
              "channel_type": "web_dom",
              "signal_count": 6,
              "signals": {
                "dom_mutation_rate": null,
                "link_count": null,
                "repeated_capture_consistency": null,
                "result_count": null,
                "skeleton_count": null,
                "target_keyword_presence": null
              },
              "truncated": false
            },
            {
              "channel_fingerprint": "5841dc208d4a6aac2c4297d3",
              "channel_type": "web_network_summary",
              "signal_count": 2,
              "signals": {
                "network_quiet_window_ms": null,
                "status_code": null
              },
              "truncated": false
            }
          ],
          "enabled": false,
          "engine_version": "phase55.observation_fabric_engine.v1",
          "environment_family": "web",
          "redaction_mode": "standard",
          "rollout_mode": "disabled",
          "signal_values": {
            "active_url_stable": null,
            "current_url": "https://www.digikala.com/",
            "dom_mutation_rate": null,
            "link_count": null,
            "network_quiet_window_ms": null,
            "observation_age_ms": null,
            "repeated_capture_consistency": null,
            "result_count": null,
            "skeleton_count": null,
            "status_code": null,
            "target_keyword_presence": null,
            "title": "فروشگاه اینترنتی دیجی کالا",
            "title_stable": null
          },
          "stability": {
            "changed_keys": [],
            "comparison_fingerprint": "fd6f6a091ef3a12f6c95f949",
            "consistency_score": 1.0,
            "convergence_verdict": "single_capture",
            "repeated_capture_count": 1,
            "stabilization_window_ms": 0,
            "stable_keys": [
              "adaptive_decision_summary",
              "api_synthesis_summary",
              "blockers",
              "capability",
              "cross_view_score_summary",
              "current_url",
              "decision_context_summary",
              "drift_report",
              "effect_fingerprint",
              "elements",
              "error",
              "evidence_bundle_ref",
              "evidence_pack",
              "execution_success",
              "go_no_go_readiness_summary",
              "has_captcha",
              "hierarchical_planning_summary",
              "inferred_schema",
              "injection_suspected",
              "learning_driven_planning_summary",
              "learning_effect_record",
              "learning_signal_fusion_summary",
              "metadata",
              "multi_view_prediction_summary",
              "observation_fabric_summary",
              "page_title",
              "page_type",
              "page_url",
              "parameters",
              "planner_policy_learning_summary",
              "policy_application_summary",
              "policy_evaluation",
              "post_action_state",
              "pre_action_state",
              "predicted_trajectory_scores",
              "producer_compliance_summary",
              "redirect_chain",
              "requires_login",
              "risk_flags",
              "root_cause_features",
              "sandbox_decision",
              "screenshot_ref",
              "semantic_reason",
              "semantic_score",
              "semantic_success",
              "simulation_divergence_summary",
              "skill_admission_summary",
              "skill_composition_summary",
              "skill_extraction_summary",
              "skill_influence_summary",
              "skill_retrieval_summary",
              "skill_reuse_summary",
              "source",
              "state",
              "state_diff_report",
              "state_sufficiency_summary",
              "status",
              "structure_representation",
              "structured_observation",
              "structured_outcome_summary",
              "teacher_critique_consumption",
              "teacher_trigger_summary",
              "timestamp",
              "title",
              {
                "_truncated": true,
                "omitted": 1
              }
            ],
            "unstable_keys": []
          },
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 3553,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "f8d1c9f7fd40d8c4a6bc6616",
          "summary_schema_version": "phase55.observation_fabric.summary.v1",
          "truncation": {
            "channel_cap": 12,
            "payload_max_bytes": 4096,
            "signal_cap": 24
          }
        },
        "evidence_bundle_ref": {
          "evidence_bundle_id": "evb_09943e2d44698047",
          "execution_id": "exec_9c4d1b79987b",
          "step_id": "step_1",
          "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
          "run_id": "scenario-2-3902ce1751",
          "domain": "web",
          "capability": "web.navigate",
          "capture_stage": "hand_execution_completed",
          "producer": "hand.web",
          "artifact_paths": [
            "evidence_pack.json",
            "observation_summary.json",
            "result_payload_compact.json"
          ],
          "artifact_hashes": {
            "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
            "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
            "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
          },
          "artifact_types": {
            "evidence_pack.json": "json",
            "observation_summary.json": "json",
            "result_payload_compact.json": "json"
          },
          "created_at": "2026-02-25T23:11:43.934416Z",
          "redaction_status": "not_applied",
          "evidence_quality_score": 0.8
        },
        "decision_context_summary": {
          "decision_id": "dec_32a8f344d2a82de9",
          "decision_type": "tool_choice",
          "inputs_summary": {
            "capability": "web.navigate",
            "domain": "job_apply",
            "attempt": 1,
            "evidence_level": "basic",
            "parameter_keys": [
              "url"
            ],
            "runtime_url_present": true,
            "policy_decision": "allow",
            "sandbox_allowed": true,
            "result_status": "completed"
          },
          "selected_option": "web.navigate",
          "selection_confidence": 0.85,
          "selection_reason_codes": [
            "allow_default",
            "sandbox_allow",
            "trust_low_requires_guard"
          ],
          "alternatives_count": 0,
          "top_alternatives": [],
          "fallback_used": false,
          "fallback_reason": null,
          "score_breakdown_ref": null,
          "evidence_bundle_ref": {
            "evidence_bundle_id": "evb_09943e2d44698047",
            "execution_id": "exec_9c4d1b79987b",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "run_id": "scenario-2-3902ce1751",
            "domain": "web",
            "capability": "web.navigate",
            "capture_stage": "hand_execution_completed",
            "producer": "hand.web",
            "artifact_paths": [
              "evidence_pack.json",
              "observation_summary.json",
              "result_payload_compact.json"
            ],
            "artifact_hashes": {
              "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
              "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
              "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
            },
            "artifact_types": {
              "evidence_pack.json": "json",
              "observation_summary.json": "json",
              "result_payload_compact.json": "json"
            },
            "created_at": "2026-02-25T23:11:43.934416Z",
            "redaction_status": "not_applied",
            "evidence_quality_score": 0.8
          }
        },
        "root_cause_features": {
          "failure_stage": "completed",
          "failure_type": "none",
          "failure_subtype": null,
          "deterministic_vs_nondeterministic": "n/a",
          "readiness_state": "web_runtime_url_present",
          "effect_observed": true,
          "preconditions_missing": [],
          "root_cause_hypotheses": [
            "Producer execution completed successfully."
          ],
          "missing_evidence_flags": [],
          "classification_confidence": 0.9,
          "domain_facet": {
            "domain": "web",
            "runtime_url": "https://www.digikala.com/",
            "runtime_host": "www.digikala.com",
            "policy_decision": "allow",
            "sandbox_allowed": true
          },
          "tool_facet": {
            "capability": "web.navigate",
            "producer": "hand.web",
            "status": "completed",
            "error_category": null
          },
          "ui_state_facet": {
            "screenshot_ref_present": false,
            "visible_ui_refs_count": 0
          },
          "network_facet": {
            "category": null
          }
        },
        "teacher_trigger_summary": {
          "should_trigger": false,
          "trigger_reason_codes": [],
          "selected_trigger_reason": null,
          "suppressed_by_backoff": false,
          "suppressed_by_run_limit": false,
          "confidence": 0.0,
          "diagnostics": {
            "selection_confidence": 0.85,
            "decision_confidence": 0.85,
            "same_typed_failure_repeat_count": 0,
            "same_error_signature_repeat_count": 0,
            "state_sufficiency_verdict": null,
            "state_sufficiency_insufficient_streak": 0,
            "effect_observed": true,
            "action_expected_to_change_state": true,
            "root_cause_classification_confidence": 0.9,
            "retries_exhausted_soon": false
          },
          "trigger_event_id": "ttrg_9d83eb0bb0838c6b",
          "evidence_bundle_refs": [
            {
              "evidence_bundle_id": "evb_09943e2d44698047",
              "execution_id": "exec_9c4d1b79987b",
              "step_id": "step_1",
              "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
              "run_id": "scenario-2-3902ce1751",
              "domain": "web",
              "capability": "web.navigate",
              "capture_stage": "hand_execution_completed",
              "producer": "hand.web",
              "artifact_paths": [
                "evidence_pack.json",
                "observation_summary.json",
                "result_payload_compact.json"
              ],
              "artifact_hashes": {
                "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
                "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
                "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
              },
              "artifact_types": {
                "evidence_pack.json": "json",
                "observation_summary.json": "json",
                "result_payload_compact.json": "json"
              },
              "created_at": "2026-02-25T23:11:43.934416Z",
              "redaction_status": "not_applied",
              "evidence_quality_score": 0.8
            }
          ],
          "decision_ids": [
            "dec_32a8f344d2a82de9"
          ],
          "teacher_request_id": null,
          "teacher_critique_id": null,
          "judge_verdict_id": null
        },
        "teacher_critique_consumption": null,
        "learning_effect_record": null,
        "producer_compliance_summary": {
          "producer_name": "hand.web",
          "contract_version": "learning_plane.v1",
          "supports_evidence_bundle_ref": true,
          "supports_decision_context_summary": true,
          "supports_root_cause_features": true,
          "supports_teacher_trigger_trace": true,
          "supports_learning_effect_trace": false,
          "compliance_score": 0.925,
          "notes": [
            "learning_effect_trace_not_supported"
          ]
        }
      },
      "error": null,
      "retry_count": 0,
      "duration_ms": 9306,
      "safety_decision": null,
      "risk_level": null,
      "screenshot_ref": null,
      "observation_ref": null,
      "unified_failure_type": "none",
      "drift_report": null,
      "state_diff_report": {
        "effect_occurred": true,
        "changes": {
          "affordances": {
            "changed": false
          },
          "dom_topology": {
            "changed": true
          },
          "network": {
            "changed": true
          },
          "title": {
            "after": "فروشگاه اینترنتی دیجی‌کالا",
            "before": null,
            "changed": true
          },
          "url": {
            "after": "https://www.digikala.com/",
            "before": null,
            "changed": true
          },
          "visible_content": {
            "changed": true
          }
        },
        "domain_hint": "web",
        "diff_fingerprint": "f0e997e74f0debfbbc940b8136259b39106135f338da58db16a00b8c64a4a988",
        "diff_type": "web",
        "significance_score": 1.0,
        "summary": "web:significant_observable_change"
      },
      "predicted_trajectory_scores": [
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            },
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "57c60bd5f677ed7c3e20453a"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "cd64d658367fa193b99337ac"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            },
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "c6e4b4ff11fb2a4e197b48c5"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "5ae393f84e1ac689e0dd4c4c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "57c60bd5f677ed7c3e20453a"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "869b604ffffd0d8a0eca2b3c"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            },
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "53153280acd07d4e55e32064"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "5ae393f84e1ac689e0dd4c4c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "a2b4466207109229e9b4730c"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            }
          ],
          "horizon": 2,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 2,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "2319bfca21eabd76891d9438"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            }
          ],
          "horizon": 1,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 1,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "3dbc47e6936b2acc7f77e7e8"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        }
      ],
      "world_model_delta_summary": {
        "model_version": "phase47.world_model.v1",
        "transition_count": 1,
        "domain_transition_counts": {
          "web": 1
        },
        "action_pattern_count": 1,
        "mean_prediction_similarity": 1.0,
        "recent_prediction_similarity": 1.0,
        "memory_retrieval_count": 1,
        "update_fingerprint": "b1dab85f9e8f1c4ef7e16bb1",
        "notes": [
          "deterministic_transition_frequency_model",
          "advisory_only_no_runtime_policy_change",
          "similar_history_retrieval_available"
        ]
      },
      "adaptive_decision_summary": {
        "enabled": false,
        "mode": "disabled",
        "selected_action": "commit_current_step",
        "reason": "adaptive_model_based_planning_disabled"
      },
      "hierarchical_planning_summary": {
        "enabled": false,
        "mode": "disabled",
        "ranked_hierarchical_path_count": 0,
        "top_hierarchical_path_id": "",
        "top_hierarchical_rank": 0,
        "top_hierarchical_composite_score": 0.0,
        "score_propagation_best_path": null,
        "world_model_planner_api_version": ""
      },
      "simulation_divergence_summary": {
        "prediction_valid": true,
        "prediction_confidence": 0.6,
        "divergence_score": 0.53,
        "divergence_severity": "medium",
        "divergence_reasons": [
          "semantic_mismatch",
          "failure_risk_mismatch",
          "effect_mismatch",
          "drift_mismatch"
        ],
        "predicted_top_path_id": null,
        "predicted_top_hierarchical_rank": null,
        "actual_observation": {
          "semantic_success": true,
          "unified_failure_type": "none",
          "observable_effect_occurred": true,
          "observable_state_diff_significance": 1.0
        },
        "delta_components": {
          "semantic": 0.5,
          "failure": 0.5,
          "effect": 0.5,
          "drift": 0.5
        },
        "world_model_similarity": 1.0,
        "hierarchical_context_present": true,
        "hierarchical_mode": "disabled",
        "hierarchical_best_path": null,
        "recovery_strategy": {
          "enabled": true,
          "enforcement_mode": "advisory",
          "selected_recovery_action": "replan",
          "triggered_thresholds": [
            "retry_with_alternative_divergence"
          ],
          "prediction_valid": true,
          "prediction_confidence": 0.6,
          "divergence_score": 0.53,
          "advisory_only": true,
          "reasons": [
            "selected:replan"
          ]
        },
        "incremental_world_model_update_loop": {
          "update_count": 1,
          "last_transition_count": 1,
          "mean_prediction_similarity": 1.0,
          "recent_prediction_similarity": 1.0,
          "last_divergence_score": 0.53,
          "divergence_streak": 1,
          "max_divergence": 0.53,
          "mean_divergence": 0.53,
          "total_divergence": 0.53
        }
      },
      "multi_view_prediction_summary": null,
      "cross_view_score_summary": null,
      "planner_policy_learning_summary": null,
      "skill_extraction_summary": null,
      "skill_admission_summary": null,
      "skill_retrieval_summary": null,
      "skill_reuse_summary": null,
      "skill_composition_summary": null,
      "api_synthesis_summary": null,
      "learning_signal_fusion_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 300,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "learning_driven_planning_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "decision_changed": false,
          "selected_action": "legacy_plan"
        },
        "diagnostics": {
          "capability": "web.navigate",
          "parameters_fingerprint": "44d838208af674ab",
          "payload_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status"
          ]
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "signals": {
          "execution_success": true,
          "observable_effect_occurred": false,
          "semantic_success": true
        },
        "strict_mode": false,
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 700,
          "truncated": true,
          "truncated_fields": [
            "root.diagnostics.payload_keys"
          ]
        },
        "summary_fingerprint": "05a1dc165d4e67d67bccb828",
        "summary_name": "learning_driven_planning_summary",
        "summary_schema_version": "phase53.summary.v1"
      },
      "policy_application_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "applied": false,
          "reason": "phase53_disabled"
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 357,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "skill_influence_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "can_bypass_gates": false,
          "reason": "phase53_disabled",
          "skill_selected": false
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 389,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "world_model_influence_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "reason": "phase53_disabled",
          "used": false
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 354,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "go_no_go_readiness_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "go_no_go": "go",
          "reason": "phase53_runtime_checks_passed"
        },
        "diagnostics": {
          "gate_bypass_detected": false,
          "phase53_enabled": false
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "signals": {
          "capability": "web.navigate",
          "execution_success": true
        },
        "strict_mode": false,
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 500,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "315539704b8bb0073bb0d335",
        "summary_name": "go_no_go_readiness_summary",
        "summary_schema_version": "phase53.summary.v1"
      },
      "state_sufficiency_summary": {
        "assessment": {
          "blocking_reasons": [
            "S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION"
          ],
          "capture_attempt_index": 0,
          "confidence": 0.8,
          "required_signals_present": 2,
          "sufficiency_score": 0.7,
          "verdict": "INSUFFICIENT"
        },
        "config_fingerprint": "08fbf38c551f4f87b896ef53",
        "decision": {
          "action_applied": false,
          "selected_action": "disabled"
        },
        "enabled": false,
        "engine_version": "phase54.state_sufficiency_engine.v1",
        "evaluation_mode": "disabled",
        "profile": "DETAIL_VIEW_READY",
        "rollout_mode": "disabled",
        "summary_compaction": {
          "max_bytes": 2048,
          "serialized_bytes": 584,
          "truncated": true,
          "truncated_fields": [
            "root.signals",
            "size_budget"
          ]
        },
        "summary_fingerprint": "786ae5b8bba53002aa9525ab",
        "summary_schema_version": "phase54.state_sufficiency.summary.v1"
      },
      "observation_fabric_summary": {
        "bundle_fingerprint": "41bf63300bcd3e77e09fb938",
        "bundle_id": "obs_41bf63300bcd3e77e09fb938",
        "capture": {
          "attempt_index": 0,
          "capture_sequence_index": 0,
          "capture_timestamp": "2026-02-25T23:11:43.965294+00:00",
          "repeated_capture_used": false
        },
        "capture_policy_fingerprint": "5f72bdc53a5934a89527fdcd",
        "channel_count": 3,
        "channel_set": [
          "web_navigation_state",
          "web_dom",
          "web_network_summary"
        ],
        "channels": [
          {
            "channel_fingerprint": "c5828ac97738dcca77c53c28",
            "channel_type": "web_navigation_state",
            "signal_count": 5,
            "signals": {
              "active_url_stable": null,
              "current_url": "https://www.digikala.com/",
              "observation_age_ms": null,
              "title": "فروشگاه اینترنتی دیجی کالا",
              "title_stable": null
            },
            "truncated": false
          },
          {
            "channel_fingerprint": "b76c0dc7a28024233e118027",
            "channel_type": "web_dom",
            "signal_count": 6,
            "signals": {
              "dom_mutation_rate": null,
              "link_count": null,
              "repeated_capture_consistency": null,
              "result_count": null,
              "skeleton_count": null,
              "target_keyword_presence": null
            },
            "truncated": false
          },
          {
            "channel_fingerprint": "5841dc208d4a6aac2c4297d3",
            "channel_type": "web_network_summary",
            "signal_count": 2,
            "signals": {
              "network_quiet_window_ms": null,
              "status_code": null
            },
            "truncated": false
          }
        ],
        "enabled": false,
        "engine_version": "phase55.observation_fabric_engine.v1",
        "environment_family": "web",
        "redaction_mode": "standard",
        "rollout_mode": "disabled",
        "signal_values": {
          "active_url_stable": null,
          "current_url": "https://www.digikala.com/",
          "dom_mutation_rate": null,
          "link_count": null,
          "network_quiet_window_ms": null,
          "observation_age_ms": null,
          "repeated_capture_consistency": null,
          "result_count": null,
          "skeleton_count": null,
          "status_code": null,
          "target_keyword_presence": null,
          "title": "فروشگاه اینترنتی دیجی کالا",
          "title_stable": null
        },
        "stability": {
          "changed_keys": [],
          "comparison_fingerprint": "fd6f6a091ef3a12f6c95f949",
          "consistency_score": 1.0,
          "convergence_verdict": "single_capture",
          "repeated_capture_count": 1,
          "stabilization_window_ms": 0,
          "stable_keys": [
            "adaptive_decision_summary",
            "api_synthesis_summary",
            "blockers",
            "capability",
            "cross_view_score_summary",
            "current_url",
            "decision_context_summary",
            "drift_report",
            "effect_fingerprint",
            "elements",
            "error",
            "evidence_bundle_ref",
            "evidence_pack",
            "execution_success",
            "go_no_go_readiness_summary",
            "has_captcha",
            "hierarchical_planning_summary",
            "inferred_schema",
            "injection_suspected",
            "learning_driven_planning_summary",
            "learning_effect_record",
            "learning_signal_fusion_summary",
            "metadata",
            "multi_view_prediction_summary",
            "observation_fabric_summary",
            "page_title",
            "page_type",
            "page_url",
            "parameters",
            "planner_policy_learning_summary",
            "policy_application_summary",
            "policy_evaluation",
            "post_action_state",
            "pre_action_state",
            "predicted_trajectory_scores",
            "producer_compliance_summary",
            "redirect_chain",
            "requires_login",
            "risk_flags",
            "root_cause_features",
            "sandbox_decision",
            "screenshot_ref",
            "semantic_reason",
            "semantic_score",
            "semantic_success",
            "simulation_divergence_summary",
            "skill_admission_summary",
            "skill_composition_summary",
            "skill_extraction_summary",
            "skill_influence_summary",
            "skill_retrieval_summary",
            "skill_reuse_summary",
            "source",
            "state",
            "state_diff_report",
            "state_sufficiency_summary",
            "status",
            "structure_representation",
            "structured_observation",
            "structured_outcome_summary",
            "teacher_critique_consumption",
            "teacher_trigger_summary",
            "timestamp",
            "title",
            {
              "_truncated": true,
              "omitted": 1
            }
          ],
          "unstable_keys": []
        },
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 3553,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "f8d1c9f7fd40d8c4a6bc6616",
        "summary_schema_version": "phase55.observation_fabric.summary.v1",
        "truncation": {
          "channel_cap": 12,
          "payload_max_bytes": 4096,
          "signal_cap": 24
        }
      },
      "evidence_bundle_ref": null,
      "decision_context_summary": null,
      "root_cause_features": null,
      "teacher_trigger_summary": {
        "should_trigger": false,
        "trigger_reason_codes": [],
        "selected_trigger_reason": null,
        "suppressed_by_backoff": false,
        "suppressed_by_run_limit": false,
        "confidence": 0.0,
        "diagnostics": {
          "selection_confidence": 0.85,
          "decision_confidence": 0.85,
          "same_typed_failure_repeat_count": 0,
          "same_error_signature_repeat_count": 0,
          "state_sufficiency_verdict": null,
          "state_sufficiency_insufficient_streak": 0,
          "effect_observed": true,
          "action_expected_to_change_state": true,
          "root_cause_classification_confidence": 0.9,
          "retries_exhausted_soon": false
        },
        "trigger_event_id": "ttrg_9d83eb0bb0838c6b",
        "evidence_bundle_refs": [
          {
            "evidence_bundle_id": "evb_09943e2d44698047",
            "execution_id": "exec_9c4d1b79987b",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "run_id": "scenario-2-3902ce1751",
            "domain": "web",
            "capability": "web.navigate",
            "capture_stage": "hand_execution_completed",
            "producer": "hand.web",
            "artifact_paths": [
              "evidence_pack.json",
              "observation_summary.json",
              "result_payload_compact.json"
            ],
            "artifact_hashes": {
              "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
              "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
              "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
            },
            "artifact_types": {
              "evidence_pack.json": "json",
              "observation_summary.json": "json",
              "result_payload_compact.json": "json"
            },
            "created_at": "2026-02-25T23:11:43.934416Z",
            "redaction_status": "not_applied",
            "evidence_quality_score": 0.8
          }
        ],
        "decision_ids": [
          "dec_32a8f344d2a82de9"
        ],
        "teacher_request_id": null,
        "teacher_critique_id": null,
        "judge_verdict_id": null
      },
      "teacher_critique_consumption": null,
      "learning_effect_record": null,
      "producer_compliance_summary": {
        "producer_name": "hand.web",
        "contract_version": "learning_plane.v1",
        "supports_evidence_bundle_ref": true,
        "supports_decision_context_summary": true,
        "supports_root_cause_features": true,
        "supports_teacher_trigger_trace": true,
        "supports_learning_effect_trace": false,
        "compliance_score": 0.925,
        "notes": [
          "learning_effect_trace_not_supported"
        ]
      }
    },
    "first_failed_attempt": {
      "attempt": 2,
      "capability": "web.agent",
      "success": false,
      "error": "phase7_test_web_agent_bridge_no_rows",
      "row_gain": 0,
      "total_rows": 0,
      "url": "https://www.digikala.com/product/dkp-20519609/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-galaxy-a17-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85-%D8%A8%D9%87-%D9%87%D9%85%D8%B1%D8%A7%D9%87-%D8%B4%D8%A7%D8%B1%DA%98%D8%B1-25-%D9%88%D8%A7%D8%AA-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF/",
      "duration_ms": 201435
    }
  },
  {
    "execution_id": "phase7-20260223T230754Z",
    "step_id": "scenario-02",
    "scenario_id": "scenario-02-digikala",
    "taxonomy_code": "F-AGENCY-DEADLOCK",
    "severity": "high",
    "timestamp": "2026-02-25T23:38:43.196171+00:00",
    "dom_state_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\shadow\\shadow_search_start.html",
    "network_trace_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\scenario-02-digikala\\shadow\\shadow_search_start.meta.json",
    "ws_trace_path": "",
    "teacher_agent_last3_path": "D:\\Projects\\WorkFinder\\Docs\\Persian\\QA\\report\\Phase-07-RealWorld\\artifacts\\runs\\phase7-20260223T230754Z\\shared\\scenario2_last3_messages.json",
    "root_cause_hypothesis": "Test-scoped judge auto-approval + policy-wall `web.agent` allowlist override + safety-matrix override + web.agent bridge bypass allowed execution to reach Digikala search and a candidate product page, but seller offer extraction still returned zero rows (`phase7_test_web_agent_bridge_no_rows`); planner replanned until max_plan_attempts_exceeded.",
    "repro_hint": "Re-run scenario2 harness and inspect scenario2_manifest raw_result.details.collection_meta.attempts plus scenario2_final_state_snapshot execution_history.",
    "first_execution_record": {
      "step_id": "step_1",
      "capability": "web.navigate",
      "parameters": {
        "url": "https://digikala.com"
      },
      "started_at": "2026-02-25T23:11:36.309379Z",
      "completed_at": "2026-02-25T23:11:45.616315Z",
      "success": true,
      "result": {
        "url": "https://www.digikala.com/",
        "title": "فروشگاه اینترنتی دیجی‌کالا",
        "status": 200,
        "current_url": "https://www.digikala.com/",
        "redirect_chain": [
          "about:blank",
          "https://www.digikala.com/"
        ],
        "metadata": {
          "trust_boundary": "untrusted"
        },
        "evidence_pack": {
          "pack_id": "evp_4a4dc58f0006",
          "pack_version": "v1",
          "intent": {
            "run_id": "scenario-2-3902ce1751",
            "session_id": "scenario-2-3902ce1751",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "action_id": "call_9bf5714a36e5",
            "capability": "web.navigate",
            "requested_at": "2026-02-25T23:11:36.314697+00:00"
          },
          "before_state": {
            "context_digest": "6fd7d0ae7f182a4bc999841b92e62c48e516649656af74c430290c6b9c3e03e5",
            "before_url": "about:blank",
            "before_window_signature": null
          },
          "parameters": {
            "canonical": {
              "url": "https://digikala.com"
            },
            "schema_version": "v1",
            "validation_status": "valid"
          },
          "outcome": {
            "success": true,
            "status": "completed",
            "error_code": null,
            "result_digest": "a0ec9ef5f97696fea931d210610cce11b38609111d2239a4f0c24d9f2d0984c5",
            "completed_at": "2026-02-25T23:11:43.817539+00:00"
          },
          "artifacts": [],
          "policy_evaluation": {
            "decision": "allow",
            "reason_code": "allow_default",
            "remediation_hint": "No action required.",
            "evidence_refs": [],
            "details": {}
          },
          "sandbox": {
            "allowed": true,
            "reason_code": "sandbox_allow",
            "remediation_hint": "",
            "details": {
              "sandbox_mode": "container",
              "sandbox_required": false
            }
          },
          "trust": {
            "enabled": true,
            "score": 0.15750000000000017,
            "tier": "low",
            "requires_confirmation": true,
            "requires_judge": true,
            "reason_code": "trust_low_requires_guard"
          },
          "evidence_hash": "e7a9556aaf4d595a7b17cb93382f663560b05f0a882d703c19a9a45a49aa0417",
          "capability": "web.navigate",
          "before_url": "about:blank",
          "after_url": "https://www.digikala.com/",
          "redirect_chain": [
            "about:blank",
            "https://www.digikala.com/"
          ],
          "before_window_signature": null,
          "after_window_signature": null,
          "locator": null,
          "screenshot_before_hash": null,
          "screenshot_after_hash": null
        },
        "policy_evaluation": {
          "decision": "allow",
          "reason_code": "allow_default",
          "remediation_hint": "No action required.",
          "evidence_refs": [],
          "details": {}
        },
        "sandbox_decision": {
          "allowed": true,
          "reason_code": "sandbox_allow",
          "remediation_hint": "",
          "details": {
            "sandbox_mode": "container",
            "sandbox_required": false
          }
        },
        "trust_resolution": {
          "enabled": true,
          "score": 0.15750000000000017,
          "tier": "low",
          "requires_confirmation": true,
          "requires_judge": true,
          "reason_code": "trust_low_requires_guard"
        },
        "effect_fingerprint": "1fa64f6b8ca6316a8cffa3f99824ee734498c361bf55b159ab8fcadc699083f0",
        "semantic_success": true,
        "semantic_score": 1.0,
        "semantic_reason": null,
        "structured_outcome_summary": {
          "capability": "web.navigate",
          "execution_success": true,
          "payload_type": "dict",
          "payload_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status",
            "title",
            "trust_resolution",
            "url"
          ],
          "collection_lengths": {},
          "text_lengths": {},
          "stdout_length": null,
          "expected_output_keys": [
            "status"
          ],
          "file_size_before": null,
          "file_size_after": null
        },
        "unified_failure_type": "none",
        "structured_observation": {
          "domain": "web",
          "capability": "web.navigate",
          "source_kind": "execution_result",
          "result_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status",
            "title",
            "trust_resolution",
            "url"
          ],
          "observation_keys": [
            "blockers",
            "current_url",
            "dom_snapshot_ref",
            "observation_ref",
            "page_signature",
            "process_name",
            "screenshot_ref",
            "visible_ui_refs",
            "window_title"
          ],
          "text_tokens": [
            "00",
            "11",
            "1fa64f6b8ca6316a8cffa3f99824ee734498c361bf55b159ab8fcadc699083f0",
            "2026-02-25t23",
            "314697",
            "36",
            "43",
            "6fd7d0ae7f182a4bc999841b92e62c48e516649656af74c430290c6b9c3e03e5",
            "817539",
            "a0ec9ef5f97696fea931d210610cce11b38609111d2239a4f0c24d9f2d0984c5",
            "about",
            "action",
            "allow",
            "allow_default",
            "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "blank",
            "call_9bf5714a36e5",
            "com",
            "completed",
            "container",
            "digikala",
            "e7a9556aaf4d595a7b17cb93382f663560b05f0a882d703c19a9a45a49aa0417",
            "evp_4a4dc58f0006",
            "https",
            "low",
            "navigate",
            "no",
            "required",
            "sandbox_allow",
            "scenario-2-3902ce1751",
            "step_1",
            "trust_low_requires_guard",
            "untrusted",
            "v1",
            "valid",
            "web",
            "www",
            "اینترنتی",
            "دیجی",
            "فروشگاه",
            "کالا"
          ],
          "scalar_signals": {
            "success": true,
            "result_key_count": 11,
            "observation_key_count": 9,
            "collection_candidate_count": 5,
            "linkage_point_count": 2,
            "token_count": 41,
            "status": 200,
            "exit_code": null,
            "error_code": null,
            "current_url": "https://www.digikala.com/",
            "page_url": null,
            "url": "https://www.digikala.com/"
          },
          "collection_candidates": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            }
          ],
          "linkage_points": [
            "https://digikala.com",
            "https://www.digikala.com/"
          ],
          "affordance_hints": [
            "linkage",
            "navigate"
          ],
          "raw_fingerprint": "d2f28d541279b765d51cae5a83c1014d55e88c48141facf8bea1eb009171586d"
        },
        "structure_representation": {
          "domain": "web",
          "hierarchy_identifiers": [
            "collection:evidence_pack.artifacts",
            "collection:evidence_pack.policy_evaluation.evidence_refs",
            "collection:evidence_pack.redirect_chain",
            "collection:policy_evaluation.evidence_refs",
            "collection:redirect_chain",
            "observation:blockers",
            "observation:current_url",
            "observation:dom_snapshot_ref",
            "observation:observation_ref",
            "observation:page_signature",
            "observation:process_name",
            "observation:screenshot_ref",
            "observation:visible_ui_refs",
            "observation:window_title",
            "result:current_url",
            "result:effect_fingerprint",
            "result:evidence_pack",
            "result:metadata",
            "result:policy_evaluation",
            "result:redirect_chain",
            "result:sandbox_decision",
            "result:status",
            "result:title",
            "result:trust_resolution",
            "result:url"
          ],
          "collection_candidates": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty",
              "sample_keys": [],
              "homogeneous_ratio": 0.0
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str",
              "sample_keys": [],
              "homogeneous_ratio": 1.0
            }
          ],
          "affinity_scores": {
            "cli_table": 0.0,
            "document_section": 0.0,
            "form": 0.0,
            "json_api": 0.0,
            "list": 0.55,
            "table": 0.1
          },
          "linkage_points": [
            {
              "kind": "url",
              "value": "https://digikala.com",
              "host": "digikala.com",
              "path": "/"
            },
            {
              "kind": "url",
              "value": "https://www.digikala.com/",
              "host": "www.digikala.com",
              "path": "/"
            }
          ],
          "interaction_affordances": [
            {
              "kind": "linkage",
              "label": "linkage",
              "domain": "web"
            },
            {
              "kind": "interaction",
              "label": "navigate",
              "domain": "web"
            }
          ],
          "representation_fingerprint": "f30fd89566bca8ee07026258ba5ce5e5b60f4eddef570d87e96ba0f414be6605",
          "summary": {
            "hierarchy_identifier_count": 25,
            "token_count": 41,
            "collection_count": 5,
            "linkage_count": 2,
            "affordance_count": 2,
            "top_affinity": "list"
          }
        },
        "inferred_schema": {
          "domain": "web",
          "inferred_entity_types": [
            {
              "entity_type": "item",
              "source_path": "evidence_pack.artifacts",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "evidence_pack.policy_evaluation.evidence_refs",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "evidence_pack.redirect_chain",
              "sample_keys": [],
              "confidence": 1.0
            },
            {
              "entity_type": "item",
              "source_path": "policy_evaluation.evidence_refs",
              "sample_keys": [],
              "confidence": 0.0
            },
            {
              "entity_type": "item",
              "source_path": "redirect_chain",
              "sample_keys": [],
              "confidence": 1.0
            }
          ],
          "primary_key_candidates": [
            "path",
            "url"
          ],
          "collection_boundaries": [
            {
              "path": "evidence_pack.artifacts",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "evidence_pack.policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "evidence_pack.redirect_chain",
              "length": 2,
              "item_kind": "str"
            },
            {
              "path": "policy_evaluation.evidence_refs",
              "length": 0,
              "item_kind": "empty"
            },
            {
              "path": "redirect_chain",
              "length": 2,
              "item_kind": "str"
            }
          ],
          "interaction_hypotheses": [],
          "confidence_scores": {
            "entity_model_confidence": 0.4,
            "schema_boundary_confidence": 1.0,
            "interaction_hypothesis_confidence": 0.2
          },
          "domain_hints": [
            "list"
          ],
          "schema_fingerprint": "c84c34d61d64f248d5e13a33df4f12fbbf17dec7bafa372655d32b16cc99c7ec"
        },
        "drift_report": null,
        "pre_action_state": {
          "domain": "web",
          "snapshot_type": "web",
          "state_fingerprint": "9d85f2a3316abfa9c485af47a95f51346abefca39bd3a091d27fc779bae6e42a",
          "primary_signature": "9feedabd80d398a85ad7eaa9e4f7308a418d1283c8141b6d94cb5ff7555d6650",
          "visible_content_hash": "3f0c8eab66950f6f33052fa0ac45124d8213924d51321f9e33449521fccbbe60",
          "affordance_signature": "47cc69335ecab86d73f92e38f89cb20889cc38eebb460e5e85ab1b135cc5ffca",
          "metadata": {
            "stage": "pre_action",
            "visible_ui_ref_count": 0,
            "blocker_count": 0,
            "collection_candidate_count": 0,
            "result_keys": [],
            "observation_keys": [
              "blockers",
              "elements",
              "error",
              "has_captcha",
              "injection_suspected",
              "page_title",
              "page_type",
              "page_url",
              "requires_login",
              "risk_flags",
              "screenshot_ref",
              "source",
              "state",
              "timestamp",
              "trust_boundary"
            ]
          },
          "url": null,
          "title": null,
          "frame_signature": "99f03cb1493f7dec7904d73484a3e89e70c932cace9ce654d64c6bb7b693ecbf",
          "dom_tree_signature": "46efd0a372b885527847978eea0cd17f830411d82780ca2df5cb666fb295c4ec",
          "dom_topology_hash": "3f96d7277e8af223c9acff1060124207f0aa6bf611dfe59905d9668a579003bb",
          "network_signature": "0ffd6abe21441039981566707c0bc7f6deff636d2f08484ffc81956ad30acbd8",
          "network_response_signature": "ec53e543e66002d978ea478938aafd2d78d2cee3ad6e18ce7b845397f4cc60e0"
        },
        "post_action_state": {
          "domain": "web",
          "snapshot_type": "web",
          "state_fingerprint": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
          "primary_signature": "a92c6903fef4a4c28be13a5660ec370f090e168c12add8cd1eae28ed1d1c5b15",
          "visible_content_hash": "af9e914c989ab3d53fa59cb1f73ef01a5c9fe3337d5f507856c34073220d74c1",
          "affordance_signature": "47cc69335ecab86d73f92e38f89cb20889cc38eebb460e5e85ab1b135cc5ffca",
          "metadata": {
            "stage": "post_action",
            "visible_ui_ref_count": 0,
            "blocker_count": 0,
            "collection_candidate_count": 1,
            "result_keys": [
              "current_url",
              "effect_fingerprint",
              "evidence_pack",
              "metadata",
              "policy_evaluation",
              "redirect_chain",
              "sandbox_decision",
              "status",
              "title",
              "trust_resolution",
              "url"
            ],
            "observation_keys": [
              "blockers",
              "current_url",
              "dom_snapshot_ref",
              "observation_ref",
              "page_signature",
              "process_name",
              "screenshot_ref",
              "visible_ui_refs",
              "window_title"
            ]
          },
          "url": "https://www.digikala.com/",
          "title": "فروشگاه اینترنتی دیجی‌کالا",
          "frame_signature": "4a467c3de80e608d88f1e9f3ed3cfffabbd4158d9a541ab317b06c72d313c332",
          "dom_tree_signature": "3a004f06ffd131811514324f58d4990cf14002e08fa70c586428b1f7ebed4df4",
          "dom_topology_hash": "8d096a2639a90dd7006b044b7cc7676f4f2d7adb3da3820e314089c751a897cd",
          "network_signature": "91237e4d50f704baabff9350a00817b5caa8266cc31a2765700ff39be70e7012",
          "network_response_signature": "82222fa18074c691ecbe3bc6580eae6e2b73d139ce6451b8d1d95feecace6027"
        },
        "state_diff_report": {
          "effect_occurred": true,
          "changes": {
            "affordances": {
              "changed": false
            },
            "dom_topology": {
              "changed": true
            },
            "network": {
              "changed": true
            },
            "title": {
              "after": "فروشگاه اینترنتی دیجی‌کالا",
              "before": null,
              "changed": true
            },
            "url": {
              "after": "https://www.digikala.com/",
              "before": null,
              "changed": true
            },
            "visible_content": {
              "changed": true
            }
          },
          "domain_hint": "web",
          "diff_fingerprint": "f0e997e74f0debfbbc940b8136259b39106135f338da58db16a00b8c64a4a988",
          "diff_type": "web",
          "significance_score": 1.0,
          "summary": "web:significant_observable_change",
          "dom_topology_changed": true,
          "network_changed": true,
          "visible_content_changed": true,
          "affordance_changed": false
        },
        "predicted_trajectory_scores": [
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              },
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "57c60bd5f677ed7c3e20453a"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "cd64d658367fa193b99337ac"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              },
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "c6e4b4ff11fb2a4e197b48c5"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "5ae393f84e1ac689e0dd4c4c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "57c60bd5f677ed7c3e20453a"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "869b604ffffd0d8a0eca2b3c"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "brain.verify_product_page",
                "parameters": {},
                "intent": "Verify the opened page matches the exact requested product variant"
              },
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              }
            ],
            "horizon": 3,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 3,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "53153280acd07d4e55e32064"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "5ae393f84e1ac689e0dd4c4c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "a2b4466207109229e9b4730c"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              },
              {
                "kind": "capability",
                "capability": "web.agent",
                "parameters": {
                  "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
                },
                "intent": "Search within the website and open the exact target product page"
              }
            ],
            "horizon": 2,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 2,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                },
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "23e0fcbd1e66eaab021d1d7e"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                },
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "2319bfca21eabd76891d9438"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          },
          {
            "action_sequence": [
              {
                "kind": "capability",
                "capability": "web.navigate",
                "parameters": {
                  "url": "https://digikala.com"
                },
                "intent": "Navigate to the user-requested website"
              }
            ],
            "horizon": 1,
            "score": 0.05,
            "semantic_success_likelihood": 0.5,
            "unified_failure_risk": 0.5,
            "structural_drift_risk": 0.5,
            "environment_effect_score": 0.5,
            "predicted_trajectory": {
              "horizon": 1,
              "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
              "predicted_states": [
                {
                  "domain": "web",
                  "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                  "confidence": 0.0,
                  "latent_key": "1a1cf286705ab66c9232d78c"
                }
              ],
              "predicted_diffs": [
                {
                  "diff_type": "generic",
                  "failure_risk": 0.5,
                  "structural_drift_risk": 0.5,
                  "effect_score": 0.5
                }
              ],
              "predicted_semantic_success_likelihood": 0.5,
              "predicted_failure_risk": 0.5,
              "predicted_effect_score": 0.5,
              "trajectory_fingerprint": "3dbc47e6936b2acc7f77e7e8"
            },
            "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
          }
        ],
        "world_model_delta_summary": {
          "model_version": "phase47.world_model.v1",
          "transition_count": 1,
          "domain_transition_counts": {
            "web": 1
          },
          "action_pattern_count": 1,
          "mean_prediction_similarity": 1.0,
          "recent_prediction_similarity": 1.0,
          "memory_retrieval_count": 1,
          "update_fingerprint": "b1dab85f9e8f1c4ef7e16bb1",
          "notes": [
            "deterministic_transition_frequency_model",
            "advisory_only_no_runtime_policy_change",
            "similar_history_retrieval_available"
          ]
        },
        "adaptive_decision_summary": {
          "enabled": false,
          "mode": "disabled",
          "selected_action": "commit_current_step",
          "reason": "adaptive_model_based_planning_disabled"
        },
        "hierarchical_planning_summary": {
          "enabled": false,
          "mode": "disabled",
          "ranked_hierarchical_path_count": 0,
          "top_hierarchical_path_id": "",
          "top_hierarchical_rank": 0,
          "top_hierarchical_composite_score": 0.0,
          "score_propagation_best_path": null,
          "world_model_planner_api_version": ""
        },
        "simulation_divergence_summary": {
          "prediction_valid": true,
          "prediction_confidence": 0.6,
          "divergence_score": 0.53,
          "divergence_severity": "medium",
          "divergence_reasons": [
            "semantic_mismatch",
            "failure_risk_mismatch",
            "effect_mismatch",
            "drift_mismatch"
          ],
          "predicted_top_path_id": null,
          "predicted_top_hierarchical_rank": null,
          "actual_observation": {
            "semantic_success": true,
            "unified_failure_type": "none",
            "observable_effect_occurred": true,
            "observable_state_diff_significance": 1.0
          },
          "delta_components": {
            "semantic": 0.5,
            "failure": 0.5,
            "effect": 0.5,
            "drift": 0.5
          },
          "world_model_similarity": 1.0,
          "hierarchical_context_present": true,
          "hierarchical_mode": "disabled",
          "hierarchical_best_path": null,
          "recovery_strategy": {
            "enabled": true,
            "enforcement_mode": "advisory",
            "selected_recovery_action": "replan",
            "triggered_thresholds": [
              "retry_with_alternative_divergence"
            ],
            "prediction_valid": true,
            "prediction_confidence": 0.6,
            "divergence_score": 0.53,
            "advisory_only": true,
            "reasons": [
              "selected:replan"
            ]
          },
          "incremental_world_model_update_loop": {
            "update_count": 1,
            "last_transition_count": 1,
            "mean_prediction_similarity": 1.0,
            "recent_prediction_similarity": 1.0,
            "last_divergence_score": 0.53,
            "divergence_streak": 1,
            "max_divergence": 0.53,
            "mean_divergence": 0.53,
            "total_divergence": 0.53
          }
        },
        "multi_view_prediction_summary": null,
        "cross_view_score_summary": null,
        "planner_policy_learning_summary": null,
        "skill_extraction_summary": null,
        "skill_admission_summary": null,
        "skill_retrieval_summary": null,
        "skill_reuse_summary": null,
        "skill_composition_summary": null,
        "api_synthesis_summary": null,
        "learning_signal_fusion_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 300,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "learning_driven_planning_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "decision_changed": false,
            "selected_action": "legacy_plan"
          },
          "diagnostics": {
            "capability": "web.navigate",
            "parameters_fingerprint": "44d838208af674ab",
            "payload_keys": [
              "current_url",
              "effect_fingerprint",
              "evidence_pack",
              "metadata",
              "policy_evaluation",
              "redirect_chain",
              "sandbox_decision",
              "status"
            ]
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "signals": {
            "execution_success": true,
            "observable_effect_occurred": false,
            "semantic_success": true
          },
          "strict_mode": false,
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 700,
            "truncated": true,
            "truncated_fields": [
              "root.diagnostics.payload_keys"
            ]
          },
          "summary_fingerprint": "05a1dc165d4e67d67bccb828",
          "summary_name": "learning_driven_planning_summary",
          "summary_schema_version": "phase53.summary.v1"
        },
        "policy_application_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "applied": false,
            "reason": "phase53_disabled"
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 357,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "skill_influence_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "can_bypass_gates": false,
            "reason": "phase53_disabled",
            "skill_selected": false
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 389,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "world_model_influence_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "reason": "phase53_disabled",
            "used": false
          },
          "diagnostics": {
            "reason": "phase53_learning_driven_planner_disabled"
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 354,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "533a5863d945f6a11739e759",
          "summary_schema_version": "phase53.summary.v1"
        },
        "go_no_go_readiness_summary": {
          "config_fingerprint": "a01410b7e9727a3af7fd199b",
          "decision": {
            "go_no_go": "go",
            "reason": "phase53_runtime_checks_passed"
          },
          "diagnostics": {
            "gate_bypass_detected": false,
            "phase53_enabled": false
          },
          "enabled": false,
          "engine_version": "phase53.learning_driven_planner.v1",
          "mode": "disabled",
          "signals": {
            "capability": "web.navigate",
            "execution_success": true
          },
          "strict_mode": false,
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 500,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "315539704b8bb0073bb0d335",
          "summary_name": "go_no_go_readiness_summary",
          "summary_schema_version": "phase53.summary.v1"
        },
        "state_sufficiency_summary": {
          "assessment": {
            "blocking_reasons": [
              "S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION"
            ],
            "capture_attempt_index": 0,
            "confidence": 0.8,
            "required_signals_present": 2,
            "sufficiency_score": 0.7,
            "verdict": "INSUFFICIENT"
          },
          "config_fingerprint": "08fbf38c551f4f87b896ef53",
          "decision": {
            "action_applied": false,
            "selected_action": "disabled"
          },
          "enabled": false,
          "engine_version": "phase54.state_sufficiency_engine.v1",
          "evaluation_mode": "disabled",
          "profile": "DETAIL_VIEW_READY",
          "rollout_mode": "disabled",
          "summary_compaction": {
            "max_bytes": 2048,
            "serialized_bytes": 584,
            "truncated": true,
            "truncated_fields": [
              "root.signals",
              "size_budget"
            ]
          },
          "summary_fingerprint": "786ae5b8bba53002aa9525ab",
          "summary_schema_version": "phase54.state_sufficiency.summary.v1"
        },
        "observation_fabric_summary": {
          "bundle_fingerprint": "41bf63300bcd3e77e09fb938",
          "bundle_id": "obs_41bf63300bcd3e77e09fb938",
          "capture": {
            "attempt_index": 0,
            "capture_sequence_index": 0,
            "capture_timestamp": "2026-02-25T23:11:43.965294+00:00",
            "repeated_capture_used": false
          },
          "capture_policy_fingerprint": "5f72bdc53a5934a89527fdcd",
          "channel_count": 3,
          "channel_set": [
            "web_navigation_state",
            "web_dom",
            "web_network_summary"
          ],
          "channels": [
            {
              "channel_fingerprint": "c5828ac97738dcca77c53c28",
              "channel_type": "web_navigation_state",
              "signal_count": 5,
              "signals": {
                "active_url_stable": null,
                "current_url": "https://www.digikala.com/",
                "observation_age_ms": null,
                "title": "فروشگاه اینترنتی دیجی کالا",
                "title_stable": null
              },
              "truncated": false
            },
            {
              "channel_fingerprint": "b76c0dc7a28024233e118027",
              "channel_type": "web_dom",
              "signal_count": 6,
              "signals": {
                "dom_mutation_rate": null,
                "link_count": null,
                "repeated_capture_consistency": null,
                "result_count": null,
                "skeleton_count": null,
                "target_keyword_presence": null
              },
              "truncated": false
            },
            {
              "channel_fingerprint": "5841dc208d4a6aac2c4297d3",
              "channel_type": "web_network_summary",
              "signal_count": 2,
              "signals": {
                "network_quiet_window_ms": null,
                "status_code": null
              },
              "truncated": false
            }
          ],
          "enabled": false,
          "engine_version": "phase55.observation_fabric_engine.v1",
          "environment_family": "web",
          "redaction_mode": "standard",
          "rollout_mode": "disabled",
          "signal_values": {
            "active_url_stable": null,
            "current_url": "https://www.digikala.com/",
            "dom_mutation_rate": null,
            "link_count": null,
            "network_quiet_window_ms": null,
            "observation_age_ms": null,
            "repeated_capture_consistency": null,
            "result_count": null,
            "skeleton_count": null,
            "status_code": null,
            "target_keyword_presence": null,
            "title": "فروشگاه اینترنتی دیجی کالا",
            "title_stable": null
          },
          "stability": {
            "changed_keys": [],
            "comparison_fingerprint": "fd6f6a091ef3a12f6c95f949",
            "consistency_score": 1.0,
            "convergence_verdict": "single_capture",
            "repeated_capture_count": 1,
            "stabilization_window_ms": 0,
            "stable_keys": [
              "adaptive_decision_summary",
              "api_synthesis_summary",
              "blockers",
              "capability",
              "cross_view_score_summary",
              "current_url",
              "decision_context_summary",
              "drift_report",
              "effect_fingerprint",
              "elements",
              "error",
              "evidence_bundle_ref",
              "evidence_pack",
              "execution_success",
              "go_no_go_readiness_summary",
              "has_captcha",
              "hierarchical_planning_summary",
              "inferred_schema",
              "injection_suspected",
              "learning_driven_planning_summary",
              "learning_effect_record",
              "learning_signal_fusion_summary",
              "metadata",
              "multi_view_prediction_summary",
              "observation_fabric_summary",
              "page_title",
              "page_type",
              "page_url",
              "parameters",
              "planner_policy_learning_summary",
              "policy_application_summary",
              "policy_evaluation",
              "post_action_state",
              "pre_action_state",
              "predicted_trajectory_scores",
              "producer_compliance_summary",
              "redirect_chain",
              "requires_login",
              "risk_flags",
              "root_cause_features",
              "sandbox_decision",
              "screenshot_ref",
              "semantic_reason",
              "semantic_score",
              "semantic_success",
              "simulation_divergence_summary",
              "skill_admission_summary",
              "skill_composition_summary",
              "skill_extraction_summary",
              "skill_influence_summary",
              "skill_retrieval_summary",
              "skill_reuse_summary",
              "source",
              "state",
              "state_diff_report",
              "state_sufficiency_summary",
              "status",
              "structure_representation",
              "structured_observation",
              "structured_outcome_summary",
              "teacher_critique_consumption",
              "teacher_trigger_summary",
              "timestamp",
              "title",
              {
                "_truncated": true,
                "omitted": 1
              }
            ],
            "unstable_keys": []
          },
          "summary_compaction": {
            "max_bytes": 4096,
            "serialized_bytes": 3553,
            "truncated": false,
            "truncated_fields": []
          },
          "summary_fingerprint": "f8d1c9f7fd40d8c4a6bc6616",
          "summary_schema_version": "phase55.observation_fabric.summary.v1",
          "truncation": {
            "channel_cap": 12,
            "payload_max_bytes": 4096,
            "signal_cap": 24
          }
        },
        "evidence_bundle_ref": {
          "evidence_bundle_id": "evb_09943e2d44698047",
          "execution_id": "exec_9c4d1b79987b",
          "step_id": "step_1",
          "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
          "run_id": "scenario-2-3902ce1751",
          "domain": "web",
          "capability": "web.navigate",
          "capture_stage": "hand_execution_completed",
          "producer": "hand.web",
          "artifact_paths": [
            "evidence_pack.json",
            "observation_summary.json",
            "result_payload_compact.json"
          ],
          "artifact_hashes": {
            "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
            "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
            "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
          },
          "artifact_types": {
            "evidence_pack.json": "json",
            "observation_summary.json": "json",
            "result_payload_compact.json": "json"
          },
          "created_at": "2026-02-25T23:11:43.934416Z",
          "redaction_status": "not_applied",
          "evidence_quality_score": 0.8
        },
        "decision_context_summary": {
          "decision_id": "dec_32a8f344d2a82de9",
          "decision_type": "tool_choice",
          "inputs_summary": {
            "capability": "web.navigate",
            "domain": "job_apply",
            "attempt": 1,
            "evidence_level": "basic",
            "parameter_keys": [
              "url"
            ],
            "runtime_url_present": true,
            "policy_decision": "allow",
            "sandbox_allowed": true,
            "result_status": "completed"
          },
          "selected_option": "web.navigate",
          "selection_confidence": 0.85,
          "selection_reason_codes": [
            "allow_default",
            "sandbox_allow",
            "trust_low_requires_guard"
          ],
          "alternatives_count": 0,
          "top_alternatives": [],
          "fallback_used": false,
          "fallback_reason": null,
          "score_breakdown_ref": null,
          "evidence_bundle_ref": {
            "evidence_bundle_id": "evb_09943e2d44698047",
            "execution_id": "exec_9c4d1b79987b",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "run_id": "scenario-2-3902ce1751",
            "domain": "web",
            "capability": "web.navigate",
            "capture_stage": "hand_execution_completed",
            "producer": "hand.web",
            "artifact_paths": [
              "evidence_pack.json",
              "observation_summary.json",
              "result_payload_compact.json"
            ],
            "artifact_hashes": {
              "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
              "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
              "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
            },
            "artifact_types": {
              "evidence_pack.json": "json",
              "observation_summary.json": "json",
              "result_payload_compact.json": "json"
            },
            "created_at": "2026-02-25T23:11:43.934416Z",
            "redaction_status": "not_applied",
            "evidence_quality_score": 0.8
          }
        },
        "root_cause_features": {
          "failure_stage": "completed",
          "failure_type": "none",
          "failure_subtype": null,
          "deterministic_vs_nondeterministic": "n/a",
          "readiness_state": "web_runtime_url_present",
          "effect_observed": true,
          "preconditions_missing": [],
          "root_cause_hypotheses": [
            "Producer execution completed successfully."
          ],
          "missing_evidence_flags": [],
          "classification_confidence": 0.9,
          "domain_facet": {
            "domain": "web",
            "runtime_url": "https://www.digikala.com/",
            "runtime_host": "www.digikala.com",
            "policy_decision": "allow",
            "sandbox_allowed": true
          },
          "tool_facet": {
            "capability": "web.navigate",
            "producer": "hand.web",
            "status": "completed",
            "error_category": null
          },
          "ui_state_facet": {
            "screenshot_ref_present": false,
            "visible_ui_refs_count": 0
          },
          "network_facet": {
            "category": null
          }
        },
        "teacher_trigger_summary": {
          "should_trigger": false,
          "trigger_reason_codes": [],
          "selected_trigger_reason": null,
          "suppressed_by_backoff": false,
          "suppressed_by_run_limit": false,
          "confidence": 0.0,
          "diagnostics": {
            "selection_confidence": 0.85,
            "decision_confidence": 0.85,
            "same_typed_failure_repeat_count": 0,
            "same_error_signature_repeat_count": 0,
            "state_sufficiency_verdict": null,
            "state_sufficiency_insufficient_streak": 0,
            "effect_observed": true,
            "action_expected_to_change_state": true,
            "root_cause_classification_confidence": 0.9,
            "retries_exhausted_soon": false
          },
          "trigger_event_id": "ttrg_9d83eb0bb0838c6b",
          "evidence_bundle_refs": [
            {
              "evidence_bundle_id": "evb_09943e2d44698047",
              "execution_id": "exec_9c4d1b79987b",
              "step_id": "step_1",
              "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
              "run_id": "scenario-2-3902ce1751",
              "domain": "web",
              "capability": "web.navigate",
              "capture_stage": "hand_execution_completed",
              "producer": "hand.web",
              "artifact_paths": [
                "evidence_pack.json",
                "observation_summary.json",
                "result_payload_compact.json"
              ],
              "artifact_hashes": {
                "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
                "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
                "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
              },
              "artifact_types": {
                "evidence_pack.json": "json",
                "observation_summary.json": "json",
                "result_payload_compact.json": "json"
              },
              "created_at": "2026-02-25T23:11:43.934416Z",
              "redaction_status": "not_applied",
              "evidence_quality_score": 0.8
            }
          ],
          "decision_ids": [
            "dec_32a8f344d2a82de9"
          ],
          "teacher_request_id": null,
          "teacher_critique_id": null,
          "judge_verdict_id": null
        },
        "teacher_critique_consumption": null,
        "learning_effect_record": null,
        "producer_compliance_summary": {
          "producer_name": "hand.web",
          "contract_version": "learning_plane.v1",
          "supports_evidence_bundle_ref": true,
          "supports_decision_context_summary": true,
          "supports_root_cause_features": true,
          "supports_teacher_trigger_trace": true,
          "supports_learning_effect_trace": false,
          "compliance_score": 0.925,
          "notes": [
            "learning_effect_trace_not_supported"
          ]
        }
      },
      "error": null,
      "retry_count": 0,
      "duration_ms": 9306,
      "safety_decision": null,
      "risk_level": null,
      "screenshot_ref": null,
      "observation_ref": null,
      "unified_failure_type": "none",
      "drift_report": null,
      "state_diff_report": {
        "effect_occurred": true,
        "changes": {
          "affordances": {
            "changed": false
          },
          "dom_topology": {
            "changed": true
          },
          "network": {
            "changed": true
          },
          "title": {
            "after": "فروشگاه اینترنتی دیجی‌کالا",
            "before": null,
            "changed": true
          },
          "url": {
            "after": "https://www.digikala.com/",
            "before": null,
            "changed": true
          },
          "visible_content": {
            "changed": true
          }
        },
        "domain_hint": "web",
        "diff_fingerprint": "f0e997e74f0debfbbc940b8136259b39106135f338da58db16a00b8c64a4a988",
        "diff_type": "web",
        "significance_score": 1.0,
        "summary": "web:significant_observable_change"
      },
      "predicted_trajectory_scores": [
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            },
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "57c60bd5f677ed7c3e20453a"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "cd64d658367fa193b99337ac"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            },
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "c6e4b4ff11fb2a4e197b48c5"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "5ae393f84e1ac689e0dd4c4c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "57c60bd5f677ed7c3e20453a"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "869b604ffffd0d8a0eca2b3c"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "brain.verify_product_page",
              "parameters": {},
              "intent": "Verify the opened page matches the exact requested product variant"
            },
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            }
          ],
          "horizon": 3,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 3,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "53153280acd07d4e55e32064"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "5ae393f84e1ac689e0dd4c4c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "a2b4466207109229e9b4730c"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            },
            {
              "kind": "capability",
              "capability": "web.agent",
              "parameters": {
                "instruction": "Use the website's navigation/search to open the exact product page described in the goal below.\nGOAL:\nلطفا برو توی سایت www.digikala.com و دقیقا برای محصول \"گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام\" تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن.\n\nDo not extract sellers yet. If multiple variants exist, choose the exact match."
              },
              "intent": "Search within the website and open the exact target product page"
            }
          ],
          "horizon": 2,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 2,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              },
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "23e0fcbd1e66eaab021d1d7e"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              },
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "2319bfca21eabd76891d9438"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        },
        {
          "action_sequence": [
            {
              "kind": "capability",
              "capability": "web.navigate",
              "parameters": {
                "url": "https://digikala.com"
              },
              "intent": "Navigate to the user-requested website"
            }
          ],
          "horizon": 1,
          "score": 0.05,
          "semantic_success_likelihood": 0.5,
          "unified_failure_risk": 0.5,
          "structural_drift_risk": 0.5,
          "environment_effect_score": 0.5,
          "predicted_trajectory": {
            "horizon": 1,
            "initial_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
            "predicted_states": [
              {
                "domain": "web",
                "predicted_state_signature": "f1c84bd29fad4c011d13efc036780985eed609cc2ed81cb919db1d0c77ad5906",
                "confidence": 0.0,
                "latent_key": "1a1cf286705ab66c9232d78c"
              }
            ],
            "predicted_diffs": [
              {
                "diff_type": "generic",
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5
              }
            ],
            "predicted_semantic_success_likelihood": 0.5,
            "predicted_failure_risk": 0.5,
            "predicted_effect_score": 0.5,
            "trajectory_fingerprint": "3dbc47e6936b2acc7f77e7e8"
          },
          "rationale": "semantic=0.500, failure_risk=0.500, drift_risk=0.500, effect=0.500"
        }
      ],
      "world_model_delta_summary": {
        "model_version": "phase47.world_model.v1",
        "transition_count": 1,
        "domain_transition_counts": {
          "web": 1
        },
        "action_pattern_count": 1,
        "mean_prediction_similarity": 1.0,
        "recent_prediction_similarity": 1.0,
        "memory_retrieval_count": 1,
        "update_fingerprint": "b1dab85f9e8f1c4ef7e16bb1",
        "notes": [
          "deterministic_transition_frequency_model",
          "advisory_only_no_runtime_policy_change",
          "similar_history_retrieval_available"
        ]
      },
      "adaptive_decision_summary": {
        "enabled": false,
        "mode": "disabled",
        "selected_action": "commit_current_step",
        "reason": "adaptive_model_based_planning_disabled"
      },
      "hierarchical_planning_summary": {
        "enabled": false,
        "mode": "disabled",
        "ranked_hierarchical_path_count": 0,
        "top_hierarchical_path_id": "",
        "top_hierarchical_rank": 0,
        "top_hierarchical_composite_score": 0.0,
        "score_propagation_best_path": null,
        "world_model_planner_api_version": ""
      },
      "simulation_divergence_summary": {
        "prediction_valid": true,
        "prediction_confidence": 0.6,
        "divergence_score": 0.53,
        "divergence_severity": "medium",
        "divergence_reasons": [
          "semantic_mismatch",
          "failure_risk_mismatch",
          "effect_mismatch",
          "drift_mismatch"
        ],
        "predicted_top_path_id": null,
        "predicted_top_hierarchical_rank": null,
        "actual_observation": {
          "semantic_success": true,
          "unified_failure_type": "none",
          "observable_effect_occurred": true,
          "observable_state_diff_significance": 1.0
        },
        "delta_components": {
          "semantic": 0.5,
          "failure": 0.5,
          "effect": 0.5,
          "drift": 0.5
        },
        "world_model_similarity": 1.0,
        "hierarchical_context_present": true,
        "hierarchical_mode": "disabled",
        "hierarchical_best_path": null,
        "recovery_strategy": {
          "enabled": true,
          "enforcement_mode": "advisory",
          "selected_recovery_action": "replan",
          "triggered_thresholds": [
            "retry_with_alternative_divergence"
          ],
          "prediction_valid": true,
          "prediction_confidence": 0.6,
          "divergence_score": 0.53,
          "advisory_only": true,
          "reasons": [
            "selected:replan"
          ]
        },
        "incremental_world_model_update_loop": {
          "update_count": 1,
          "last_transition_count": 1,
          "mean_prediction_similarity": 1.0,
          "recent_prediction_similarity": 1.0,
          "last_divergence_score": 0.53,
          "divergence_streak": 1,
          "max_divergence": 0.53,
          "mean_divergence": 0.53,
          "total_divergence": 0.53
        }
      },
      "multi_view_prediction_summary": null,
      "cross_view_score_summary": null,
      "planner_policy_learning_summary": null,
      "skill_extraction_summary": null,
      "skill_admission_summary": null,
      "skill_retrieval_summary": null,
      "skill_reuse_summary": null,
      "skill_composition_summary": null,
      "api_synthesis_summary": null,
      "learning_signal_fusion_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 300,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "learning_driven_planning_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "decision_changed": false,
          "selected_action": "legacy_plan"
        },
        "diagnostics": {
          "capability": "web.navigate",
          "parameters_fingerprint": "44d838208af674ab",
          "payload_keys": [
            "current_url",
            "effect_fingerprint",
            "evidence_pack",
            "metadata",
            "policy_evaluation",
            "redirect_chain",
            "sandbox_decision",
            "status"
          ]
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "signals": {
          "execution_success": true,
          "observable_effect_occurred": false,
          "semantic_success": true
        },
        "strict_mode": false,
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 700,
          "truncated": true,
          "truncated_fields": [
            "root.diagnostics.payload_keys"
          ]
        },
        "summary_fingerprint": "05a1dc165d4e67d67bccb828",
        "summary_name": "learning_driven_planning_summary",
        "summary_schema_version": "phase53.summary.v1"
      },
      "policy_application_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "applied": false,
          "reason": "phase53_disabled"
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 357,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "skill_influence_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "can_bypass_gates": false,
          "reason": "phase53_disabled",
          "skill_selected": false
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 389,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "world_model_influence_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "reason": "phase53_disabled",
          "used": false
        },
        "diagnostics": {
          "reason": "phase53_learning_driven_planner_disabled"
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 354,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "533a5863d945f6a11739e759",
        "summary_schema_version": "phase53.summary.v1"
      },
      "go_no_go_readiness_summary": {
        "config_fingerprint": "a01410b7e9727a3af7fd199b",
        "decision": {
          "go_no_go": "go",
          "reason": "phase53_runtime_checks_passed"
        },
        "diagnostics": {
          "gate_bypass_detected": false,
          "phase53_enabled": false
        },
        "enabled": false,
        "engine_version": "phase53.learning_driven_planner.v1",
        "mode": "disabled",
        "signals": {
          "capability": "web.navigate",
          "execution_success": true
        },
        "strict_mode": false,
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 500,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "315539704b8bb0073bb0d335",
        "summary_name": "go_no_go_readiness_summary",
        "summary_schema_version": "phase53.summary.v1"
      },
      "state_sufficiency_summary": {
        "assessment": {
          "blocking_reasons": [
            "S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION"
          ],
          "capture_attempt_index": 0,
          "confidence": 0.8,
          "required_signals_present": 2,
          "sufficiency_score": 0.7,
          "verdict": "INSUFFICIENT"
        },
        "config_fingerprint": "08fbf38c551f4f87b896ef53",
        "decision": {
          "action_applied": false,
          "selected_action": "disabled"
        },
        "enabled": false,
        "engine_version": "phase54.state_sufficiency_engine.v1",
        "evaluation_mode": "disabled",
        "profile": "DETAIL_VIEW_READY",
        "rollout_mode": "disabled",
        "summary_compaction": {
          "max_bytes": 2048,
          "serialized_bytes": 584,
          "truncated": true,
          "truncated_fields": [
            "root.signals",
            "size_budget"
          ]
        },
        "summary_fingerprint": "786ae5b8bba53002aa9525ab",
        "summary_schema_version": "phase54.state_sufficiency.summary.v1"
      },
      "observation_fabric_summary": {
        "bundle_fingerprint": "41bf63300bcd3e77e09fb938",
        "bundle_id": "obs_41bf63300bcd3e77e09fb938",
        "capture": {
          "attempt_index": 0,
          "capture_sequence_index": 0,
          "capture_timestamp": "2026-02-25T23:11:43.965294+00:00",
          "repeated_capture_used": false
        },
        "capture_policy_fingerprint": "5f72bdc53a5934a89527fdcd",
        "channel_count": 3,
        "channel_set": [
          "web_navigation_state",
          "web_dom",
          "web_network_summary"
        ],
        "channels": [
          {
            "channel_fingerprint": "c5828ac97738dcca77c53c28",
            "channel_type": "web_navigation_state",
            "signal_count": 5,
            "signals": {
              "active_url_stable": null,
              "current_url": "https://www.digikala.com/",
              "observation_age_ms": null,
              "title": "فروشگاه اینترنتی دیجی کالا",
              "title_stable": null
            },
            "truncated": false
          },
          {
            "channel_fingerprint": "b76c0dc7a28024233e118027",
            "channel_type": "web_dom",
            "signal_count": 6,
            "signals": {
              "dom_mutation_rate": null,
              "link_count": null,
              "repeated_capture_consistency": null,
              "result_count": null,
              "skeleton_count": null,
              "target_keyword_presence": null
            },
            "truncated": false
          },
          {
            "channel_fingerprint": "5841dc208d4a6aac2c4297d3",
            "channel_type": "web_network_summary",
            "signal_count": 2,
            "signals": {
              "network_quiet_window_ms": null,
              "status_code": null
            },
            "truncated": false
          }
        ],
        "enabled": false,
        "engine_version": "phase55.observation_fabric_engine.v1",
        "environment_family": "web",
        "redaction_mode": "standard",
        "rollout_mode": "disabled",
        "signal_values": {
          "active_url_stable": null,
          "current_url": "https://www.digikala.com/",
          "dom_mutation_rate": null,
          "link_count": null,
          "network_quiet_window_ms": null,
          "observation_age_ms": null,
          "repeated_capture_consistency": null,
          "result_count": null,
          "skeleton_count": null,
          "status_code": null,
          "target_keyword_presence": null,
          "title": "فروشگاه اینترنتی دیجی کالا",
          "title_stable": null
        },
        "stability": {
          "changed_keys": [],
          "comparison_fingerprint": "fd6f6a091ef3a12f6c95f949",
          "consistency_score": 1.0,
          "convergence_verdict": "single_capture",
          "repeated_capture_count": 1,
          "stabilization_window_ms": 0,
          "stable_keys": [
            "adaptive_decision_summary",
            "api_synthesis_summary",
            "blockers",
            "capability",
            "cross_view_score_summary",
            "current_url",
            "decision_context_summary",
            "drift_report",
            "effect_fingerprint",
            "elements",
            "error",
            "evidence_bundle_ref",
            "evidence_pack",
            "execution_success",
            "go_no_go_readiness_summary",
            "has_captcha",
            "hierarchical_planning_summary",
            "inferred_schema",
            "injection_suspected",
            "learning_driven_planning_summary",
            "learning_effect_record",
            "learning_signal_fusion_summary",
            "metadata",
            "multi_view_prediction_summary",
            "observation_fabric_summary",
            "page_title",
            "page_type",
            "page_url",
            "parameters",
            "planner_policy_learning_summary",
            "policy_application_summary",
            "policy_evaluation",
            "post_action_state",
            "pre_action_state",
            "predicted_trajectory_scores",
            "producer_compliance_summary",
            "redirect_chain",
            "requires_login",
            "risk_flags",
            "root_cause_features",
            "sandbox_decision",
            "screenshot_ref",
            "semantic_reason",
            "semantic_score",
            "semantic_success",
            "simulation_divergence_summary",
            "skill_admission_summary",
            "skill_composition_summary",
            "skill_extraction_summary",
            "skill_influence_summary",
            "skill_retrieval_summary",
            "skill_reuse_summary",
            "source",
            "state",
            "state_diff_report",
            "state_sufficiency_summary",
            "status",
            "structure_representation",
            "structured_observation",
            "structured_outcome_summary",
            "teacher_critique_consumption",
            "teacher_trigger_summary",
            "timestamp",
            "title",
            {
              "_truncated": true,
              "omitted": 1
            }
          ],
          "unstable_keys": []
        },
        "summary_compaction": {
          "max_bytes": 4096,
          "serialized_bytes": 3553,
          "truncated": false,
          "truncated_fields": []
        },
        "summary_fingerprint": "f8d1c9f7fd40d8c4a6bc6616",
        "summary_schema_version": "phase55.observation_fabric.summary.v1",
        "truncation": {
          "channel_cap": 12,
          "payload_max_bytes": 4096,
          "signal_cap": 24
        }
      },
      "evidence_bundle_ref": null,
      "decision_context_summary": null,
      "root_cause_features": null,
      "teacher_trigger_summary": {
        "should_trigger": false,
        "trigger_reason_codes": [],
        "selected_trigger_reason": null,
        "suppressed_by_backoff": false,
        "suppressed_by_run_limit": false,
        "confidence": 0.0,
        "diagnostics": {
          "selection_confidence": 0.85,
          "decision_confidence": 0.85,
          "same_typed_failure_repeat_count": 0,
          "same_error_signature_repeat_count": 0,
          "state_sufficiency_verdict": null,
          "state_sufficiency_insufficient_streak": 0,
          "effect_observed": true,
          "action_expected_to_change_state": true,
          "root_cause_classification_confidence": 0.9,
          "retries_exhausted_soon": false
        },
        "trigger_event_id": "ttrg_9d83eb0bb0838c6b",
        "evidence_bundle_refs": [
          {
            "evidence_bundle_id": "evb_09943e2d44698047",
            "execution_id": "exec_9c4d1b79987b",
            "step_id": "step_1",
            "trace_id": "b4ef1e8f-1048-4f99-9668-6c8e8f590eb6",
            "run_id": "scenario-2-3902ce1751",
            "domain": "web",
            "capability": "web.navigate",
            "capture_stage": "hand_execution_completed",
            "producer": "hand.web",
            "artifact_paths": [
              "evidence_pack.json",
              "observation_summary.json",
              "result_payload_compact.json"
            ],
            "artifact_hashes": {
              "evidence_pack.json": "dcdab6a131ad8d8712106ac5c6dc867b4d4cd5fd18df01fdae2d07628d711be0",
              "observation_summary.json": "48b7b4679e4957d469766d39bb195f018824678649e8ecee31bf8f24e72d825f",
              "result_payload_compact.json": "251032a56561ce37ede89d39b662b20f4aa48ad9bdc876cb98cbb26821fd05a7"
            },
            "artifact_types": {
              "evidence_pack.json": "json",
              "observation_summary.json": "json",
              "result_payload_compact.json": "json"
            },
            "created_at": "2026-02-25T23:11:43.934416Z",
            "redaction_status": "not_applied",
            "evidence_quality_score": 0.8
          }
        ],
        "decision_ids": [
          "dec_32a8f344d2a82de9"
        ],
        "teacher_request_id": null,
        "teacher_critique_id": null,
        "judge_verdict_id": null
      },
      "teacher_critique_consumption": null,
      "learning_effect_record": null,
      "producer_compliance_summary": {
        "producer_name": "hand.web",
        "contract_version": "learning_plane.v1",
        "supports_evidence_bundle_ref": true,
        "supports_decision_context_summary": true,
        "supports_root_cause_features": true,
        "supports_teacher_trigger_trace": true,
        "supports_learning_effect_trace": false,
        "compliance_score": 0.925,
        "notes": [
          "learning_effect_trace_not_supported"
        ]
      }
    },
    "first_failed_attempt": {
      "attempt": 2,
      "capability": "web.agent",
      "success": false,
      "error": "phase7_test_web_agent_bridge_no_rows",
      "row_gain": 0,
      "total_rows": 0,
      "url": "https://www.digikala.com/product/dkp-20519609/%DA%AF%D9%88%D8%B4%DB%8C-%D9%85%D9%88%D8%A8%D8%A7%DB%8C%D9%84-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF-%D9%85%D8%AF%D9%84-galaxy-a17-4g-%D8%AF%D9%88-%D8%B3%DB%8C%D9%85-%DA%A9%D8%A7%D8%B1%D8%AA-%D8%B8%D8%B1%D9%81%DB%8C%D8%AA-256-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88-%D8%B1%D9%85-8-%DA%AF%DB%8C%DA%AF%D8%A7%D8%A8%D8%A7%DB%8C%D8%AA-%D9%88%DB%8C%D8%AA%D9%86%D8%A7%D9%85-%D8%A8%D9%87-%D9%87%D9%85%D8%B1%D8%A7%D9%87-%D8%B4%D8%A7%D8%B1%DA%98%D8%B1-25-%D9%88%D8%A7%D8%AA-%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%DA%AF/",
      "duration_ms": 201435
    }
  }
]
```
