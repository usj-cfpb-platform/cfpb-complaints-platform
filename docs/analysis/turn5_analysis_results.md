# Turn 5 analysis results: deposit_accounts vs transfers_payments

Data freshness: latest complaint received 2026-11-30 00:00:00+00:00, serving layer refreshed 2026-11-30 17:24:56.715000+00:00. The latest month is partial.

Filters: {'date_from': '2024-01-01'}

## Q1 Volume

| Segment | Complaints |
|---|---:|
| deposit_accounts | 220,056 |
| transfers_payments | 137,168 |

### Complaints per year (the newest year is partial)

| Year | deposit_accounts | transfers_payments |
|---|---:|---:|
| 2024 | 52,821 | 16,751 |
| 2025 | 84,195 | 84,619 |
| 2026 | 83,040 | 35,798 |

### Top issues in deposit_accounts (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Managing an account | 123,738 | 56.23 |
| Closing an account | 28,573 | 12.98 |
| Problem with a lender or other company charging your account | 27,791 | 12.63 |
| Problem caused by your funds being low | 19,970 | 9.07 |
| Opening an account | 18,391 | 8.36 |

### Top issues in transfers_payments (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Other transaction problem | 62,453 | 45.53 |
| Fraud or scam | 27,877 | 20.32 |
| Unauthorized transactions or other transaction problem | 14,087 | 10.27 |
| Trouble accessing funds in your mobile or digital wallet | 8,237 | 6.01 |
| Money was not available when promised | 6,781 | 4.94 |

## Q2 Fund-access theme (same theme, each segment's own CFPB labels)

| Segment | Complaints | Fund-access | Share % | Labels counted |
|---|---:|---:|---:|---|
| deposit_accounts | 220,056 | 79,361 | 36.06 | issue: Deposits and withdrawals; sub_issue: Deposits and withdrawals, Deposits or withdrawals, Problem accessing account, Funds not received from closed account, Funds not handled or disbursed as instructed |
| transfers_payments | 137,168 | 15,018 | 10.95 | issue: Money was not available when promised, Trouble accessing funds in your mobile or digital wallet |

Limitation: the two segments use different CFPB issue lists, so the labels differ between segments. Both sides count the same theme (problems accessing funds), but not the same label text. A segment without a declared definition shows n/a, never 0 %.

## Q3 Timely company response (Yes / (Yes + No))

| Segment | Valid | Timely % | 95 % CI | Missing/invalid |
|---|---:|---:|---|---:|
| deposit_accounts | 220,056 | 99.33 | (99.29, 99.36) | 0 |
| transfers_payments | 137,168 | 98.41 | (98.34, 98.47) | 0 |

Gap deposit_accounts minus transfers_payments: 0.92 pp, 95 % CI (0.84, 0.99), p = 3.74e-154.

### By year (counts re-summed, never averaged)

| Year | deposit_accounts % | transfers_payments % | Gap (pp) |
|---|---:|---:|---:|
| 2024 | 99.38 | 97.7 | 1.69 |
| 2025 | 99.28 | 98.79 | 0.49 |
| 2026 | 99.34 | 97.85 | 1.49 |

## Q5 Routing lag (CFPB receipt to referral, not resolution time)

| Segment | Valid | Mean | Median | P90 |
|---|---:|---:|---:|---:|
| deposit_accounts | 220,056 | 1.11 | 0.0 | 1.0 |
| transfers_payments | 137,168 | 1.16 | 0.0 | 1.0 |

## Q2 Largest issue-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| issue | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Managing an account | 56.23 | 0.0 | 56.23 | yes |
| Other transaction problem | 0.0 | 45.53 | -45.53 | yes |
| Fraud or scam | 0.0 | 20.32 | -20.32 | yes |
| Closing an account | 12.98 | 0.0 | 12.98 | yes |
| Problem with a lender or other company charging your account | 12.63 | 0.0 | 12.63 | yes |
| Unauthorized transactions or other transaction problem | 0.0 | 10.27 | -10.27 | yes |
| Problem caused by your funds being low | 9.07 | 0.0 | 9.07 | yes |
| Opening an account | 8.36 | 0.0 | 8.36 | yes |
| Trouble accessing funds in your mobile or digital wallet | 0.0 | 6.01 | -6.01 | yes |
| Money was not available when promised | 0.0 | 4.94 | -4.94 | yes |

## Q4 Company response mix gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| company_response | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Closed with explanation | 79.74 | 90.59 | -10.85 | yes |
| Closed with monetary relief | 12.4 | 4.67 | 7.73 | yes |
| Closed with non-monetary relief | 5.42 | 3.24 | 2.18 | yes |
| In progress | 2.33 | 1.18 | 1.15 | yes |
| Untimely response | 0.11 | 0.31 | -0.2 | yes |

## Q5 Submission channel gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| channel | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Web | 88.76 | 96.91 | -8.15 | yes |
| Referral | 5.87 | 0.69 | 5.18 | yes |
| Phone | 4.61 | 2.12 | 2.49 | yes |
| Postal mail | 0.76 | 0.27 | 0.49 | yes |

## Q5 Largest state-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| state | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| CA | 13.77 | 10.97 | 2.8 | yes |
| IL | 3.97 | 6.03 | -2.06 | yes |
| FL | 9.8 | 8.21 | 1.59 | yes |
| Missing | 1.03 | 2.46 | -1.43 | yes |
| NY | 7.85 | 6.47 | 1.38 | yes |
| TX | 9.39 | 10.12 | -0.73 | yes |
| NJ | 3.51 | 2.81 | 0.7 | yes |
| MS | 0.68 | 1.31 | -0.63 | yes |
| AL | 1.22 | 1.83 | -0.61 | yes |
| SC | 1.64 | 2.21 | -0.57 | yes |
