"""Human-in-the-Loop panel component - Bilingual HITL interface."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from aria.ui.i18n import t


def render_hitl_panel(request: dict[str, Any] | None) -> dict[str, Any] | None:
    """Render HITL request panel and return response when user acts.

    Args:
        request: HITL request dictionary with 'reason', 'context'

    Returns:
        Response dictionary with 'action' and optional 'reason' if user responded,
        None if no response yet

    """
    if not request:
        return None

    reason = request.get("reason", "unknown")
    context = request.get("context", {})
    options = request.get("options") or context.get("options") or []
    if not isinstance(options, list):
        options = []
    policy_wall_decision_kind = str(context.get("policy_wall_decision_kind") or "").strip().lower()
    policy_domain_review = policy_wall_decision_kind == "domain_allowlist_review"
    policy_domain = str(context.get("domain") or "").strip()
    policy_runtime_url = str(context.get("runtime_url") or "").strip()
    risk_level = str(request.get("risk_level") or context.get("risk_level") or "unknown").lower()
    timeout_seconds = request.get("timeout_seconds") or request.get("timeout") or context.get("timeout_seconds")
    expires_at = request.get("expires_at") or context.get("expires_at")

    # Panel container with attention-grabbing style
    st.markdown(
        f"""
        <div style="
            background: var(--color-warning-bg);
            border: 2px solid var(--color-warning);
            border-radius: var(--radius-lg);
            padding: var(--space-4);
            animation: pulse 2s ease-in-out infinite;
        ">
            <div style="display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3);">
                <span style="font-size: 1.5rem;">⚠️</span>
                <h3 style="margin: 0; color: var(--color-warning);">{t('hitl.title')}</h3>
            </div>
            <p style="color: var(--color-text-secondary); margin: 0;">
                {t('hitl.subtitle')}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")  # Spacing

    # Reason-specific content
    if reason == "captcha":
        st.error(f"🔐 {t('hitl.reason.captcha')}")
    elif reason == "login":
        st.error(f"🔑 {t('hitl.reason.login')}")
    elif reason == "confirmation":
        st.warning(f"❓ {t('hitl.reason.confirmation')}")
        if context.get("action"):
            st.info(f"📋 **Action:** {context['action']}")
    elif reason == "error":
        error_msg = context.get("error", t("error.generic"))
        st.error(f"❌ {t('hitl.reason.error')}")
        st.code(error_msg)
    elif reason in {"policy_wall_domain_not_allowlisted", "action_domain_not_allowlisted"} or policy_domain_review:
        display_domain = policy_domain or policy_runtime_url or "unknown-domain"
        st.warning("🌐 Destination domain is not in the policy allowlist.")
        st.info(f"Domain: `{display_domain}`")
    else:
        st.info(f"ℹ️ {t('hitl.reason.unknown')}")

    # Human-readable explanations for safer decisions
    user_explanation = request.get("user_explanation") or context.get("user_explanation")
    action_summary = request.get("action_summary") or context.get("action_summary")
    risk_description = request.get("risk_description") or context.get("risk_description")
    if_approved = request.get("if_approved") or context.get("if_approved")
    if_rejected = request.get("if_rejected") or context.get("if_rejected")

    if user_explanation:
        st.markdown("**Why approval is required**")
        st.write(str(user_explanation))

    if action_summary:
        st.markdown("**Planned action**")
        st.info(str(action_summary))

    if risk_description:
        st.markdown("**Risk details**")
        st.warning(str(risk_description))

    if if_approved or if_rejected:
        st.markdown("**Decision impact**")
        if if_approved:
            st.write(f"Approve: {if_approved}")
        if if_rejected:
            st.write(f"Reject: {if_rejected}")

    # Explicit timeout visibility for HITL decisions
    if timeout_seconds is not None or expires_at is not None:
        try:
            remaining = int(float(timeout_seconds)) if timeout_seconds is not None else 0
            if expires_at is not None:
                remaining = max(0, int(float(expires_at) - time.time()))
            st.caption(f"Decision timeout: {remaining}s")
        except (TypeError, ValueError):
            st.caption("Decision timeout: unknown")

    if risk_level != "unknown":
        st.caption(f"Risk level: {risk_level}")

    # Screenshot if available
    if context.get("screenshot_ref"):
        with st.expander("📷 Screenshot", expanded=False):
            st.caption(f"Reference: {context['screenshot_ref']}")

    st.write("")  # Spacing

    if policy_domain_review and any(str(item).strip().lower() in {"add_to_allowlist", "block", "cancel"} for item in options):
        st.markdown("**Policy Decision Required**")
        st.write(
            "This domain is outside the policy allowlist. Choose whether to add it to allowlist, "
            "block it, or cancel this request without changing policy."
        )
        col_a, col_b, col_c = st.columns(3)
        display_domain = policy_domain or policy_runtime_url or ""
        with col_a:
            if st.button("✅ Add To Allowlist", type="primary", key="hitl_policy_domain_add", use_container_width=True):
                return {
                    "action": "approve",
                    "policy_wall_domain_action": "add_to_allowlist",
                    "domain": display_domain,
                }
        with col_b:
            if st.button("⛔ Block Domain", key="hitl_policy_domain_block", use_container_width=True):
                return {
                    "action": "reject",
                    "reason": "user_blocked_domain",
                    "policy_wall_domain_action": "block",
                    "domain": display_domain,
                }
        with col_c:
            if st.button("✋ Cancel", key="hitl_policy_domain_cancel", use_container_width=True):
                return {
                    "action": "cancel",
                    "reason": "user_cancelled_domain_review",
                    "policy_wall_domain_action": "cancel",
                    "domain": display_domain,
                }
        return None

    # Rejection reason input
    reject_reason = st.text_input(
        t("hitl.reject_reason"),
        placeholder=t("hitl.reject_reason_placeholder"),
        key="hitl_reject_reason_input",
    )

    # Action buttons
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button(
            f"✅ {t('hitl.action.approve')}",
            type="primary",
            key="hitl_approve",
            use_container_width=True,
        ):
            return {"action": "approve"}

    with col2:
        if st.button(
            f"❌ {t('hitl.action.reject')}",
            key="hitl_reject",
            use_container_width=True,
        ):
            return {"action": "reject", "reason": reject_reason}

    with col3:
        if st.button(
            f"✋ {t('hitl.action.completed')}",
            key="hitl_completed",
            use_container_width=True,
        ):
            return {"action": "completed"}

    with col4:
        if st.button(
            f"🔄 {t('hitl.action.retry')}",
            key="hitl_retry",
            use_container_width=True,
        ):
            return {"action": "retry"}

    return None
