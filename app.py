import json
import re
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="AI Stage Manager Partner", page_icon="🎭", layout="centered")
st.title("🎭 AI as a Partner (for Stage Managers)")
st.caption("A non-technical learning + practice plan generator for stage management.")

api_key = st.secrets.get("OPENAI_API_KEY")
model = st.secrets.get("OPENAI_MODEL", "gpt-4.1-mini")

if not api_key:
    st.error("Missing OPENAI_API_KEY in .streamlit/secrets.toml")
    st.stop()

client = OpenAI(api_key=api_key)

with st.form("inputs"):
    col1, col2 = st.columns(2)

    with col1:
        sm_type = st.selectbox(
            "What kind of stage management are you doing most?",
            ["Theatre (straight play)", "Musical theatre", "Dance", "Opera", "Touring", "Student/early career"],
        )
        attitude = st.selectbox(
            "How do you feel about AI right now?",
            ["Curious", "Skeptical", "Anxious", "Resistant but open", "Already experimenting"],
        )
        time_per_session = st.selectbox("Time per session", ["10 min", "20 min", "40 min"])

    with col2:
        goals = st.multiselect(
            "What would you like AI to help with most? (choose any)",
            [
                "Rehearsal reports (clear, consistent, actionable)",
                "Daily calls & schedules (conflict-aware drafts)",
                "Notes tracking (departmental clarity, no drama)",
                "Run-of-show / calling script organization",
                "Email drafts & stakeholder comms (tone control)",
                "Meeting agendas & minutes",
                "Risk spotting (timing, safety, bottlenecks)",
                "Accessibility & inclusion checklists",
            ],
            default=["Rehearsal reports (clear, consistent, actionable)", "Email drafts & stakeholder comms (tone control)"],
        )
        horizon = st.selectbox("Time horizon", ["1 week", "2 weeks", "1 month"])
        experience = st.selectbox("Stage management experience", ["Beginner", "Intermediate", "Professional"])

    current_context = st.text_area(
        "Optional: What are you working on right now?",
        placeholder="e.g., new musical in rehearsals; lots of props; tight tech schedule; multiple understudies; communication friction...",
    )

    submitted = st.form_submit_button("Create my stage management + AI plan")

SYSTEM = (
    "You are a seasoned stage manager and production communicator who understands AI tools. "
    "Help stage managers use AI as an assistant and partner, not a replacement. "
    "No hype. No technical jargon. Prioritize safety, clarity, consent, privacy, and human judgment."
)

SCHEMA = """
Return ONLY valid JSON (no markdown, no extra text) with this schema:

{
  "framing": "5-7 sentences max",
  "learning_arc": ["bullet", "bullet", "..."],
  "plan": [
    {
      "label": "Day 1" or "Week 1 - Session 1",
      "timebox": "10/20/40 min",
      "focus": "short phrase",
      "steps": ["step 1", "step 2", "step 3"],
      "ai_prompt": "ready-to-copy prompt",
      "safety_privacy_note": "1-2 sentences about what NOT to include / how to sanitize",
      "reflection": ["question 1", "question 2"]
    }
  ],
  "sm_guardrails": ["guardrail", "guardrail", "guardrail", "guardrail", "guardrail"],
  "quick_templates": {
    "rehearsal_report_outline": ["section", "section", "section"],
    "daily_call_outline": ["section", "section", "section"],
    "email_tone_presets": ["calm", "firm", "warm", "neutral"]
  },
  "next_steps": ["optional next step", "optional next step"]
}
""".strip()

def build_prompt(extra_rule: str = "") -> str:
    goals_text = ", ".join(goals) if goals else "General exploration"
    return f"""
Create a personalized learning + practice plan for a stage manager.

Inputs:
- Primary context: {sm_type}
- Experience: {experience}
- Attitude toward AI: {attitude}
- Goals: {goals_text}
- Time per session: {time_per_session}
- Time horizon: {horizon}
- Current show context: {current_context or "None provided"}

Constraints:
- No coding, no technical jargon
- Treat AI like a junior ASM: helpful drafts, never final authority
- Emphasize: confidentiality, consent, no private cast issues, no medical info, no HR-sensitive content
- Include practical exercises: drafting reports, schedules, notes, comms; plus review/check steps
- Include “human-in-the-loop” checks before anything is sent to others
- Be specific and calm, not generic

{SCHEMA}
{extra_rule}
""".strip()

def call_ai(prompt: str) -> str:
    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
    )
    return resp.output_text

def extract_json(text: str) -> str:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return text
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    return m.group(0) if m else text

def render_plan(data: dict):
    st.subheader("Framing")
    st.write(data.get("framing", ""))

    st.subheader("Learning arc")
    for b in data.get("learning_arc", []):
        st.write(f"• {b}")

    st.subheader("Plan")
    for item in data.get("plan", []):
        with st.expander(item.get("label", "Session"), expanded=False):
            st.write(f"**Timebox:** {item.get('timebox','')}")
            st.write(f"**Focus:** {item.get('focus','')}")
            st.write("**Steps:**")
            for s in item.get("steps", []):
                st.write(f"- {s}")

            st.write("**Copy/paste AI prompt:**")
            st.code(item.get("ai_prompt", ""), language="text")

            spn = item.get("safety_privacy_note", "")
            if spn:
                st.info(spn)

            refl = item.get("reflection", [])
            if refl:
                st.write("**Reflection:**")
                for q in refl:
                    st.write(f"- {q}")

    st.subheader("Stage manager guardrails")
    for r in data.get("sm_guardrails", []):
        st.write(f"• {r}")

    qt = data.get("quick_templates", {})
    if qt:
        st.subheader("Quick templates")
        rr = qt.get("rehearsal_report_outline", [])
        dc = qt.get("daily_call_outline", [])
        tones = qt.get("email_tone_presets", [])

        if rr:
            st.write("**Rehearsal report outline**")
            for s in rr:
                st.write(f"- {s}")

        if dc:
            st.write("**Daily call outline**")
            for s in dc:
                st.write(f"- {s}")

        if tones:
            st.write("**Email tone presets**")
            st.write(", ".join(tones))

    st.subheader("Next steps")
    for n in data.get("next_steps", []):
        st.write(f"• {n}")

if submitted:
    if not goals:
        st.warning("Pick at least one goal (or keep the defaults).", icon="⚠️")
        st.stop()

    with st.spinner("Generating your plan..."):
        raw1 = call_ai(build_prompt())

    try:
        data = json.loads(extract_json(raw1))
        st.subheader("Your personalized plan")
        render_plan(data)
        st.download_button(
            "Download plan as JSON",
            data=json.dumps(data, indent=2),
            file_name="stage_manager_ai_plan.json",
            mime="application/json",
        )
    except Exception:
        with st.spinner("Retrying with stricter formatting..."):
            raw2 = call_ai(build_prompt("IMPORTANT: Output MUST be a single JSON object. No prose. No markdown."))

        try:
            data = json.loads(extract_json(raw2))
            st.subheader("Your personalized plan")
            render_plan(data)
            st.download_button(
                "Download plan as JSON",
                data=json.dumps(data, indent=2),
                file_name="stage_manager_ai_plan.json",
                mime="application/json",
            )
        except Exception:
            st.warning("Still couldn’t parse JSON. Here is raw output:", icon="⚠️")
            st.text_area("Raw output (attempt 1)", raw1, height=220)
            st.text_area("Raw output (attempt 2)", raw2, height=220)
