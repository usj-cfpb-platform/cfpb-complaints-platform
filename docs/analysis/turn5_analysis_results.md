# Turn 5 analysis results: deposit_accounts vs transfers_payments

Data freshness: latest complaint received 2026-11-23 00:00:00+00:00, serving layer refreshed 2026-11-24 17:36:14.210000+00:00. The latest month is partial.

Filters: {'date_from': '2024-01-01'}

## Q1 Volume

| Segment | Complaints |
|---|---:|
| deposit_accounts | 218,540 |
| transfers_payments | 136,320 |

### Complaints per year (the newest year is partial)

| Year | deposit_accounts | transfers_payments |
|---|---:|---:|
| 2024 | 52,821 | 16,751 |
| 2025 | 84,195 | 84,619 |
| 2026 | 81,524 | 34,950 |

### Top issues in deposit_accounts (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Managing an account | 122,828 | 56.2 |
| Closing an account | 28,368 | 12.98 |
| Problem with a lender or other company charging your account | 27,591 | 12.63 |
| Problem caused by your funds being low | 19,896 | 9.1 |
| Opening an account | 18,277 | 8.36 |

### Top issues in transfers_payments (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Other transaction problem | 62,333 | 45.73 |
| Fraud or scam | 27,671 | 20.3 |
| Unauthorized transactions or other transaction problem | 13,929 | 10.22 |
| Trouble accessing funds in your mobile or digital wallet | 8,127 | 5.96 |
| Money was not available when promised | 6,687 | 4.91 |

## Q2 Fund-access theme (same theme, each segment's own CFPB labels)

| Segment | Complaints | Fund-access | Share % | Labels counted |
|---|---:|---:|---:|---|
| deposit_accounts | 218,540 | 78,833 | 36.07 | issue: Deposits and withdrawals; sub_issue: Deposits and withdrawals, Deposits or withdrawals, Problem accessing account, Funds not received from closed account, Funds not handled or disbursed as instructed |
| transfers_payments | 136,320 | 14,814 | 10.87 | issue: Money was not available when promised, Trouble accessing funds in your mobile or digital wallet |

Limitation: the two segments use different CFPB issue lists, so the labels differ between segments. Both sides count the same theme (problems accessing funds), but not the same label text. A segment without a declared definition shows n/a, never 0 %.

## Q3 Timely company response (Yes / (Yes + No))

| Segment | Valid | Timely % | 95 % CI | Missing/invalid |
|---|---:|---:|---|---:|
| deposit_accounts | 218,540 | 99.32 | (99.29, 99.35) | 0 |
| transfers_payments | 136,320 | 98.43 | (98.36, 98.5) | 0 |

Gap deposit_accounts minus transfers_payments: 0.89 pp, 95 % CI (0.82, 0.96), p = 2.49e-145.

### By year (counts re-summed, never averaged)

| Year | deposit_accounts % | transfers_payments % | Gap (pp) |
|---|---:|---:|---:|
| 2024 | 99.38 | 97.7 | 1.69 |
| 2025 | 99.28 | 98.79 | 0.49 |
| 2026 | 99.33 | 97.93 | 1.4 |

## Q5 Routing lag (CFPB receipt to referral, not resolution time)

| Segment | Valid | Mean | Median | P90 |
|---|---:|---:|---:|---:|
| deposit_accounts | 218,540 | 1.11 | 0.0 | 1.0 |
| transfers_payments | 136,320 | 1.15 | 0.0 | 1.0 |

## Q2 Largest issue-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| issue | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Managing an account | 56.2 | 0.0 | 56.2 | yes |
| Other transaction problem | 0.0 | 45.73 | -45.73 | yes |
| Fraud or scam | 0.0 | 20.3 | -20.3 | yes |
| Closing an account | 12.98 | 0.0 | 12.98 | yes |
| Problem with a lender or other company charging your account | 12.63 | 0.0 | 12.63 | yes |
| Unauthorized transactions or other transaction problem | 0.0 | 10.22 | -10.22 | yes |
| Problem caused by your funds being low | 9.1 | 0.0 | 9.1 | yes |
| Opening an account | 8.36 | 0.0 | 8.36 | yes |
| Trouble accessing funds in your mobile or digital wallet | 0.0 | 5.96 | -5.96 | yes |
| Money was not available when promised | 0.0 | 4.91 | -4.91 | yes |

## Q4 Company response mix gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| company_response | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Closed with explanation | 79.93 | 90.84 | -10.91 | yes |
| Closed with monetary relief | 12.42 | 4.67 | 7.75 | yes |
| Closed with non-monetary relief | 5.44 | 3.23 | 2.21 | yes |
| In progress | 2.1 | 0.98 | 1.12 | yes |
| Untimely response | 0.11 | 0.29 | -0.18 | yes |

## Q5 Submission channel gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| channel | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Web | 88.73 | 96.91 | -8.18 | yes |
| Referral | 5.89 | 0.69 | 5.2 | yes |
| Phone | 4.63 | 2.12 | 2.51 | yes |
| Postal mail | 0.76 | 0.27 | 0.49 | yes |

## Q5 Largest state-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| state | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| CA | 13.75 | 10.97 | 2.78 | yes |
| IL | 3.98 | 6.05 | -2.07 | yes |
| FL | 9.8 | 8.21 | 1.59 | yes |
| Missing | 1.02 | 2.45 | -1.43 | yes |
| NY | 7.84 | 6.48 | 1.36 | yes |
| TX | 9.39 | 10.11 | -0.72 | yes |
| NJ | 3.51 | 2.8 | 0.71 | yes |
| AL | 1.22 | 1.84 | -0.62 | yes |
| MS | 0.69 | 1.31 | -0.62 | yes |
| SC | 1.64 | 2.21 | -0.57 | yes |
