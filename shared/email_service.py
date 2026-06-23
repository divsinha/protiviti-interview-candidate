"""
shared/email_service.py — Email service for interview notifications.

Sends two types of emails:
  1. Interview invitation (recruiter → candidate)
  2. Thank-you confirmation (auto → candidate after interview)

Uses Resend HTTP API (HTTPS on port 443 — works on ALL platforms
including Render free tier, HuggingFace Spaces, Railway, etc.)

Required env vars or Streamlit secrets:
  RESEND_API_KEY = re_xxxxxxxxxx
  RESEND_FROM = "Protiviti Interview Agent <interviews@yourdomain.com>"
                (or use "onboarding@resend.dev" for testing without domain)
"""

import os
import requests


def _get_resend_config() -> dict | None:
    """
    Resolve Resend config from Streamlit secrets → env vars.
    Returns None if Resend is not configured.
    """
    api_key = None
    from_addr = None

    # Try Streamlit secrets first
    try:
        import streamlit as st
        api_key = st.secrets.get("RESEND_API_KEY", None)
        from_addr = st.secrets.get("RESEND_FROM", None)
    except Exception:
        pass

    # Fall back to env vars
    if not api_key:
        api_key = os.getenv("RESEND_API_KEY")
    if not from_addr:
        from_addr = os.getenv("RESEND_FROM", "Protiviti Interview Agent <onboarding@resend.dev>")

    if not api_key:
        return None

    return {
        "api_key": api_key,
        "from_addr": from_addr,
    }


def is_email_configured() -> bool:
    """Check if Resend is configured without sending anything."""
    return _get_resend_config() is not None


def _send_email(to_email: str, subject: str, html_body: str) -> bool:
    """
    Send an HTML email via Resend HTTP API.
    Uses HTTPS (port 443) — works on all platforms.
    Returns True on success, False on failure.
    Never raises — failures are silent so the app keeps working.
    """
    config = _get_resend_config()
    if not config:
        return False

    try:
        response = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json",
            },
            json={
                "from": config["from_addr"],
                "to": [to_email],
                "subject": subject,
                "html": html_body,
            },
            timeout=15,
        )

        if response.status_code == 200:
            return True
        else:
            print(f"[EMAIL ERROR] Resend returned {response.status_code}: {response.text}")
            return False

    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send to {to_email}: {e}")
        return False


def send_invitation(candidate_name: str, candidate_email: str,
                    technology: str, role_level: str,
                    interview_id: str, interview_link: str) -> bool:
    """Send interview invitation email to the candidate."""
    if not candidate_email or not candidate_email.strip():
        return False

    subject = f"Protiviti Technical Interview — {technology} ({interview_id})"

    html_body = f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1F2937;">
        <div style="background: #002B49; padding: 1.5rem 2rem; border-radius: 10px 10px 0 0;">
            <div style="color: white; font-size: 1.1rem; font-weight: 700;">🏢 Protiviti</div>
            <div style="color: rgba(255,255,255,0.6); font-size: 0.8rem;">Interview Screening Agent</div>
        </div>
        <div style="background: #FFFFFF; padding: 2rem; border: 1px solid #E5E7EB; border-top: none; border-radius: 0 0 10px 10px;">
            <p>Hi <strong>{candidate_name}</strong>,</p>
            <p>You have been invited to a <strong>{technology}</strong> technical screening interview
               (<strong>{role_level}</strong>).</p>
            <p>Click the button below to start your interview:</p>
            <div style="text-align: center; margin: 1.5rem 0;">
                <a href="{interview_link}"
                   style="background: #F37021; color: white; padding: 0.75rem 2rem;
                          border-radius: 8px; text-decoration: none; font-weight: 700;
                          font-size: 1rem; display: inline-block;">
                    Start Interview →
                </a>
            </div>
            <p style="font-size: 0.85rem; color: #9CA3AF;">
                Interview ID: <strong>{interview_id}</strong><br/>
                This link is valid for 7 days. The interview takes approximately 15–20 minutes.<br/>
                Please ensure you have a working microphone and a quiet environment.
            </p>
            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 1.5rem 0;"/>
            <p style="font-size: 0.8rem; color: #9CA3AF;">
                If the button above doesn't work, copy and paste this link into your browser:<br/>
                <a href="{interview_link}" style="color: #F37021;">{interview_link}</a>
            </p>
        </div>
    </div>
    """
    return _send_email(candidate_email, subject, html_body)


def send_thank_you(candidate_name: str, candidate_email: str,
                   technology: str, interview_id: str,
                   duration_str: str = "", interview_date: str = "") -> bool:
    """Send thank-you email to the candidate after interview completion."""
    if not candidate_email or not candidate_email.strip():
        return False

    subject = f"Interview Complete — {interview_id}"

    html_body = f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1F2937;">
        <div style="background: #002B49; padding: 1.5rem 2rem; border-radius: 10px 10px 0 0;">
            <div style="color: white; font-size: 1.1rem; font-weight: 700;">🏢 Protiviti</div>
            <div style="color: rgba(255,255,255,0.6); font-size: 0.8rem;">Interview Screening Agent</div>
        </div>
        <div style="background: #FFFFFF; padding: 2rem; border: 1px solid #E5E7EB; border-top: none; border-radius: 0 0 10px 10px;">
            <p>Hi <strong>{candidate_name}</strong>,</p>
            <p>Thank you for completing your <strong>{technology}</strong> technical screening interview.</p>
            <div style="background: #F9FAFB; padding: 1rem 1.25rem; border-radius: 8px; margin: 1rem 0;">
                <table style="font-size: 0.9rem; color: #4B5563;">
                    <tr><td style="padding: 0.25rem 1rem 0.25rem 0; color: #9CA3AF;">Interview ID</td>
                        <td style="font-weight: 600;">{interview_id}</td></tr>
                    <tr><td style="padding: 0.25rem 1rem 0.25rem 0; color: #9CA3AF;">Date</td>
                        <td style="font-weight: 600;">{interview_date}</td></tr>
                    <tr><td style="padding: 0.25rem 1rem 0.25rem 0; color: #9CA3AF;">Duration</td>
                        <td style="font-weight: 600;">{duration_str}</td></tr>
                </table>
            </div>
            <p>Our recruitment team will review your assessment and get back to you shortly.</p>
            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 1.5rem 0;"/>
            <p style="font-size: 0.8rem; color: #9CA3AF;">
                This is an automated message from the Protiviti Interview Screening Agent.
                Please do not reply to this email.
            </p>
        </div>
    </div>
    """
    return _send_email(candidate_email, subject, html_body)