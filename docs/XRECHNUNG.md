# XRechnung regression review

LocaleGuard compares two versions of an invoice batch using the same pinned
KoSIT validator. An SAP team can use this workflow when reviewing a change
to German electronic-invoice generation or mapping. The demonstration uses
public KoSIT test invoices. SAP tenant access is unnecessary for the demo.
[SAP Document and Reporting Compliance documentation](https://help.sap.com/docs/SAP_S4HANA_CLOUD/e2d057b7b4df44ba941a040d4dda2956/deb1fb7a60a9429dbc875721eed4c079.html)

## Run the public example

Use Python 3.11+ and Java 11+. Setup needs network access to the pinned
GitHub release assets. Once installed, the comparison needs only local files.
Run these commands from the repository root.

```sh
python -m localeguard xrechnung-setup --toolchain private/kosit --with-fixtures
python -m localeguard xrechnung-demo --toolchain private/kosit --out private/demo-report
```

The demo exits **1** because it deliberately introduces a regression and
includes an unmatched case. It also shows an improvement, a persistent
failure and a passing unchanged invoice. Removing the CII buyer reference
triggers KoSIT rule `BR-DE-15` at the emitted XPath. The UBL control
continues to pass. Informational findings can be present in accepted
invoices. LocaleGuard reads the actual KoSIT acceptance decision.

The demo extracts two public fixtures from release `v2026-08-31`, records
their paths and the archive digest in `fixture-provenance.json`, and
creates local variations. These invoices and variations are public test
data, with no SAP tenant involved. The upstream repositories list
Apache-2.0 licenses. Their release assets and raw reports are downloaded
or generated locally. [KoSIT validator](https://github.com/itplr-kosit/validator/releases/tag/v1.6.3) · [Configuration](https://github.com/itplr-kosit/validator-configuration-xrechnung/releases/tag/v2026-08-31) · [Test suite](https://github.com/itplr-kosit/xrechnung-testsuite/releases/tag/v2026-08-31) · [Test suite license](https://github.com/itplr-kosit/xrechnung-testsuite/blob/master/LICENSE)

## Compare batches

```sh
python -m localeguard xrechnung-compare --toolchain private/kosit \
  --before path/to/before --after path/to/after --out private/review-001
```

Use the same filename stem for the same case in each flat directory.
Matching is case-sensitive. XML filename extensions are case-insensitive.
Files that exist on just one side receive their own classification.
The output directory must be new. The checker supports the standard
XRechnung 3.0 profile for CII and UBL Invoice. Extensions, credit notes
and other profiles are outside this first version.

| Output | Contents |
|---|---|
| `report.txt` | Readable case transitions and per-side KoSIT findings |
| `report.json` | Sorted case records, input hashes, KoSIT pins, transitions and report paths |
| `raw/before/`, `raw/after/` | Unmodified KoSIT reports, including upstream timestamps and execution paths |

JSON represents an unavailable rule ID or XPath with `null`. It only
reports locations emitted by KoSIT. Raw report XML can include invoice
content. Keep it and any real invoice inputs in approved private storage.
The demo and CI use public test data.

| Exit | Meaning |
|---|---|
| 0 | All inputs paired, evaluation complete, and no new invoice rejection |
| 1 | At least one pass-to-fail transition or unmatched invoice |
| 2 | Evaluation incomplete or invalid invocation |

An unchanged rejection remains visible as a persistent failure. It can
still be a release concern. Exit 0 measures newly rejected invoices.

## Verify

```sh
LOCALEGUARD_KOSIT_DIR="$PWD/private/kosit" python -m unittest discover -s tests -v
```

The integration test runs the real validator. Without the environment
variable, only the KoSIT integration tests are skipped.

## Reproduce the generator bug

```sh
python -m examples.xrechnung_generator.reproduce \
  --toolchain private/kosit --out private/generator-review
```

In the exercise, a generator omits a valid buyer reference when a purchase
order is absent. It should write the supplied buyer reference independently
of the purchase order. The harness applies the reviewed one-line source
patch and regenerates both cases using the public CII template. KoSIT
reports `BR-DE-15` before the repair and accepts the regenerated invoice.
A separate check compares the emitted buyer reference with the supplied
value, which tests mapping correctness even when an incorrect nonempty
value could pass validation. The order-present case remains accepted.

The pinned CII rules can distinguish namespace prefixes for an exception
in `PEPPOL-EN16931-R008`. The generator preserves the relevant prefixes
so serialization does not introduce a second fault. The harness runs only
its bundled, reviewed patch. The exercise and its fix are public controls,
and no model was involved in this result.

## Hosted report review

The Vercel site runs both public examples during its build and publishes
their normalized reports. Start with the verdict, use **Needs review** to
filter to cases requiring attention, and select an invoice to see before/after
decisions and validator evidence. Switch examples or use **Open report** to
open a JSON report from a local run. Opening a local report does
not upload it. The CLI handles XML validation and raw report retention.

Run `python3 -m web.build` to build the same application locally.
The output is `web/dist`. The build uses installed Java when available
and verifies a pinned Temurin Linux x86-64 JRE when it needs to fetch one.
