# Instance-data workflow fixtures

Run the reusable workflow's shell steps locally against disposable Git repositories:

```sh
python3 tests/test_instance_data_workflow.py /path/to/reviewed/katala-os/scripts \
  --gate-ref FULL_KATALA_OS_COMMIT_SHA
```

Requirements: Python 3, Bash 4 or newer on `PATH`, Git, `sha256sum`, and the shell
utilities used by the canonical gate. No Python packages or build are needed.
Use the canonical `check-no-instance-data.sh` and `test-check-no-instance-data.sh`
from the specified immutable commit. The test reports their SHA-256 digests;
the argument labels the provenance and does not independently authenticate it.
Review these executable inputs before running them. Do not vendor the scanner
here: its authoritative implementation remains in `katala-os`.

The fixture extracts the existing workflow's three shell commands. A local curl
function supplies the canonical files, an HTTP-404 transport failure, or an invalid
body. All other shell commands run unchanged. This adapter only supports the
current simple workflow layout; it is not a YAML parser or Actions emulator.

It checks safe caller content, rejection of synthetic credential and instance
address canaries, redaction of the credential, recovery after changing the content,
failure when the implementation cannot be fetched, rejection of a non-script body,
and recovery after restoring the fetch. Canonical self-test counts and skips are
reported separately. A skip is not a successful check.

## Evidence and remaining GitHub verification

Issue: <https://github.com/katalalab/.github/issues/6>

Local shell checks do not prove reusable-workflow resolution, checkout identity,
job dependencies, permissions, or GitHub job failure/recovery. For a GitHub canary
run, first select an existing private validation repository or an explicitly
approved canary, its visibility, allowed Actions runs and cost limit. Keep unsafe
fixtures synthetic, and do not add them to a public repository without approval.

Record these separately for each run:

- Caller commit SHA and reusable workflow commit SHA.
- Immutable `gate-ref`, both downloaded script digests, run ID and attempt.
- Safe input: fetch, self-test and scan actually execute and succeed.
- Unsafe credential and instance input: scan fails with the expected class and
  redacted output; a downstream acceptance/deployment job cannot proceed.
- Missing implementation ref: fetch fails, subsequent steps do not execute.
- Repaired caller/ref: a new run targets the repaired commit, executes all required
  steps and succeeds. Re-running an old failed commit does not verify a new fix.

Retain job URLs and logs, expected and actual exit status, execution time and
environment. Any omitted case needs a recorded reason and decision owner.

## CI proposal for review

After the validation repository and budget are approved, run a small bounded
fixture job with `contents: read`, no secrets, a short timeout, and immutable
workflow and implementation refs. Fetch only the two scripts and record their
digests. Add no dependency installs or repository-wide build for this check.
Keep the offline fixture result distinct from the real Actions acceptance runs.
Review changes to the fixture adapter together with workflow changes. Decide
which caller checks become required separately; this test does not modify branch
protection, required checks, or rollout policy.
