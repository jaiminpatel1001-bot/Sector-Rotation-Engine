# Contributing

Thank you for considering a contribution. This is a newly established open-source research project, and genuine feedback helps shape its development.

1. Open an issue with your proposed change or reproducible bug. Include your Python version, expected behaviour, and a small synthetic example.
2. Fork the public repository, create a branch, and keep changes focused.
3. Add or update a unit test for calculation changes. Run `python -m unittest discover -s tests -v` and `python rotation.py`.
4. Explain the motivation, assumptions, tests, and any limitations in your pull request.
5. Use only material you are entitled to share. Never include API keys, private customer data, personal trade history or licensed market data.

Good first contributions include improving data validation, testing missing histories, accessibility, documentation, and adding transparent examples. Proposed strategy changes should be accompanied by a reproducible methodology, not unsupported promises of returns.

Before staging changes, read [the public data policy](DATA_POLICY.md). Supply fictional examples for classification contributions; never contribute real company membership files from a provider. Run `python check_public_data.py` after staging.

Security disclosures: see [SECURITY.md](SECURITY.md).
