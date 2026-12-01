# Unblocking the response-producer question

Question: why did the clean constraint leave two producers, and how can research
continue if their metric cannot tell them apart?

The actual RecoverResponseGeometry execution constructed two opposite-sign clean
diagonal R matrices with Lambda=11/4 and zeta=sqrt(2). Both gave
g=diag(121/32,121/32,121/16). Their determinants were -1331/128 and +1331/128.
PRODUCERS.json is a checked numeric extraction from that execution. Its parent
manifest/witness hashes and extraction pointer are retained. NULL_CONTRACT.json
records the canonical source, relevant lines and original byte hash.

The old question was blocked by its aperture: g(R)=g(-R). The positive next
operation is to measure and retain det(R) before discarding R, rather than to
declare the producers identical or try harder on the same metric output.

## Run the two cases

Describe ReadoutTransport with pie_tools. Bind case_source to erased.json or
retained.json beside this file, using its current path and SHA-256. Route the
filled pie.intake.readouttransport form and execute the returned action under
the current task's authorization. Consume the actual witness and return it.
The nested ./ source references are portable within this directory.

Both cases preserve exactly the same source states and visible metric aperture.
Their derived signature is x=(g00,g11,g22,det_R). This is a declared chart of the
two supplied clean producers, not a coordinate system for all possible R.

The visible map A=[I_3|0] has kernel span((0,0,0,1)). The nonzero difference
between these two signatures lies in that kernel.

- erased.json also discards the determinant carrier. Joint rank is 3; result
  LOCALLY_NULL_JOINTLY_LOST. The executor locates the missing carrier and gives
  no inverse.
- retained.json carries the determinant as a complementary channel. Joint rank
  is 4; result LOCALLY_NULL_RECOVERABLE, with an actual left inverse. The two
  signatures are recoverable while their visible metric remains identical.

The source determinant probe distinguishes them; the downstream metric-volume
probe does not. The determinant is measured from source R. It is not recovered
from the metric's erased sign, nor granted to an observer that has only g.

## What was learned

Null analysis changed the research operation: preserve an available upstream
distinction and admit a joint read. It did not require a new theory or a preferred
orientation. This unblocks comparison/continued construction, while the physical
orientation choice and full functional-action pullback remain separate questions.

The two cases were executed through native ReadoutTransport, with 14 checks on
same-source preservation, aperture blindness, missing-carrier diagnosis and actual
joint recovery. No kernel, comparator, model or decoder was changed.
