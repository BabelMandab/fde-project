# Workflow success metrics

Choose one primary outcome metric with the customer; use supporting safety and reliability measures to prevent local optimization from hiding downstream harm.

| Metric | Definition | How to establish baseline |
|---|---|---|
| Time to first action | Time from source event creation to first meaningful operator action | Sample existing ticket / billing records |
| Time to resolution | Time from event creation to accepted resolution | Compare equivalent workflow cohorts |
| Manual handling time | Active operator minutes per case | Time study or workflow-system timestamps |
| SLA attainment | Share of in-scope cases acted on within the agreed SLA | Query historical cases |
| Recommendation precision | Correct accepted recommendations / all accepted recommendations | Human-labelled shadow-mode sample |
| False-positive rate | Incorrect high-priority recommendations / all high-priority recommendations | Adjudicate urgent recommendations |
| Manual-review rate | Share sent to a human because of uncertainty or unsupported type | Workflow run decision metadata |
| Duplicate suppression | Duplicate deliveries not creating a second workflow | Provider retry test and event-store counts |
| Connector success rate | Successful provider responses / attempted connector calls | Connector telemetry after live integration |
| Approval backlog age | Age of oldest pending human approval | Workflow run timestamps |

## Launch scorecard

Record the values before and after rollout; do not invent a percentage improvement.

| Measure | Baseline | Target | Actual | Window | Owner |
|---|---:|---:|---:|---|---|
| Primary workflow outcome | TBD | TBD | TBD | TBD | Business owner |
| Recommendation precision | TBD | TBD | TBD | Shadow period | Operations |
| False-positive rate | TBD | TBD | TBD | Shadow period | Operations |
| p95 processing latency | TBD | TBD | TBD | Daily | Engineering |
| Connector error rate | TBD | TBD | TBD | Daily | System owner |
| Approval backlog age | TBD | TBD | TBD | Daily | Operations |

## Stop conditions

Pause live execution if the false-positive rate breaches the customer-approved limit, audit events are missing, the connector error rate exceeds its threshold, tenant boundaries cannot be demonstrated, or the rollback path fails. The exact thresholds and owners must be agreed with the customer before launch.
