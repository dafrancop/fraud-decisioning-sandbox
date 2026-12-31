# Andina Bank Fraud Decisioning Sandbox Implementation Pack

Status: Green

## Scope and disclaimer

This project simulates a real-time fraud platform implementation with synthetic data and invented rules. It is not a Visa Protect or Featurespace implementation and does not represent either product's private API or scoring logic.

## Contents

1. Client status and handover
2. Solution and interface
3. Testing and acceptance
4. Defects and changes
5. Risks, decisions and prerequisites
6. Operations
7. Kickoff workshop agenda

## 1. Client status and handover

### Client status update

Overall status: Green.

Completed: AWS_IAM authentication, hardened contract, CR-001, CR-002, velocity rule, S3 batch processing, structured logging, 15-case SIT, defect retests, and UAT.
Open High risks: None.
Open High defects: None.
Next action: Andina Bank reviews the evidence and records simulated acceptance.

### Actualización de estado para el cliente

Estado general: Verde.

Completado: autenticación AWS_IAM, contrato reforzado, CR-001, CR-002, regla de velocidad, procesamiento por lotes en S3, registros estructurados, SIT de 15 casos, repetición de pruebas de defectos y UAT.
Riesgos altos abiertos: Ninguno.
Defectos altos abiertos: Ninguno.
Próxima acción: Andina Bank revisa la evidencia y registra la aceptación simulada.

### Handover summary

The secured sandbox is ready for simulated acceptance with traceable configuration, test, defect, log, and support evidence.

### Resumen de entrega

El entorno seguro está listo para la aceptación simulada con evidencia trazable de configuración, pruebas, defectos, registros y soporte.

## 2. Solution and interface

### Interface contract

Method: `POST`.
Authentication: `AWS_IAM` with AWS Signature Version 4.
Content type: `application/json`.
#### Request fields

| Field | Type | Required |
| --- | --- | --- |
| `transaction_id` | String | Yes |
| `amount_minor` | Positive integer | Yes |
| `currency` | Uppercase configured ISO 4217 string | Yes |
| `origin_country` | Uppercase configured ISO 3166 alpha-2 string | Yes |
| `destination_country` | Uppercase configured ISO 3166 alpha-2 string | Yes |
| `card_id` | Non-empty string; turns on the velocity check | No |

#### Successful response fields

| Field | Type |
| --- | --- |
| `transaction_id` | String |
| `decision` | String: `APPROVE`, `REVIEW`, or `DECLINE` |
| `reason_code` | String |
| `risk_score` | Integer |

#### Error responses

| HTTP status | Error code | Meaning |
| --- | --- | --- |
| 400 | `INVALID_JSON` | The body is malformed JSON or contains a non-standard numeric constant. |
| 400 | `INVALID_BODY` | The parsed JSON body is not an object. |
| 400 | `MISSING_FIELDS` | One or more required fields are absent. |
| 400 | `INVALID_AMOUNT` | `amount_minor` is not a positive finite integer. |
| 400 | `INVALID_COUNTRY` | A country code is lowercase, malformed, or unsupported. |
| 400 | `INVALID_CURRENCY` | The currency code is lowercase, malformed, or unsupported. |
| 400 | `INVALID_CARD_ID` | `card_id` is present but is not a non-empty string. |

#### Decision order

The first rule that matches wins.

| Order | Condition | Decision | Reason code | Score |
| --- | --- | --- | --- | --- |
| 1 | Cross-border and amount at or above the decline threshold | DECLINE | `HIGH_VALUE_CROSS_BORDER` | 95 |
| 2 | Fourth or later request for the same `card_id` within 10 minutes | REVIEW | `VELOCITY_EXCEEDED` | 78 |
| 3 | Amount at or above the review threshold, or cross-border | REVIEW | `HIGH_VALUE_OR_CROSS_BORDER` | 78 |
| 4 | Anything else | APPROVE | `LOW_SIMULATED_RISK` | 20 |

Rules that depend on a cross-border payment apply while `CROSS_BORDER_REVIEW` is `true`.

#### Velocity rule

Each valid request with a `card_id` is stored in the DynamoDB table `andina-card-velocity`. The function counts that card's requests from the previous 10 minutes before storing the new one. Records expire through time to live.

#### Batch interface

Upload a CSV to the `input/` folder of the batch bucket. The same function reads it, applies the same validation and decision rules, and writes `output/<file name>-results.csv` with `transaction_id`, `decision` and `reason_code`. An invalid row is returned as `ERROR` with its error code, and the other rows are still processed. Batch rows carry no `card_id`, so the velocity rule does not apply to them.

### Single sign-on in a real rollout (OIDC or SAML)

Fraud analysts sign in through Andina Bank's identity provider instead of using IAM-user keys. OIDC or SAML federation maps approved analyst groups to application roles, and the platform issues short-lived sessions after MFA. Role-based access separates case review, rule administration, audit, and support duties. Joiner, mover, and leaver events remain owned by the bank's identity team, while access logs feed the audit process.

## 3. Testing and acceptance

### Authentication retest evidence

| ID | Test | Expected | Observed | Date |
| --- | --- | --- | --- | --- |
| AUTH-01 | Unsigned browser request | HTTP 403 | HTTP 403 | 2026-12-29 |
| AUTH-02 | Signed Postman request | HTTP 200 | HTTP 200, SANDBOX_STATIC_RESPONSE | 2026-12-29 |

#### AUTH-01: Unsigned request rejected

![Browser showing 403 Forbidden](../evidence/auth-01-unsigned-403.png)

#### AUTH-02: Signed request accepted

![Postman showing 200 OK](../evidence/auth-02-signed-200.png)

Conclusion: Only signed requests from a permitted identity reach the function. R-001 is closed.

### SIT results

Final regression on 2026-12-30 with Newman, after the velocity and batch changes: 15 cases, 45 assertions, 0 failures. Slowest response 364 ms against a target below 2000 ms. `SIT-013` and `SIT-014` were added to retest DEF-002 and DEF-003, and `SIT-015` to test CR-002.

| Case ID | Expected | Observed | Status |
| --- | --- | --- | --- |
| SIT-001 | 200 APPROVE | 200 APPROVE | Passed |
| SIT-002 | 200 REVIEW | 200 REVIEW | Passed |
| SIT-003 | 200 REVIEW | 200 REVIEW | Passed |
| SIT-004 | 400 INVALID_BODY | 400 INVALID_BODY | Passed |
| SIT-005 | 400 INVALID_AMOUNT | 400 INVALID_AMOUNT | Passed |
| SIT-006 | 400 INVALID_AMOUNT | 400 INVALID_AMOUNT | Passed |
| SIT-007 | 400 INVALID_JSON | 400 INVALID_JSON | Passed |
| SIT-008 | 400 INVALID_JSON | 400 INVALID_JSON | Passed |
| SIT-009 | 400 INVALID_COUNTRY | 400 INVALID_COUNTRY | Passed |
| SIT-010 | 400 INVALID_COUNTRY | 400 INVALID_COUNTRY | Passed |
| SIT-011 | 400 INVALID_CURRENCY | 400 INVALID_CURRENCY | Passed |
| SIT-012 | 400 INVALID_CURRENCY | 400 INVALID_CURRENCY | Passed |
| SIT-013 | 400 MISSING_FIELDS | 400 MISSING_FIELDS | Passed |
| SIT-014 | 400 INVALID_AMOUNT | 400 INVALID_AMOUNT | Passed |
| SIT-015 | 200 DECLINE | 200 DECLINE | Passed |

![Newman summary: 15 iterations, 0 failures](../evidence/sit-results-newman.png)

### Velocity test

Final run on 2026-12-30 with Newman, on the deployed code: 4 requests for one card, 12 assertions, 0 failures, slowest response 561 ms. The first three returned `LOW_SIMULATED_RISK` and the fourth returned `VELOCITY_EXCEEDED`. The first run failed because the velocity function was defined but never called; calling it fixed the result.

### Batch test

Run on 2026-12-30 by uploading `transactions.csv`. All four rows matched.

| Transaction | Expected and observed | Reason code | Status |
| --- | --- | --- | --- |
| BATCH-001 | APPROVE | `LOW_SIMULATED_RISK` | Passed |
| BATCH-002 | REVIEW | `HIGH_VALUE_OR_CROSS_BORDER` | Passed |
| BATCH-003 | DECLINE | `HIGH_VALUE_CROSS_BORDER` | Passed |
| BATCH-004 | ERROR | `MISSING_FIELDS` | Passed |

### UAT evidence

| ID | Business scenario | Acceptance criterion | Observed | Status |
| --- | --- | --- | --- | --- |
| UAT-001 | Valid CO-to-US payment below the threshold | REVIEW with an explainable cross-border reason | REVIEW with HIGH_VALUE_OR_CROSS_BORDER | Passed |

![UAT-001: Colombia to United States payment returns REVIEW](../evidence/uat-001-review.png)

Customer acceptance decision: Ready for simulated acceptance.

### Operational log evidence

Saved query `Andina recent decisions`: TX-1001 approved and TX-1005 rejected with MISSING_FIELDS.

![Recent decisions in CloudWatch](../evidence/logs-recent-decisions.png)

## 4. Defects and changes

### DEF-001: Negative amount accepted

- Status: Closed.
- Severity: High.
- Steps: Send `TX-1002` with `amount_minor` set to `-1000`.
- Expected: HTTP 400 with `INVALID_AMOUNT`.
- Actual: HTTP 200 with `APPROVE`.
- Root cause: The handler never checks that `amount_minor` is greater than 0, so negative amounts fall through to APPROVE.
- Fix: `validate()` now rejects zero, negative, Boolean, decimal, non-finite, and non-integer amounts.
- Retest: `SIT-005` passed on 2026-12-30 (HTTP 400 `INVALID_AMOUNT`).

### DEF-002: Payment without currency is approved

- Status: Closed.
- Severity: High.
- Steps: Send signed `TX-1005` with `amount_minor` 999999, both countries `CO`, and no `currency` field.
- Expected: HTTP 400 with `MISSING_FIELDS`, listing `currency`.
- Actual: HTTP 200 with `APPROVE`.
- Root cause: The handler never checked that `currency` was present.
- Fix: `validate()` now rejects requests missing any of the five required fields.
- Retest: `SIT-013` passed on 2026-12-30 (HTTP 400 `MISSING_FIELDS`).

### DEF-003: Boolean amount is approved

- Status: Closed.
- Severity: High.
- Steps: Send signed `TX-1004` with `amount_minor` set to `true`.
- Expected: HTTP 400 with `INVALID_AMOUNT`.
- Actual: HTTP 200 with `APPROVE`.
- Root cause: The handler never checked the type of `amount_minor`, and Python treats `true` as 1.
- Fix: `validate()` now rejects Booleans and any amount that is not a positive integer.
- Retest: `SIT-014` passed on 2026-12-30 (HTTP 400 `INVALID_AMOUNT`).

### CR-001: Externalize decision rules

- Before: Threshold and country comparison were embedded in Python.
- After: Lambda environment variables hold the threshold, cross-border switch, and supported ISO codes.
- Evidence before: DEF-001, DEF-002 and DEF-003 responses.
- Evidence after: `SIT-001` (999999) returns APPROVE, `SIT-002` (1000000) returns REVIEW, and `SIT-003` (CO to US) returns REVIEW.
- Result: Passed.

### CR-002: Decline high-value cross-border payments

- Business reason: Reduce exposure while Andina Bank investigates high-value cross-border payments.
- Rule: DECLINE when `amount_minor` reaches `DECLINE_THRESHOLD_MINOR` and `CROSS_BORDER_REVIEW` is `true` for a cross-border payment.
- Configured sandbox threshold: `5000000` minor units.
- Reason code: `HIGH_VALUE_CROSS_BORDER`.
- Expected false-positive impact: Some legitimate high-value cross-border payments that previously reached REVIEW now reach DECLINE.
- Mitigation: Monitor the reason-code volume and require change control before adjusting the threshold.
- Client approval: Approved for this synthetic sandbox by the Andina Bank product owner.
- Regression scope: Existing 14 SIT rows plus the new DECLINE case (SIT-015).
- Test result: Passed on 2026-12-30. `SIT-015` returned DECLINE and the 14 earlier cases still passed.
- Batch comparison: `BATCH-003` returned DECLINE with `HIGH_VALUE_CROSS_BORDER`, so the batch path applies the same rule.
- Final regression totals (2026-12-30, after the velocity and batch changes):

| Run | Cases | Assertions | Failures |
| --- | --- | --- | --- |
| SIT matrix | 15 | 45 | 0 |
| Velocity | 4 | 12 | 0 |
| Batch rows | 4 | 4 expected results matched | 0 |

![Final regression run and batch results](../evidence/final-regression.png)

| ID | Decision | Reason | Owner | Date |
| --- | --- | --- | --- | --- |
| D-004 | Apply the configured DECLINE rule before velocity and REVIEW rules. | The most restrictive approved rule keeps precedence while CR-001 remains intact. | Andina product owner | 2026-12-14 |

### Observations for Andina Bank

These are not defects. They are business questions to agree before production.

- Every cross-border payment goes to REVIEW, so ordinary international online purchases may create false alarms.
- The review threshold ignores currency: 1,000,000 minor units is COP 10,000 but USD 10,000.
- The code does not check that `transaction_id` is a string, although the interface contract requires it. Not yet tested.
- Batch files skip the velocity rule, so repeated card use in a file is not flagged.
- A new upload with the same file name replaces the earlier results file.

## 5. Risks, decisions and prerequisites

### RAID log

| ID | Type | Description | Owner | Due date | Status | Response |
| --- | --- | --- | --- | --- | --- | --- |
| R-001 | Risk | Endpoint authentication was not implemented. | Andina implementation lead | 2026-12-15 | Closed, 2026-12-29 | AWS_IAM configured and signed requests retested. |
| A-001 | Assumption | Account-wide sandbox usage remains below USD 1. | Implementation lead | During project | Monitoring | AWS Budget alerts at USD 1 actual spend. |

### R-001: Endpoint authentication (closed)

- Risk ID: R-001.
- Severity: High.
- Risk: The endpoint was not authenticated yet.
- Owner: Andina implementation lead.
- Closed: 2026-12-29.
- Resolution: Configured AWS_IAM and restricted invocation to one IAM user.

### Decision log

| ID | Decision | Reason | Owner | Date |
| --- | --- | --- | --- | --- |
| D-001 | Use an AWS_IAM Function URL for the sandbox. | It provides a signed HTTPS prototype without API Gateway. | Solution lead | 2026-12-14 |
| D-002 | Store money in integer minor units. | It avoids floating-point rounding in rule comparisons. | Andina product owner | 2026-12-14 |
| D-003 | Configure rules with environment variables. | It separates customer configuration from code. | Implementation lead | 2026-12-14 |
| D-004 | Apply the configured DECLINE rule before velocity and REVIEW rules. | The most restrictive approved rule keeps precedence while CR-001 remains intact. | Andina product owner | 2026-12-14 |

### Customer prerequisites and responsibilities

| Item | Owner | Required by | Status |
| --- | --- | --- | --- |
| Synthetic test payloads and field mapping | Andina Bank | SIT start | Complete |
| Named UAT approver and acceptance criteria | Andina Bank | UAT start | Complete |
| IAM-authenticated test identity | Implementation team | Connectivity test | Complete |
| Production IdP groups and role mapping | Andina security team | Production design | Open |

## 6. Operations

### Troubleshooting guide

| Symptom | Where to look | Likely cause |
| --- | --- | --- |
| HTTP 403 | Postman Authorization and IAM policy | Missing SigV4 fields or invocation permission. |
| HTTP 400 INVALID_JSON | Request body and rejection log | Malformed JSON, `NaN`, or `Infinity`. |
| HTTP 400 INVALID_BODY | Request body and rejection log | The parsed JSON is not an object. |
| HTTP 400 MISSING_FIELDS | `missing_fields` and rejection log | One or more required request fields are absent. |
| HTTP 400 INVALID_AMOUNT | `amount_minor` and rejection log | The value is not a positive finite integer. |
| HTTP 400 INVALID_COUNTRY | Country fields and `VALID_COUNTRIES` | A code is lowercase, malformed, or unsupported. |
| HTTP 400 INVALID_CURRENCY | Currency and `VALID_CURRENCIES` | The code is lowercase, malformed, or unsupported. |
| Unexpected decision | Environment variables and CR-001 or CR-002 evidence | A configured threshold or cross-border switch differs from the approved configuration. |
| Slow response | Saved Logs Insights query | `latency_ms` is higher than the test expectation. |
| HTTP 400 INVALID_CARD_ID | `card_id` and rejection log | The optional velocity field is not a non-empty string. |
| Unexpected `VELOCITY_EXCEEDED` | `card_id` and the velocity table | The same card ID was used more than three times in 10 minutes, including by test runs. |
| No batch results file | S3 trigger, function logs and role permissions | The file is not in `input/`, does not end in `.csv`, or the role cannot read or write the bucket. |
| Batch row shows `ERROR` | The row in the input file | A required value is missing or invalid; the reason code names the problem. |

## 7. Kickoff workshop agenda

1. Confirm business outcomes, countries, currencies, and transaction volumes.
2. Review field mapping, minor units, data quality, and synthetic-data controls.
3. Agree decision rules, reason codes, latency targets, and configuration ownership.
4. Confirm IAM, network, certificate, and non-production access prerequisites.
5. Define SIT, UAT, defect severity, evidence, and acceptance gates.
6. Confirm observability, support routing, RAID cadence, and handover dates.
