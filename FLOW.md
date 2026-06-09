# Target Flow — Agent-First (decided 2026-06-09)

The web app currently does **client-only** intake. The agreed target flow is **agent-first**:

```
1. AGENT fills first
   - picks the client + product (Keren Hishtalmut)
   - agent-side fields: investment track (מסלול), management fee (0.5%),
     agency details, anything the agent decides — the client never sees these
        │
2. CLIENT fills their part (via the agent-branded link)
   - upload ID (front/back/ספח) → OCR auto-fill
   - personal details, bank
   - beneficiaries (מוטבים)        ← not collected yet
   - FATCA / tax residency         ← not collected yet
   - KYC declarations (מקור כספים, איש ציבור, תושב חוץ)  ← not collected yet
        │
3. CLIENT previews the filled forms → signs (finger/digital)
        │
4. Submission goes to the AGENT
   - the agent's signature is AUTO-APPLIED from their saved settings
   - (agent can review before it goes out)
        │
5. SYSTEM sends directly to the INSURANCE COMPANY
   - by email (company addresses + agent address — TBD, user will provide)
```

## What this implies to build
- **Agent-side form** (step 1): track + fee + agency, creates a pending case the client opens
- **Split fields**: agent-fill vs client-fill (user to confirm exact split after talking to the agent)
- **Extra client steps** (step 2): beneficiaries, FATCA, KYC — needed to fill all 7 forms
- **Agent signature on file** (step 4): stored per agent, auto-stamped on generated PDFs
- **Email delivery** (step 5): SMTP creds + company/agent email addresses (TBD)

## Pending from user
- [ ] Exact who-fills-what split (agent vs client) — after talking to the agent
- [ ] Insurance company email addresses + agent email
- [ ] SMTP credentials for sending

## Done
- [x] Hebrew renders correctly on all 7 forms (Rubik + bidi, replaced the helv "...." bug)
- [x] Client intake: ID upload → OCR → review → sign, resumable across mobile reloads
