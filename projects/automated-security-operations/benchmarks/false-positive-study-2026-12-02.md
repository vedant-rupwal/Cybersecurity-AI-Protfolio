# Controlled SOC validation study, 2026-12-02

`python benchmarks/validate_detection.py` evaluates 20 synthetic scenarios: 10 benign actors with failures spaced outside the ten-minute detector window and 10 attack actors with five failures inside the window. The study reports true positives, false positives, false negatives, true negatives, recall, and false-positive rate.

Observed result from the local run on 2026-12-02: 20 total cases, 10 true positives, 0 false positives, 0 false negatives, and 10 true negatives. Recall was 1.0 and false-positive rate was 0.0. The scenarios are deliberately controlled and balanced. They validate the current rule's mechanics; they do not estimate field performance, account for clock skew, or replace tuning on representative benign traffic.
