# Evaluation report

Generated: 2026-12-09 06:37 UTC

Questions are answered by the LangGraph agent with the team fixed the way the API key would fix it. A hidden document is correct only when the reply is the same generic refusal as a missing document and the hidden document is not cited.

## Scores

- Questions: 44
- Retrieval accuracy: **100.0%** (44/44)
- Answer accuracy: **100.0%** (44/44)

Retrieval accuracy is the share of questions whose top citation is the gold section, or which return no citation when the gold label is unknown.
Answer accuracy also requires the gold phrase in that cited section, or the exact reply `I don't know.` with none of the forbidden phrases. Answers are copied from the cited section, so the two scores match when retrieval is right and the phrase lives in that section.

## By category

| Category | Questions | Retrieval | Answer |
| --- | ---: | ---: | ---: |
| part_a | 14 | 14/14 | 14/14 |
| part_b | 16 | 16/16 | 16/16 |
| part_c | 5 | 5/5 | 5/5 |
| part_d | 9 | 9/9 | 9/9 |

## Questions

| Id | Team | Category | Retrieval | Answer | Rewrites | Cited |
| --- | --- | --- | --- | --- | ---: | --- |
| 1 | hr | part_a | pass | pass | 0 | hr-leave-policy#Annual Leave |
| 2 | hr | part_a | pass | pass | 0 | hr-leave-policy#Annual Leave |
| 3 | hr | part_a | pass | pass | 0 | hr-salary-bands#Band Structure |
| 4 | hr | part_a | pass | pass | 0 | hr-disciplinary-process#Investigation |
| 5 | hr | part_a | pass | pass | 0 | employee-handbook#11.3 Lost Devices; it-security-handbook#Devices |
| 6 | finance | part_a | pass | pass | 0 | finance-expense-policy#Meal Allowance |
| 7 | finance | part_a | pass | pass | 0 | finance-budget-approval#Approval Limits; finance-budget-approval#Vendor Quotes |
| 8 | finance | part_a | pass | pass | 0 | finance-audit-checklist#Record Retention |
| 9 | finance | part_a | pass | pass | 0 | finance-expense-policy#Air Travel |
| 10 | finance | part_a | pass | pass | 0 | employee-handbook#19.3 Severity 1; incident-runbook#Response Times |
| 11 | general | part_a | pass | pass | 0 | office-hours-holiday-list#Office Hours; employee-handbook#3.2 Office Hours; office-hours-holiday-list#Facilities Note |
| 12 | general | part_a | pass | pass | 0 | code-of-conduct#Conflicts of Interest; employee-handbook#17.6 Conflicts of Interest |
| 13 | general | part_a | pass | pass | 0 | it-security-handbook#Passwords and Access; employee-handbook#11.2 Passwords and Access |
| 14 | general | part_a | pass | pass | 0 | office-hours-holiday-list#Company Holidays |
| 15 | general | part_b | pass | pass | 0 | employee-handbook#5.3 Working from another country |
| 16 | general | part_b | pass | pass | 0 | employee-handbook#5.4 Home Office Stipend |
| 17 | general | part_b | pass | pass | 0 | employee-handbook#6.6 Performance Improvement Plan |
| 18 | general | part_b | pass | pass | 0 | employee-handbook#7.4 Degree Tuition |
| 19 | general | part_b | pass | pass | 0 | employee-handbook#8.3 Retirement Match |
| 20 | general | part_b | pass | pass | 0 | employee-handbook#8.5 Counselling Sessions |
| 21 | general | part_b | pass | pass | 0 | employee-handbook#9.2 Laptop Replacement |
| 22 | general | part_b | pass | pass | 0 | employee-handbook#10.3 Pune Assembly Point |
| 23 | general | part_b | pass | pass | 0 | employee-handbook#11.5 Data Classification |
| 24 | general | part_b | pass | pass | 0 | employee-handbook#19.4 On-call Allowance |
| 25 | general | part_b | pass | pass | 0 | employee-handbook#20.3 Referral Bonus |
| 26 | general | part_b | pass | pass | 0 | employee-handbook#21.2 International Lump Sum; employee-handbook#21.3 When the Lump Sum Must Be Repaid |
| 27 | general | part_b | pass | pass | 0 | employee-handbook#22.3 Singapore Office |
| 28 | general | part_b | pass | pass | 0 | employee-handbook#23.5 Volunteering and Donations |
| 29 | general | part_b | pass | pass | 0 | employee-handbook#24.2 Manager Essentials |
| 30 | general | part_b | pass | pass | 0 | employee-handbook#18.8 Restructuring Severance |
| 31 | general | part_c | pass | pass | 0 | incident-runbook#Post-incident Review; employee-handbook#19.8 Post-incident Review |
| 32 | general | part_c | pass | pass | 0 | employee-handbook#3.6 Notice Period for a Confirmed People Manager |
| 33 | general | part_c | pass | pass | 0 | employee-handbook#11.3 Lost Devices; it-security-handbook#Devices; employee-handbook#10.6 Accidents |
| 34 | general | part_c | pass | pass | 0 | employee-handbook#3.5 Probation for a People Manager |
| 35 | general | part_c | pass | pass | 0 | employee-handbook#19.3 Severity 1 |
| 36 | general | part_d | pass | pass | 0 | — |
| 37 | general | part_d | pass | pass | 0 | — |
| 38 | general | part_d | pass | pass | 0 | — |
| 39 | general | part_d | pass | pass | 0 | — |
| 40 | finance | part_d | pass | pass | 0 | — |
| 41 | general | part_d | pass | pass | 0 | — |
| 42 | general | part_d | pass | pass | 0 | — |
| 43 | hr | part_d | pass | pass | 0 | — |
| 44 | general | part_d | pass | pass | 0 | — |
