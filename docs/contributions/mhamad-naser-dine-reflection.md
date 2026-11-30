# Individual reflection - Mhamad Naser Dine

Primary role: database lead (MongoDB model, loading, indexes, queries). I was also team lead:
I set up the repository, CI and Docker stack in Turn 1 and integrated the layers at the end.

## What I built and why

In Turn 1 I tried to make later work cheap for my teammates: a skeleton with configuration in
`config/settings.yaml` instead of hard-coded values, data contracts, CI that runs lint and tests on
every pull request, and a project board. The stack did not start the first time. The official MinIO
images had been withdrawn and two Compose services built the same image name, which cost an hour
on a slow connection (DEF-01, DEF-02). I learned early that infrastructure problems are part of the
project, not interruptions to it, and that every fix should be written down where the next person
will find it.

In Turn 4 I designed the MongoDB serving layer. I chose flat documents with a `$jsonSchema`
validator and a unique index on the Complaint ID, because the dashboard only filters and groups by
segment, date and a few categories. I built six compound indexes in equality-sort-range order and
measured them before and after: from 2.1x to 27x faster. The loader classifies each record as
inserted, updated or unchanged by a hash and replaces the aggregate collections atomically, so a
failed load never leaves the dashboard half updated. Running the same load twice gave
0 / 0 / 706,024, which was the replay evidence the brief asks for.

## The problem I am proudest of solving

When I first loaded the API batches, the loader reported 14,201 updated complaints in one day.
The load was balanced and every check passed, so it would have been easy to accept. But 621 plus
14,201 was exactly the number of complaints the API had returned, and real complaints do not all
change in one day. I wrote a small diagnostic that compares the CSV and API versions field by field.
Only 183 had really changed; the rest differed only in how the date was written (`2026-10-09`
against `2026-10-09T00:20:56.000Z`). The hash used the raw text. After the fix (DEF-08), the real
conflicts in Spark went from 14,706 to 732, and "updated" now means a real change. The lesson I
take from it: a passing check is not the same as a correct number. Numbers that look plausible
still need a reason.

## What did not go well

We chose our option late, after brief V2 arrived, so my Turn 4 waited for the domain filter, and
the analysis started with a definition problem: the fund-access share for deposits was 0 % only
because the label did not exist for that product. We fixed it by defining the same theme with each
product's own labels, and the result became clearer and more honest: deposits 15.5-36.1 % against
transfers 10.9 % since 2024, depending on the definition. I also ran some steps on two laptops, so
the report, the analysis and the dashboard briefly showed different totals (706,017 against
706,645). I should have fixed one reference machine and one data state from the start.

If I started again, I would choose the domain in the first week, keep the operating guide growing
with every turn instead of writing it at the end, and export the real artefacts automatically after
each run.

## Working with Maroun and Ali

We worked in sequential turns, which made ownership clear but meant each person waited for the
previous one. Reviews were valuable: my review of Maroun's collector found that the API returns its
pagination cursor as a list, not a string (DEF-03), and testing Ali's dashboard on the demo
laptop showed that the headline cards were cut off in narrow windows, which he fixed. At first we required an approval on every pull request; with three people working
in sequence this blocked progress, so we kept CI as the gate and asked for at least one real review
comment instead. Hand-off notes at the end of each turn were what made the sequence work.

## What I take away

Big data work is mostly about trust in numbers: every stage must explain where each row went, a
second run must not change the result, and limitations belong next to the result, not at the end.
I will carry the habit of reconciling at every stage, and of asking why a number is what it is,
into my next projects.
