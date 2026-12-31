# Fraud Decisioning API on AWS

A real-time and batch fraud decisioning service for a fictional client, Andina Bank, delivered the way a customer implementation would be: secured, tested, documented and ready for client acceptance.

**Author:** David Franco | [LinkedIn](https://linkedin.com/in/dfrancop)

> All data is synthetic and every rule, score and reason code is invented. This does not represent any vendor's product or scoring logic.

## Results

| Area | Outcome |
| --- | --- |
| Security | Unsigned requests get HTTP 403; only a signed, least-privilege identity can call the API |
| System integration testing | 15 of 15 cases, 45 assertions, 0 failures |
| Velocity testing | 4 requests, 12 assertions, 0 failures |
| Batch testing | 4 of 4 rows matched the expected decision |
| Defects | 3 high-severity defects found, fixed and retested |
| Change control | Rules moved to configuration (CR-001) and a DECLINE outcome added (CR-002) |

## Architecture

```mermaid
flowchart LR
    C[Postman / Newman] -->|Signed HTTPS request| U[Lambda Function URL<br/>AWS_IAM]
    U --> L[Lambda<br/>validate and decide]
    F[CSV file] -->|upload| I[S3 input/]
    I -->|event| L
    L <-->|card history| D[(DynamoDB)]
    L -->|batch results| O[S3 output/]
    L -->|structured logs| W[CloudWatch Logs]
```

**Services and tools:** AWS Lambda (Python), IAM, DynamoDB, S3, CloudWatch Logs, AWS Budgets, Postman, Newman.

## How it decides

The first matching rule wins.

| Order | Payment | Decision |
| --- | --- | --- |
| 0 | Invalid or incomplete | HTTP 400 with a specific error code |
| 1 | Cross-border and 5,000,000 minor units or more | DECLINE |
| 2 | Fourth or later request from one card in 10 minutes | REVIEW |
| 3 | 1,000,000 minor units or more, or cross-border | REVIEW |
| 4 | Anything else | APPROVE |

Batch rows have no card ID, so the velocity rule applies to real-time requests only.

## What I did

1. **Secured the API.** Used IAM authentication with signed requests and limited invocation to one test user.
2. **Found and fixed defects.** A negative amount, a missing currency and a `true` amount were all being approved. I hardened validation and retested each case.
3. **Managed change.** Moved thresholds, countries and currencies into configuration, then added the DECLINE rule under an approved change request.
4. **Extended detection.** Added a 10-minute card velocity check with DynamoDB and batch scoring from S3, then re-ran the full regression.
5. **Prepared the handover.** Wrote the interface contract, SIT and UAT evidence, RAID log, troubleshooting guide, bilingual status update and demo script.

## What I learned

- Test the awkward inputs. All three serious defects passed normal-looking requests, and two needed new test cases.
- A function that exists is not a function that runs: the velocity rule approved everything until it was actually called.
- Rule order is a business decision. The most restrictive rule has to be checked first.
- A new feature is only done when the old tests still pass.
- Reason codes and structured logs are what let a support team explain a decision.

## Repository

| Folder | Contents |
| --- | --- |
| [`src/`](src/) | Lambda function |
| [`tests/`](tests/) | Test data, batch results and Postman collection |
| [`docs/`](docs/) | [Implementation pack](docs/implementation-pack.md) and [client demo script](docs/handover-demo-script.md) |
| [`evidence/`](evidence/) | Screenshots of test runs, logs and authentication checks |

## Run the tests

You need your own deployment and an IAM user allowed to invoke its Function URL. Set the values as PowerShell variables using masked prompts, then run from the repository root:

```powershell
newman run tests/Fraud-Decisioning-SIT.postman_collection.json --folder "SIT Gate" -d tests/sit-matrix.csv --bail --env-var "FUNCTION_URL=$env:FUNCTION_URL" --env-var "AWS_ACCESS_KEY_ID=$env:AWS_ACCESS_KEY_ID" --env-var "AWS_SECRET_ACCESS_KEY=$env:AWS_SECRET_ACCESS_KEY"
```

For the velocity test, use `-d tests/velocity-test.csv` with a card ID that has not been used in the last 10 minutes. Remove the variables after the run.
