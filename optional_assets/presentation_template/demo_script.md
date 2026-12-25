# Live Demo Script Template

Target duration: **3 to 5 minutes**.

## 1. Introduction (20s)
"Hi everyone, we are {{TEAM_NAME}}, and we built {{PROJECT_NAME}} to solve {{PROBLEM_SUMMARY}}."

## 2. Problem Explanation (30s)
"Today, {{TARGET_USERS}} struggle with {{PAIN_POINT}} because {{ROOT_CAUSE}}."

## 3. Demonstration Steps (90s)
1. **Health Check:** Show the connected status badge in the React navbar (`/api/health`).
2. **Primary Input:** Enter/upload {{DEMO_INPUT}} in the UI.
3. **Processing:** Show loading state and backend execution.
4. **Output & Citations:** Highlight {{DEMO_OUTPUT}} and source references.

## 4. Input & Output Walkthrough
- **Input:** {{SAMPLE_INPUT}}
- **Output:** {{SAMPLE_OUTPUT}}

## 5. Reliability & Validation (30s)
- Demonstrate an edge case (e.g., missing evidence → system **abstains** instead of hallucinating, or guardrail blocks unsafe input).

## 6. Results & Evaluation (30s)
- Show `pytest` pass count and the 6-dimension evaluation summary.

## 7. Conclusion (20s)
"{{PROJECT_NAME}} delivers {{KEY_BENEFIT}} with built-in grounding, validation, and full-stack readiness."
