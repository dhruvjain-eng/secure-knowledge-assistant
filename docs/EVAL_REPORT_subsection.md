# Evaluation (subsection chunks)

| Metric | Value |
|---|---|
| chunk_mode | subsection |
| n_answerable | 35 |
| doc_hit@5 | 97.1% |
| citation_hit@5 | 94.3% |
| mrr | 86.0% |
| answer_accuracy | 94.3% |
| answer_and_citation_accuracy | 88.6% |
| refusal_accuracy | 100.0% |

## Failures

- Q7: Who must approve a 7,500 USD purchase? -> 'A 7,500 USD purchase needs department head approval [2].' cites ['Budget and Purchase Approval Guideline — Approval Limits']
- Q10: How quickly must a Severity 1 incident be acknowledged? -> 'A Severity 1 incident must be acknowledged within 5 minutes [1, 2].' cites ['Incident Response Runbook — Response Times', 'Employee Handbook 2026 — 13. Working with Customers > 13.6 Escalating Service Incidents']
- Q13: How long must passwords be? -> 'Passwords must be at least 14 characters long [1, 2, 3, 4].' cites ['IT Security Handbook — Passwords and Access', 'Employee Handbook 2026 — 11. Information Security and Data Privacy > 11.2 Passwords and Multi-Factor Authentication', 'Employee Handbook 2026 — 26. Frequently Asked Questions > 26.3 Security and Safety', 'Employee Handbook 2026 — 27. Appendices > 27.4 Appendix D: Quick Reference of Key Numbers']
- Q16: How much is the home office stipend? -> 'New hybrid and remote employees receive a one-time home office stipend of 500 USD [1, 2].' cites ['Employee Handbook 2026 — 5. Remote and Hybrid Working > 5.4 Home Office Support', 'Employee Handbook 2026 — 26. Frequently Asked Questions > 26.1 Working Arrangements']