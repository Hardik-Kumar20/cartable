# Decisions

Dated decisions that outlive the card that produced them. Newest first, one entry per decision, each with a link to its card.

**2026-11-14 — Client address comes from the trusted proxy, never from a raw request header.** Any limit or audit keyed on a client-supplied header can be bypassed by forging it. Card [0001](../cards/0001-rate-limit-login.md).
