#!/usr/bin/env python3
"""Build data/processed/potential_factors.json: the country-level factors the per-feedstock CDR
potential needs (engine_core.feedstock_potentials).

  manure_share        FAOSTAT managed share of excreted manure N (treated N / excreted N, Livestock
                      Manure domain, 2021-23 mean) for countries whose manure record is whole-herd
                      excretion. Records that are already confined/managed-only are absent (share 1).
  msw_recycle_pct     recycled + composted share of MSW (country record's msw_treatment), used by
                      sub-national records that carry no treatment shares of their own.
  us_subnational_msw_scale   EPA national MSW (the USA country record) / sum of the US state
                      records, which over-count (state-reported totals include non-MSW streams).

The FAOSTAT extract and the per-record basis classification are maintained in the sibling
cdr-potential-map repo (data/interim/faostat_manure_managed.csv, bicrs_manure_basis.csv); this
script copies what the engine needs so the BiCRS Map rebuilds without that repo. Re-run it only
when those inputs or the country MSW records change."""
import csv
import json
import os
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")
SIB = os.path.join(os.path.dirname(ROOT), "cdr-potential-map", "data", "interim")
OUT = os.path.join(PROC, "potential_factors.json")


def num(x):
    return (x.get("value") if isinstance(x, dict) else x) or 0.0


def main():
    feeds = json.load(open(os.path.join(PROC, "feedstocks.json")))
    share = {}
    for r in csv.DictReader(open(os.path.join(SIB, "faostat_manure_managed.csv"))):
        if r["window"] == "mean3" and r["iso3"] != "CHN_MAINLAND" and r["managed_share"]:
            share[r["iso3"]] = float(r["managed_share"])
    basis = {r["iso3"]: r["basis"] for r in csv.DictReader(open(os.path.join(SIB, "bicrs_manure_basis.csv")))}
    med = statistics.median(share.values())
    manure, filled = {}, []
    for iso, b in sorted(basis.items()):
        if b != "whole-herd excretion":
            continue
        if iso not in share:
            filled.append(iso)
        manure[iso] = round(share.get(iso, med), 4)
    recycle = {}
    for r in feeds:
        t = r.get("msw_treatment") or {}
        if r.get("level") == "country" and t.get("recycle_compost_pct") is not None:
            recycle[r["id"]] = float(t["recycle_compost_pct"])
    usa = num(next(r for r in feeds if r["id"] == "USA")["msw_total_mt"])
    states = sum(num(r["msw_total_mt"]) for r in feeds
                 if r.get("level") == "subnational" and r.get("parent") == "USA")
    out = {"_meta": {"source": "scripts/build_potential_factors.py",
                     "manure": "FAOSTAT Livestock Manure, treated N / excreted N, 2021-23 mean; whole-herd records only",
                     "manure_default_share": round(med, 4), "manure_median_filled": filled,
                     "usa_country_record_manure": "confined/managed only (share 1); US state and county records are whole-herd"},
           "manure_share": manure, "manure_share_us_subnational": round(share["USA"], 4),
           "msw_recycle_pct": recycle,
           "us_subnational_msw_scale": round(usa / states, 4)}
    json.dump(out, open(OUT, "w"), indent=1)
    print(f"wrote {OUT}: {len(manure)} manure shares (median-filled {filled}), {len(recycle)} recycle shares, "
          f"US sub-national MSW scale {usa:.0f}/{states:.1f} = {usa / states:.3f}")


if __name__ == "__main__":
    main()
