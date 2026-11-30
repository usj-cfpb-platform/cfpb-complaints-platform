# Turn 5 findings - option 15, access to deposited and transferred funds

Author: Maroun Machaalany. Data: MongoDB load `load_20261130T172240Z_3003aa` (709,009 curated
complaints, balanced; replay `load_20261130T172355Z_37b19a` changed nothing), latest complaint
received 2026-11-30, so **2026 is a partial year**.
All numbers come from `docs/analysis/turn5_full_history.md` (all dates) and
`docs/analysis/turn5_analysis_results.md` (from 2024-01-01), produced by
`python -m analytics.run_analysis` (see `docs/MAROUN_TURN5_REPORT.md`).

Question: how do reported delays and problems accessing funds differ between deposit accounts
(`deposit_accounts`) and transfers/payments (`transfers_payments`)?

Reading rules. Counts are distinct Complaint IDs. Shares are inside each segment. No causal claim and
no company quality ranking is made: a complaint count is not an incident count and depends on the
customer base and on how easily people complain. Definitions are in the report, section 3.

## Q1 - Volume over time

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
| 2026 (partial, to 30 Nov) | 83,040 | 35,798 |
| **Total** | **503,207** | **205,802** |

* Deposit accounts rise in almost every year; transfers start in 2013 and stay below deposits until
  2025, when both are about 84,000 (transfers 16,751 in 2024, 84,619 in 2025).
* Transfers/payments complaints rose about 5 times from 2024 to 2025 (16,751 to 84,619) while
  deposits rose about 1.6 times (52,821 to 84,195). **Caveat:** this analysis cannot say whether this
  is a real rise in problems, a CFPB product or label change, or the effect of a few companies. No
  explanation is claimed; a breakdown by product, company and month for 2024 versus 2025 would be
  needed to tell.
* Limitations: CFPB renamed its products in April 2017 and the two segments group old and new labels,
  so 2016-2018 comparisons are not like for like. The serving layer has no 2011 rows. Counts are
  complaints, not incidents.

## Q2 (demo) - Which issues dominate, and how large are fund-access problems?

Since 2024-01-01 (share within segment):

| deposit_accounts | % | transfers_payments | % |
|---|---:|---|---:|
| Managing an account | 56.23 | Other transaction problem | 45.53 |
| Closing an account | 12.98 | Fraud or scam | 20.32 |
| Problem with a lender or other company charging your account | 12.63 | Unauthorized transactions or other transaction problem | 10.27 |
| Problem caused by your funds being low | 9.07 | Trouble accessing funds in your mobile or digital wallet | 6.01 |
| Opening an account | 8.36 | Money was not available when promised | 4.94 |

### Fund-access theme: same question, each segment's own CFPB labels

The theme is declared once in `config/settings.yaml` (`analysis.fund_access`), read by both
`analytics/run_analysis.py` and the dashboard, so both count the same complaints. Labels were chosen
after listing the real values (`python -m analytics.run_analysis --list-sub-issues`):

* **Deposits** (sub-issues): "Deposits and withdrawals", "Deposits or withdrawals" (variant
  spelling), "Problem accessing account", "Funds not received from closed account", "Funds not
  handled or disbursed as instructed"; plus the **issue** "Deposits and withdrawals", the same
  problem under the pre-April-2017 label "Bank account or service" (it was an issue then, a
  sub-issue after).
* **Transfers** (issues): "Money was not available when promised", "Trouble accessing funds in your
  mobile or digital wallet".

| Period | Segment | Complaints | Fund-access | Share % |
|---|---|---:|---:|---:|
| Since 2024 | deposit_accounts | 220,056 | 79,361 | **36.06** |
| Since 2024 | transfers_payments | 137,168 | 15,018 | **10.95** |
| Full history | deposit_accounts | 503,207 | 175,931 | 34.96 |
| Full history | transfers_payments | 205,802 | 23,214 | 11.28 |

**Sensitivity of the deposit definition.** "Deposits and withdrawals" (about 86,700 complaints over
the full history) is the largest sub-issue under "Managing an account" and covers holds, deposits not
credited and blocked withdrawals, so it belongs to the theme; it is also broad. Without it and its
variant spelling, the deposit share was **15.50 %** since 2024 (33,879) and 12.81 % over the full
history (64,261), measured on the 24 Nov load (706,645 complaints); the 30 Nov refresh adds 0.3 %
more complaints and does not change this comparison.

| Deposit definition | Since 2024 | Full history |
|---|---:|---:|
| Used: 5 sub-issues + the pre-2017 issue | 36.06 % | 34.96 % |
| Narrow: 3 sub-issues (no "Deposits and/or withdrawals"), 24 Nov load | 15.50 % | 12.81 % |
| Transfers, for comparison | 10.95 % | 11.28 % |

**Finding.** Under both deposit definitions a larger share of deposit-account complaints concerns
access to funds than of transfer complaints (15.5-36.1 % vs 11.0 % since 2024). The direction is
robust; the size of the gap depends on the definition, so we report the range, not one number.

Limitations, next to the result:

* **Different label lists.** The two products use different CFPB issue lists (no top issue is
  shared), so each side counts the same theme with different label text. The issue-gap table
  ("Managing an account" +56.23 pp, "Other transaction problem" -45.53 pp) mostly reflects these
  label sets, not different customer problems.
* **Transfers may be undercounted.** Transfer issues have no sub-issues ("Other transaction
  problem", 73,058 complaints, and "Fraud or scam", 51,398, are all "No sub-issue"), so fund-access
  cases inside those broad issues cannot be separated. The transfer share is a lower bound.
* **Deposits before April 2017.** The old "Bank account or service" issue list is covered only by
  its "Deposits and withdrawals" issue; other pre-2017 labels were not mapped, so the full-history
  share (34.96 %) is less precise than the since-2024 share (36.06 %) used in the demo.
* Shares describe complaints sent to the CFPB, not how often customers have problems.

## Q3 (demo) - Is the timely-response rate different, and has it changed?

Timely % = Yes / (Yes + No); there were 0 missing or invalid values in both segments.

| Window | deposit_accounts | transfers_payments | Gap (pp), 95 % CI |
|---|---:|---:|---|
| Since 2024 | 99.33 % (99.29-99.36) | 98.41 % (98.34-98.47) | 0.92 (0.84-0.99) |
| All years | 98.78 % (98.75-98.81) | 98.28 % (98.22-98.33) | 0.51 (0.44-0.57) |

By year (gap = deposits minus transfers): 2013 0.27, 2014 1.17, 2015 1.84, **2016 -1.63,
2017 -1.16**, 2018 1.02, 2019 0.52, 2020 0.58, 2021 0.78, 2022 0.19, 2023 0.96, 2024 1.69,
2025 0.49, 2026 1.49. Deposits' lowest values are 95.07 % (2016) and 96.66 % (2017). The 2012 transfers
cell is empty (no transfers complaints that year).

* Deposit accounts are on average slightly more often timely (about 0.5 to 0.9 points). The gap is
  statistically clear (very large samples) but small in practice: both rates are above 98 %.
* The gap is not stable: it changes sign in 2016-2017 and ranges from 0.19 to 1.84 points in other
  years.
* Limitations: "timely" is the company's own flag as published by CFPB, not an independent
  measure of delay. It does not measure how long a customer waited for their money. 2026 is
  partial. Yearly rates are recomputed from counts, never averaged.

## Q4 - Company responses

| Response (share within segment) | Since 2024 deposits | Since 2024 transfers | Gap (pp) |
|---|---:|---:|---:|
| Closed with explanation | 79.74 | 90.59 | -10.85 |
| Closed with monetary relief | 12.4 | 4.67 | 7.73 |
| Closed with non-monetary relief | 5.42 | 3.24 | 2.18 |
| In progress | 2.33 | 1.18 | 1.15 |
| Untimely response | 0.11 | 0.31 | -0.2 |

Over all years: monetary relief 15.81 % (deposits) vs 6.27 % (transfers); explanation only 76.64 %
vs 88.7 %.

* Deposit complaints end with monetary relief more than twice as often as transfers/payments ones.
* Limitations: the share closed with relief is an outcome category chosen by the company; it says
  nothing about whether the complaint was justified. "In progress" is higher for deposits and the
  newest complaints are not closed yet. In the full history the legacy values "Closed",
  "Closed without relief" and "Closed with relief" (0.24 to 0.48 % of deposits) come from older
  CFPB vocabulary and cannot be compared with transfers (0.0 to 0.03 %).

## Q5 - Routing interval, channel and state

**Receipt to referral (CFPB routing, not resolution time).**

| Window | deposits mean / median / P90 | transfers mean / median / P90 |
|---|---|---|
| Since 2024 | 1.11 / 0 / 1 day | 1.16 / 0 / 1 day |
| All years | 1.65 / 0 / 4 days | 1.36 / 0 / 1 day |

* Since 2024 there is no practical difference. Over all years deposits have a longer tail
  (P90 4 days vs 1). Missing/invalid/negative intervals over all years: 400 for deposits
  (502,807 valid of 503,207) and 80 for transfers (205,722 valid of 205,802).
* This is the time before CFPB forwards the complaint, not the time to get the money back.

**Channel (since 2024).** Web 88.76 % (deposits) vs 96.91 % (transfers); Referral 5.87 % vs 0.69 %;
Phone 4.61 % vs 2.12 %; Postal mail 0.76 % vs 0.27 %. Deposits arrive through more varied
channels. Over all years Web is 72.37 % vs 93.42 % and Referral 17.11 % vs 1.54 %. Email (0.02 % of
deposits, small cell) is not reliable.

**State (since 2024).** The largest share gaps are small: CA 13.77 % vs 10.97 % (+2.8 pp),
IL 3.97 % vs 6.03 % (-2.06 pp), FL 9.8 % vs 8.21 % (+1.59 pp). A missing state is 1.03 % of deposits
and 2.46 % of transfers (full history 2.09 % vs 4.99 %). Shares are not adjusted for state population,
so they show where complaints come from, not where problems are more frequent.

## Summary for the defence

1. Both segments are complained about increasingly; transfers caught up with deposits in 2025.
2. The company-reported timely rate is high (above 98 %) in both; deposits are slightly higher, the
   gap varies by year and reversed in 2016-2017.
3. Measured on one declared fund-access theme, deposits show the larger share of complaints about
   access to funds: 36.1 % (15.5 % with a narrow definition) vs 11.0 % for transfers since 2024. The
   direction holds under both definitions; transfers are a lower bound (no sub-issues).
4. Deposit complaints more often end with monetary relief; transfers more often with explanation only.
5. Routing time is about one day or less for both; no meaningful difference since 2024.
