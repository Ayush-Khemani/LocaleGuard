# External evaluation

The evaluator retains expected outcomes on the trusted side. The two CLI
commands serialize invoice inputs and score a recorded worker response.
Candidate execution requires a separately approved and verified runtime.

## Private fixture format

Schema version 1 uses a `cases` array. The example below is a public control.

```json
{
  "schema_version": 1,
  "cases": [
    {
      "id": "public-hu",
      "invoice": {
        "country": "HU", "currency": "HUF", "amount": "100000.00",
        "reference": "HU-1", "customer_id": ""
      },
      "expected": ["missing_customer_id"]
    }
  ]
}
```

Use unique case IDs, amounts as Decimal strings and ordered stable error
codes. Create one file per ticket and specification version. Have a
reviewer who did not develop the candidate check each expected outcome
against the written requirement, including unaffected locales and error
order. Record ticket version, frozen base commit, reviewer sign-off and
SHA-256 of the exact reviewed bytes in a private manifest. Candidate
authors see ticket requirements and visible examples during implementation.
Keep the private files and review history outside their workspaces. Freeze
all holdouts before the first trial and log any later revisions as a new
version. The case inputs go to the evaluator worker only after submission.

## Request and score

```sh
python -m localeguard holdout-request --holdout "$holdout_path" --sha256 "$holdout_digest" > "$request_path"
python -m localeguard score-holdout --holdout "$holdout_path" --sha256 "$holdout_digest" --response "$response_path"
```

The request contains schema version 1 and an ordered `invoices` array.
Case IDs, expected codes and the digest stay on the trusted side. The
worker returns schema version 1 and a `results` array, with one ordered
array of codes per invoice and null for a worker evaluation error. For
example, `{"schema_version":1,"results":[["missing_customer_id"]]}`.
The Python adapter `evaluate_request` handles Decimal reconstruction
and serialization for a validator already loaded by the worker.

Scoring exits 0 when all results match. Mismatches and per-case worker
errors produce a JSON report and exit 1. Invalid messages, wrong fixture
hashes and responses over 65,536 bytes produce a diagnostic and exit 1.
Retain requests, responses and detailed scores in private storage. The
score checks the submitted outputs. Runtime isolation and review of the
submission's behavior remain necessary for interpreting the result.

## Runtime acceptance

An operator selects the runtime and records its image digest or equivalent,
resource limits and lifecycle. Before candidate work, verify with trusted
canaries that outbound networking is unavailable, unrelated files and
credentials are absent, mounted inputs are read-only, writes are confined
to disposable scratch space, and the host enforces wall time, process,
CPU, memory and captured output bounds. Verify cleanup on success, failure
and timeout. Treat worker outputs as untrusted bytes and apply the capture
limit while receiving them. The 65,536-byte parser limit applies after
capture. Bind each response to the submitted patch digest and frozen
request in the trial controller and keep raw outputs private.

The current managed Cloud Docker daemon reports `cgroup_driver=none` with
memory, PID and CPU quota controls unavailable. Bubblewrap could not set up
its user namespace because the UID map was read-only. Those checks leave
candidate execution blocked in this environment.
