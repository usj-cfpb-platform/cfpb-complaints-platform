# Turn 5 analysis results: deposit_accounts vs transfers_payments

Data freshness: latest complaint received 2026-11-30 00:00:00+00:00, serving layer refreshed 2026-11-30 17:24:56.715000+00:00. The latest month is partial.

Filters: none (all dates)

## Q1 Volume

| Segment | Complaints |
|---|---:|
| deposit_accounts | 503,207 |
| transfers_payments | 205,802 |

### Complaints per year (the newest year is partial)

| Year | deposit_accounts | transfers_payments |
|---|---:|---:|
| 2012 | 12,210 | 0 |
| 2013 | 13,388 | 559 |
| 2014 | 14,662 | 1,170 |
| 2015 | 17,137 | 1,626 |
| 2016 | 21,846 | 1,574 |
| 2017 | 19,718 | 3,708 |
| 2018 | 21,207 | 5,430 |
| 2019 | 21,734 | 5,082 |
| 2020 | 24,238 | 8,306 |
| 2021 | 29,556 | 13,896 |
| 2022 | 37,582 | 13,534 |
| 2023 | 49,873 | 13,749 |
| 2024 | 52,821 | 16,751 |
| 2025 | 84,195 | 84,619 |
| 2026 | 83,040 | 35,798 |

### Top issues in deposit_accounts (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Managing an account | 243,923 | 48.47 |
| Closing an account | 53,784 | 10.69 |
| Problem with a lender or other company charging your account | 47,119 | 9.36 |
| Account opening, closing, or management | 37,959 | 7.54 |
| Opening an account | 37,901 | 7.53 |

### Top issues in transfers_payments (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Other transaction problem | 73,058 | 35.5 |
| Fraud or scam | 51,398 | 24.97 |
| Unauthorized transactions or other transaction problem | 19,892 | 9.67 |
| Money was not available when promised | 14,537 | 7.06 |
| Managing, opening, or closing your mobile wallet account | 13,035 | 6.33 |

## Q2 Fund-access theme (same theme, each segment's own CFPB labels)

| Segment | Complaints | Fund-access | Share % | Labels counted |
|---|---:|---:|---:|---|
| deposit_accounts | 503,207 | 175,931 | 34.96 | issue: Deposits and withdrawals; sub_issue: Deposits and withdrawals, Deposits or withdrawals, Problem accessing account, Funds not received from closed account, Funds not handled or disbursed as instructed |
| transfers_payments | 205,802 | 23,214 | 11.28 | issue: Money was not available when promised, Trouble accessing funds in your mobile or digital wallet |

Limitation: the two segments use different CFPB issue lists, so the labels differ between segments. Both sides count the same theme (problems accessing funds), but not the same label text. A segment without a declared definition shows n/a, never 0 %.

## Q3 Timely company response (Yes / (Yes + No))

| Segment | Valid | Timely % | 95 % CI | Missing/invalid |
|---|---:|---:|---|---:|
| deposit_accounts | 503,207 | 98.78 | (98.75, 98.81) | 0 |
| transfers_payments | 205,802 | 98.28 | (98.22, 98.33) | 0 |

Gap deposit_accounts minus transfers_payments: 0.51 pp, 95 % CI (0.44, 0.57), p = 1.41e-62.

### By year (counts re-summed, never averaged)

| Year | deposit_accounts % | transfers_payments % | Gap (pp) |
|---|---:|---:|---:|
| 2012 | 97.57 | n/a | n/a |
| 2013 | 99.38 | 99.11 | 0.27 |
| 2014 | 99.21 | 98.03 | 1.17 |
| 2015 | 99.25 | 97.42 | 1.84 |
| 2016 | 95.07 | 96.7 | -1.63 |
| 2017 | 96.66 | 97.82 | -1.16 |
| 2018 | 99.34 | 98.32 | 1.02 |
| 2019 | 98.02 | 97.5 | 0.52 |
| 2020 | 98.97 | 98.39 | 0.58 |
| 2021 | 98.37 | 97.59 | 0.78 |
| 2022 | 98.58 | 98.39 | 0.19 |
| 2023 | 99.12 | 98.16 | 0.96 |
| 2024 | 99.38 | 97.7 | 1.69 |
| 2025 | 99.28 | 98.79 | 0.49 |
| 2026 | 99.34 | 97.85 | 1.49 |

## Q5 Routing lag (CFPB receipt to referral, not resolution time)

| Segment | Valid | Mean | Median | P90 |
|---|---:|---:|---:|---:|
| deposit_accounts | 502,807 | 1.65 | 0.0 | 4.0 |
| transfers_payments | 205,722 | 1.36 | 0.0 | 1.0 |

## Q2 Largest issue-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| issue | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Managing an account | 48.47 | 0.0 | 48.47 | yes |
| Other transaction problem | 0.0 | 35.5 | -35.5 | yes |
| Fraud or scam | 0.0 | 24.97 | -24.97 | yes |
| Closing an account | 10.69 | 0.0 | 10.69 | yes |
| Unauthorized transactions or other transaction problem | 0.0 | 9.67 | -9.67 | yes |
| Problem with a lender or other company charging your account | 9.36 | 0.0 | 9.36 | yes |
| Account opening, closing, or management | 7.54 | 0.0 | 7.54 | yes |
| Opening an account | 7.53 | 0.0 | 7.53 | yes |
| Money was not available when promised | 0.0 | 7.06 | -7.06 | yes |
| Managing, opening, or closing your mobile wallet account | 0.0 | 6.33 | -6.33 | yes |

## Q4 Company response mix gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| company_response | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Closed with explanation | 76.64 | 88.7 | -12.06 | yes |
| Closed with monetary relief | 15.81 | 6.27 | 9.54 | yes |
| Closed with non-monetary relief | 5.35 | 3.92 | 1.43 | yes |
| Closed | 0.48 | 0.03 | 0.45 | yes |
| Closed without relief | 0.39 | 0.0 | 0.39 | yes |
| Closed with relief | 0.24 | 0.0 | 0.24 | yes |
| In progress | 1.02 | 0.79 | 0.23 | yes |
| Untimely response | 0.07 | 0.29 | -0.22 | yes |

## Q5 Submission channel gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| channel | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Web | 72.37 | 93.42 | -21.05 | yes |
| Referral | 17.11 | 1.54 | 15.57 | yes |
| Phone | 8.46 | 4.51 | 3.95 | yes |
| Postal mail | 1.7 | 0.46 | 1.24 | yes |
| Fax | 0.35 | 0.06 | 0.29 | yes |
| Email | 0.02 | 0.0 | 0.02 | no (small cell) |

## Q5 Largest state-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| state | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Missing | 2.09 | 4.99 | -2.9 | yes |
| CA | 14.16 | 11.98 | 2.18 | yes |
| NY | 8.24 | 6.79 | 1.45 | yes |
| FL | 9.43 | 8.08 | 1.35 | yes |
| IL | 4.11 | 5.16 | -1.05 | yes |
| TX | 8.08 | 9.08 | -1.0 | yes |
| NJ | 3.78 | 2.99 | 0.79 | yes |
| PA | 3.86 | 3.21 | 0.65 | yes |
| MD | 2.68 | 2.22 | 0.46 | yes |
| SC | 1.37 | 1.83 | -0.46 | yes |
