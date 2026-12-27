---
name: refund-replies
description: Draft a reply to a customer who asks for money back, such as a double charge, a refund or a billing error. Use when a ticket is about a charge or an invoice, even if the customer never writes the word refund.
license: CC-BY-4.0
metadata:
  owner: support-team
  version: "1"
---

# Refund replies

1. Read the ticket with `lookup_ticket`. Note the customer, the invoice and the amount they name.
2. Search the docs for the refund policy (`search_docs` with "refund duplicate charge").
3. Promise only what the policy promises: a duplicate charge is refunded in full within 5 business days.
   Never promise an earlier date. Support promises the refund; only Finance issues it.
4. Write the reply with the template in `references/reply-template.md`: apology, what happens, when, who.
5. Do not send it yourself. Hand the draft to a person for approval.
