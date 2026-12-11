# Matched pilot draft

Status is draft. Registration follows verified runtime isolation,
independent holdout review and approval of the budget and resources.

Use all five version 1 tickets. Propose one fresh session per arm per ticket
for an operational pilot, for ten scheduled attempts. Counterbalance which
arm runs first across tickets using a recorded random seed. Keep this pilot
separate from any later expanded study. The baseline receives the common
ticket and visible repository tests. The treatment receives those same
inputs plus the LocaleGuard verification workflow. Freeze and publish the
exact difference in visible contexts when releasing results.

Before any attempts, record exact model and version, prompt hashes, base
commit, tool permissions, per-run time and token limits, total spend cap,
frozen evaluator version and private holdout digests. Both arms use the
same execution and scoring conditions. An operator must approve the
manifest and planned run order before launch.

Report all scheduled and attempted runs, plus reasons for anything never
started. For attempts that start, primary success requires a valid patch
that passes every hidden case. Timeouts, invalid submissions and incomplete
runs count in the attempted denominator. Report those categories separately
from target failures, unaffected-locale regressions and evaluator errors.
If the evaluator becomes unavailable or the approved budget cannot cover
the next run, stop and retain the incomplete run record. Report paired
outcomes by ticket and treat the pilot as descriptive.
