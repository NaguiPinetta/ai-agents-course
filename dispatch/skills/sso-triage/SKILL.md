---
name: sso-triage
description: Triage a single sign-on (SSO) login failure and draft the fix for the customer's admin. Use when a ticket says people cannot log in through their identity provider, or quotes an SSO error such as invalid audience.
metadata:
  owner: support-team
  version: "1"
---

# SSO triage

1. Read the ticket with `lookup_ticket` and copy the exact error text.
2. Search the docs for the error (`search_docs` with "sso" and the error words).
3. For "invalid audience": the identity provider sends the wrong audience. The fix is on the customer's side:
   set the audience to exactly https://app.example/sso. Nothing on our side needs to change.
4. If the error is not in the docs, say so and ask for a screenshot of the identity provider's settings.
5. Draft the reply for the customer's admin, with the exact value to set. Do not send it yourself.
