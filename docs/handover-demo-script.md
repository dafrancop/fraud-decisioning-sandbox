# 3 to 4 Minute Client Handover Demo

Lines in quotes are spoken. Lines starting with **Show** are what goes on screen.

## 0:00 to 0:30 | Outcome
**Show:** the client status update in the implementation pack.

"Today I'm handing over your fraud decisioning sandbox. It answers each payment with a clear decision and the reason for it, it rejects bad data before any rule runs, and it is ready for your acceptance. Everything you will see uses synthetic data and invented rules."

## 0:30 to 1:10 | Security
**Show:** the 403 and 200 screenshots.

"We started with the question your security team would ask first, which is who can call this. A request without a signature is turned away, and only the identity we set up for testing gets through. We kept the status Amber until we had proved both."

## 1:10 to 1:55 | Decisions
**Show:** three Postman requests: a domestic payment, a Colombia to United States payment, and one without a currency.

"A normal domestic payment is approved. The same kind of payment going to the United States is held for review, and the reason code tells your analyst why. If that international payment is very large, it is now declined, which is the change you approved. And when the currency is missing, the service does not guess. It rejects the request and names the missing field, so your developers can fix it quickly. We also watch how often a card is used, so when the same card pays a fourth time within ten minutes, even a small amount is held for a person to check. And if your team prefers to send payments as a file, they upload it and receive a result for every row, judged by the same rules as a live payment."

## 1:55 to 2:35 | Testing and changes
**Show:** the Newman summary, then the defect records, CR-001 and CR-002.

"All fifteen test cases pass, including the payment sitting exactly on the review limit. Testing also found three serious gaps, such as a negative amount being approved. We fixed each one and retested it, and we added the cases that the original plan did not cover. Your rules are now settings, so changing a limit no longer means rewriting code."

## 2:35 to 3:05 | Operations
**Show:** the saved logs query, then the troubleshooting guide.

"When someone asks why a payment was held, your support team can find it here by its transaction ID, with the decision, the reason and how long it took. The guide next to it tells them where to look when a request fails."

## 3:05 to 3:40 | Acceptance and next steps
**Show:** UAT evidence, then the observations.

"Your cross-border scenario passed. Before production I'd like to agree two things with you: whether every international purchase should really go to review, and whether the limit should differ by currency. If the evidence meets your expectations, I'd ask you to record your acceptance today."
