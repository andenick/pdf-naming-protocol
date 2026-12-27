# pdf-naming-protocol · Second Kaizen review

Reviewed `4fb8bca7600008c95faa1875a46fff56735e1fac` on `kaizen/2026-12-26`. The first review logged **STATIC** for its selected check. This review records **PASS** for the scope below.

## Evidence

After rejecting eight additional ambiguous or unsafe fixtures, 30 synthetic files produced 20 proposals, eight review holds and two exclusions. The second pass proposed zero further moves. All names and fingerprints survived reversal. The tests also reject invalid paths and duplicate inputs. Verification now matches all 4 provenance entries with automatic CRLF conversion both enabled and disabled.

## Discriminating controls

On the original branch 4 of 4 output checks failed with automatic CRLF conversion enabled. The default byte-preserving copy was clean. After the attributes change each checkout rejected a one-byte mutation, a duplicate catalogue entry and a metadata-only tree change. Original package and manifest bytes were untouched.

## Reproduction

Run from a clean temporary checkout with the stated dependencies. Preserve the original inputs and earlier review records.

```sh
python3 -I -B tests/verify_package.py && python3 -I -B tests/test_plan_names.py
```

## Open scope

Single high-confidence readings only. OCR, multiple reviews, live moves and registry repair are outside the demo.

This is a scoped engineering check. The original data, application, device and release gates still apply. No metric limit was relaxed.
