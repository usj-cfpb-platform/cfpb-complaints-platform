# Individual reflection - Maroun Machaalany

Primary role: data acquisition lead (historical download, API collector, schedule, run metadata).
I was also the analytics lead in Turn 5.

## What I built and why

My Turn 2 delivered the first two boxes of the platform: getting the data out of the CFPB reliably
and into the MinIO raw zone exactly as it was published. My goals were: never lose data, never silently change it, survive a bad network, and be safe to rerun.

For the historical load I wrote a resumable, streaming download of the full CSV archive (about
370 MB compressed, about 6 GB per full load) with a manifest holding the source URL, sizes, checksums
and the record count. A run is complete only when its manifest exists, so Spark never reads half a
batch. For the incremental part I built an API collector with a 45-day lookback window,
`search_after` pagination, bounded retries and a high-water mark that only moves after a successful
run. The collector runs every 12 hours on GitHub Actions, and `sync_artifacts` later moves the runs into MinIO. From 23 to 30 November the
schedule produced 16 successful runs in a row.

The decision I would defend first is the completion marker together with write-once raw data. Every later layer relies on a batch being either complete or absent.

## What went wrong and what I learned from it

I first built and tested the collectors without access to the real CFPB service, so the tests
matched my assumptions, not the source. When the code met the real data, two defects appeared: the
API returns its pagination cursor (`_meta.break_points`) as a list, not a string (DEF-03), and my
integration tests used a storage layout that our own contract schemas rejected. Later CI failed on a
rule of the pinned linter and a missing dev dependency (DEF-04). My local ruff was newer than the
pinned 0.8.4. Together they taught me that a mock is only as good as its assumptions, and that I must lint with the same version as CI.

The hardest practical part was the speed of my connection: the first Docker build and the full
download each took about an hour, so every mistake was expensive. I handled it with a resumable loader and by reusing the data already in MinIO.

In Turn 5 my first answer to our main question was weak. I measured "fund-access" complaints with
two transfer issue labels, so deposits scored 0 % only because those labels do not exist for
deposit accounts. I wrote that limitation honestly, and after Mhamad's review we measured the same
theme with each product's own labels: sub-issues for deposits, issues for transfers, declared in one
settings block that the analysis and the dashboard both read. Since 2024, between 15.5 % and 36.1 %
of deposit complaints concern access to funds, depending on the definition, against about 11 % for
transfers, which is a lower bound because transfer issues have no sub-issues. I learned that the
definition of a measure is part of the result and has to be shown, not hidden.

## Working with Mhamad and Ali

We worked in sequential turns. Ali reviewed my Turn 2 pull request, and his comments are why CI was
green before the merge. Mhamad and Ali each reproduced my full historical load from an empty
environment, which proved it was repeatable on a second machine. In Turn 5 Mhamad's review found the
label problem above. I learned that a review is most useful when someone asks what a number really measures, and that one shared definition prevents the analysis and the dashboard from disagreeing.

## What I would do differently

I would test against the real source in the first days instead of after building everything, keep my
contribution log as I go rather than at the end, and make smaller commits spread over time.

## What I take away

Reliable data collection is mostly about the boring parts: manifests, completion markers, retries,
and the ability to run the same thing twice without creating duplicates. In analysis, the honest
answer is a range with its definition, not one number. In future work I will run against real data
early, use the same tool versions as CI, and show the definition next to every measure.
