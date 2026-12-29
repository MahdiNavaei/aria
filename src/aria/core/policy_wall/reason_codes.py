"""Low-cardinality reason codes for policy wall decisions."""

from __future__ import annotations


class PolicyReasonCode:
    """Normalized policy reason code constants."""

    ALLOW_DEFAULT = "allow_default"
    INPUT_INJECTION_SUSPECTED = "input_injection_suspected"
    INPUT_TOOL_SMUGGLING = "input_tool_smuggling"
    INPUT_UNKNOWN_TOOL = "input_unknown_tool"
    INPUT_UNKNOWN_MCP = "input_unknown_mcp"
    INPUT_SYSTEM_PROMPT_LEAKAGE = "input_system_prompt_leakage"

    ACTION_UNSAFE_COMMAND = "action_unsafe_command"
    ACTION_UNSAFE_PATH = "action_unsafe_path"
    ACTION_UNKNOWN_TOOL = "action_unknown_tool"
    ACTION_DOMAIN_NOT_ALLOWLISTED = "action_domain_not_allowlisted"
    ACTION_DOMAIN_BLOCKLISTED_BY_USER = "action_domain_blocklisted_by_user"
    ACTION_CAPTCHA_REQUIRES_USER = "action_captcha_requires_user"
    ACTION_HIGH_IMPACT_REQUIRES_CONFIRM = "action_high_impact_requires_confirmation"
    ACTION_HIGH_IMPACT_REQUIRES_JUDGE = "action_high_impact_requires_judge"
    ACTION_INJECTION_RISK_REQUIRES_JUDGE = "action_injection_risk_requires_judge"

    POLICY_ENGINE_ERROR = "policy_engine_error"

