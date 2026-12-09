---
name: astro-search
description: Search public telescope data (NASA Roman, JWST, Hubble, TESS, Rubin/LSST, Euclid, Gaia, ZTF...) for new things - asteroids/moving objects, brown dwarfs, variable stars, transients, colour outliers - using AWS spot compute for the bulk work and a Claude review swarm (Haiku -> Sonnet -> Opus) on Sean's subscription to vet image crops. Use when Sean wants to "do astronomy", look for discoveries in a new data release, analyse telescope images, find asteroids/brown dwarfs/variables, or re-run/extend the Roman search. Reuses the working infrastructure in ~/code/roman-search (cost-capped EC2, unattended driver, auto-relaunch, fixer agents, dashboard).
---

# astro-search: amateur discovery searches in public telescope data

First built 2026-12-08/09 for NASA Roman's first public data (`~/code/roman-search`, read its CLAUDE.md).
Everything there works end to end; **start a new search by copying that project, not from scratch.**

## Before anything: cost + approval
- Estimate the AWS cost and get Sean's explicit cap with AskUserQuestion (Roman: approved $100, actual ~$9.50
  for 216k catalogs, about 16 instance-hours of r6a.8xlarge spot). Record the approval in the project CLAUDE.md.
- Claude review runs on Sean's subscription via `claude -p` (no API bill). Sean wants it "token maxed":
  big candidate lists are fine, the subscription is the budget. He wants failures fixed by agents, not pings.
- Reading public AWS Open Data buckets is free **in-region** (stpubdata etc. are us-east-1). Downloading
  to this PC costs egress (~$0.09/GB), so do bulk reads on EC2 in us-east-1, bring back only small outputs.

## Where the data is
- **Roman**: `s3://stpubdata/roman/public/<program>/{L2,L3,L4}/` anonymous. L2 `*_cal.asdf` (~250 MB/detector
  exposure), L3 skycell coadds (huge, skip), L4 `*_cat.parquet` per-exposure source catalogs (~4 MB; parquet
  schema metadata holds all exposure meta: time, filter, detector, s_region footprint). Read the YAML header of
  an ASDF with an HTTP range request instead of downloading it (programs.py).
- **JWST/HST/TESS**: also in `s3://stpubdata/` (MAST public datasets). Gaia, 2MASS, WISE, PanSTARRS: catalogs
  via astroquery or the AWS/IRSA open data buckets. Check `aws s3 ls --no-sign-request` first.
- **Work from the catalogs first** (cheap, small), only touch images for crops of final candidates.
- Count/size a bucket before planning (count_bucket.py, parallel boto3 UNSIGNED listing).

## Pipeline shape (copy it)
1. `index.py`: one row per exposure (quality: star ellipticity/FWHM, depth, pointing, time, filter, footprint).
   Everything downstream groups from this index. ProcessPool (not threads: GIL), 30 procs x 12 threads S3.
2. Searches, each resumable per group (skip groups whose output file exists):
   - movers (`mover.py`, `run_movers.py`): orphans seen in one exposure only, KD-tree seed pairs, linear tracks.
   - variability (`variability.py`): light curves per field, flags transient/flare/bump/dip/high-scatter.
   - colours (`colors.py`): multi-filter master list, brown dwarf cuts + kNN colour outliers.
3. `cands.py`: rank + cap per kind (Roman: 3000 movers, 1500 per other kind), crop panel specs as JSON.
4. `crops.py`: 64x64 px cut-outs from L2 images (WCS invert), asinh stretch, labelled PNG panels.
5. `review.py`: Claude swarm. Tier 1 Haiku on everything (batches of 12), tier 2 Sonnet on real/unsure
   interest >= 5 (batches of 6), `claude -p --allowedTools Read --output-format json`, cached per batch,
   stops on usage limits and resumes. Then Opus writes `data/report.md` and t3-msg sends it to Sean.

## Infrastructure to reuse (all in ~/code/roman-search)
- `aws_ctl.py`: setup (key, SG ssh-from-my-IP, private results bucket, instance role), `launch --hours H`
  (spot, bid ceiling, InstanceInitiatedShutdownBehavior=terminate, `shutdown -h +N` dead-man switch in
  user-data), `status`, `terminate`, `watchdog` (ledger of upper-bound spend; kills at 90% of cap).
  Change PROJECT/BUCKET constants for a new project. IAM user claude-1 (AdministratorAccess, no Cost Explorer).
  Spot vCPU quota is 32 (one 8xlarge at a time; a terminating instance still counts for a minute or two).
- `pipeline.sh`: runs steps, syncs to S3 after each step AND every 10 min in the background.
- `orchestrate.py` (systemd user service): waits for PIPELINE_DONE, relaunches on spot reclaim (resume.sh),
  stall check (log unchanged 60 min), terminates EC2, downloads, runs reviews, report, message.
  `escalate()` opens a T3 thread with an acting Opus fixer (`t3-msg --act --no-notify`) instead of pinging Sean.
- `resume.sh <ip>`: bootstrap a fresh instance from S3 state and restart the pipeline.
- `dashboard/`: stdlib server + phone page (stages, progress, spend chart, verdicts, top candidates),
  systemd + Tailscale Serve (Roman: :8449).
- Timers: `<name>-watchdog.timer` every 5 min.

## Do
- **Validate every detector with injection tests and scrambles before scaling up.** Plant fake objects into
  real catalogs and check recovery (Roman movers: 39/40, 0 false); re-run with scrambled exposure times to
  measure chance alignments. Without this, 5-exposure groups gave 61 tracks that were all chance.
- **Filter bad exposures first**: commissioning/early data has smeared exposures (median star ellipticity
  > 0.22), WCS offsets of ~0.1" between exposures (align on bright stars), missing PSF fits on bright stars
  (fall back to centroids).
- **Test on a sample locally, then profile one worst-case group** (densest field) before the full run.
  Vectorize everything per-source; any Python loop over sources will take hours in crowded fields.
- Skip or cap ultra-crowded fields (Galactic bulge, LMC) for transient work: catalogs there are inconsistent.
- Check footprints (s_region polygons) before calling something a "non-detection" / dropout.
- Pre-check commands that background work over ssh: `ssh -n host 'cd dir; setsid nohup cmd >log 2>&1 </dev/null &' >/dev/null`.
- Give the review swarm per-kind guidance on what real vs artifact looks like, and a control panel
  (e.g. mover "start spot, last time" should be empty).
- For movers, check JPL SB Ident (https://ssd-api.jpl.nasa.gov/sb_ident.api) for known asteroids; remember
  observer parallax for spacecraft at L2 (~1.5 million km). For stars, SIMBAD/Gaia cross-match.
- Say "candidate", never "discovery". Confirmation = catalog checks + follow-up imaging.

## Don't
- Don't `cd x && cmd &` over ssh: the backgrounded subshell holds ssh's stdout, the call never returns
  (this made the driver terminate 3 healthy instances).
- Don't `pkill -f <pattern>` from a shell whose command line contains the pattern (kills itself). Use PIDs.
- Don't use ThreadPool for CPU work (GIL); use ProcessPool.
- Don't rely on the first spot instance surviving: ~every few hours one got reclaimed
  (instance-terminated-no-capacity). Save often, make every step resumable.
- Don't use sudo/root remotely: Sean's root-approval hook blocks it in bypass mode (py-spy needs root, so
  profile with cProfile + signal.alarm instead).
- Don't download L3 coadds or whole image sets; don't egress large data to this PC.
- Don't trust bright "transients" in crowded fields, or slow extended "movers" far from the ecliptic.

## Ideas not yet built
- Image differencing (deeper than catalogs: Roman bulge catalogs stop at ~19 AB while images go far deeper).
- Shift-and-stack for faint slow movers; proper-motion search across epochs for nearby brown dwarfs.
