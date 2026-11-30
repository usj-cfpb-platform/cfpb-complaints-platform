# Turn 5 analysis results: deposit_accounts vs transfers_payments

Data freshness: latest complaint received 2026-11-23 00:00:00+00:00, serving layer refreshed 2026-11-24 17:36:14.210000+00:00. The latest month is partial.

Filters: none (all dates)

## Q1 Volume

| Segment | Complaints |
|---|---:|
| deposit_accounts | 501,691 |
| transfers_payments | 204,954 |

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
| 2026 | 81,524 | 34,950 |

### Top issues in deposit_accounts (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Managing an account | 243,013 | 48.44 |
| Closing an account | 53,579 | 10.68 |
| Problem with a lender or other company charging your account | 46,919 | 9.35 |
| Account opening, closing, or management | 37,959 | 7.57 |
| Opening an account | 37,787 | 7.53 |

### Top issues in transfers_payments (share within segment)

| Issue | Complaints | Share % |
|---|---:|---:|
| Other transaction problem | 72,938 | 35.59 |
| Fraud or scam | 51,192 | 24.98 |
| Unauthorized transactions or other transaction problem | 19,734 | 9.63 |
| Money was not available when promised | 14,443 | 7.05 |
| Managing, opening, or closing your mobile wallet account | 12,955 | 6.32 |

## Q2 Fund-access theme (same theme, each segment's own CFPB labels)

| Segment | Complaints | Fund-access | Share % | Labels counted |
|---|---:|---:|---:|---|
| deposit_accounts | 501,691 | 175,403 | 34.96 | issue: Deposits and withdrawals; sub_issue: Deposits and withdrawals, Deposits or withdrawals, Problem accessing account, Funds not received from closed account, Funds not handled or disbursed as instructed |
| transfers_payments | 204,954 | 23,010 | 11.23 | issue: Money was not available when promised, Trouble accessing funds in your mobile or digital wallet |

Limitation: the two segments use different CFPB issue lists, so the labels differ between segments. Both sides count the same theme (problems accessing funds), but not the same label text. A segment without a declared definition shows n/a, never 0 %.

## Q3 Timely company response (Yes / (Yes + No))

| Segment | Valid | Timely % | 95 % CI | Missing/invalid |
|---|---:|---:|---|---:|
| deposit_accounts | 501,691 | 98.78 | (98.75, 98.81) | 0 |
| transfers_payments | 204,954 | 98.29 | (98.24, 98.35) | 0 |

Gap deposit_accounts minus transfers_payments: 0.49 pp, 95 % CI (0.42, 0.55), p = 3.5e-58.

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
| 2026 | 99.33 | 97.93 | 1.4 |

## Q5 Routing lag (CFPB receipt to referral, not resolution time)

| Segment | Valid | Mean | Median | P90 |
|---|---:|---:|---:|---:|
| deposit_accounts | 501,291 | 1.65 | 0.0 | 4.0 |
| transfers_payments | 204,874 | 1.36 | 0.0 | 1.0 |

## Q2 Largest issue-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| issue | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Managing an account | 48.44 | 0.0 | 48.44 | yes |
| Other transaction problem | 0.0 | 35.59 | -35.59 | yes |
| Fraud or scam | 0.0 | 24.98 | -24.98 | yes |
| Closing an account | 10.68 | 0.0 | 10.68 | yes |
| Unauthorized transactions or other transaction problem | 0.0 | 9.63 | -9.63 | yes |
| Problem with a lender or other company charging your account | 9.35 | 0.0 | 9.35 | yes |
| Account opening, closing, or management | 7.57 | 0.0 | 7.57 | yes |
| Opening an account | 7.53 | 0.0 | 7.53 | yes |
| Money was not available when promised | 0.0 | 7.05 | -7.05 | yes |
| Managing, opening, or closing your mobile wallet account | 0.0 | 6.32 | -6.32 | yes |

## Q4 Company response mix gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| company_response | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Closed with explanation | 76.71 | 88.86 | -12.15 | yes |
| Closed with monetary relief | 15.83 | 6.27 | 9.56 | yes |
| Closed with non-monetary relief | 5.36 | 3.92 | 1.44 | yes |
| Closed | 0.48 | 0.03 | 0.45 | yes |
| Closed without relief | 0.4 | 0.0 | 0.4 | yes |
| In progress | 0.92 | 0.65 | 0.27 | yes |
| Closed with relief | 0.24 | 0.0 | 0.24 | yes |
| Untimely response | 0.07 | 0.27 | -0.2 | yes |

## Q5 Submission channel gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| channel | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Web | 72.31 | 93.41 | -21.1 | yes |
| Referral | 17.15 | 1.54 | 15.61 | yes |
| Phone | 8.47 | 4.52 | 3.95 | yes |
| Postal mail | 1.71 | 0.46 | 1.25 | yes |
| Fax | 0.35 | 0.06 | 0.29 | yes |
| Email | 0.02 | 0.0 | 0.02 | no (small cell) |

## Q5 Largest state-share gaps (share within segment, pp = deposit_accounts minus transfers_payments)

| state | deposit_accounts % | transfers_payments % | Gap (pp) | Reliable |
|---|---:|---:|---:|---|
| Missing | 2.09 | 4.99 | -2.9 | yes |
| CA | 14.15 | 11.98 | 2.17 | yes |
| NY | 8.23 | 6.8 | 1.43 | yes |
| FL | 9.43 | 8.07 | 1.36 | yes |
| IL | 4.11 | 5.18 | -1.07 | yes |
| TX | 8.07 | 9.07 | -1.0 | yes |
| NJ | 3.78 | 2.99 | 0.79 | yes |
| PA | 3.87 | 3.21 | 0.66 | yes |
| MS | 0.55 | 1.02 | -0.47 | yes |
| MD | 2.69 | 2.23 | 0.46 | yes |
