# Security Policy

## Supported versions

This is an early-stage project. Security fixes are applied to the latest code on the `main` branch; older tags are not separately maintained.

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability, and do not include real compliance documents, credentials or API keys in any report.

Report privately through GitHub: use the repository's **Security** tab and choose **Report a vulnerability** (GitHub private vulnerability reporting / a private security advisory) if that option is available. If it is not available, contact the maintainer via the GitHub profile [@San7122](https://github.com/San7122) and ask for a private channel before sharing details.

Please include, where possible:

- a description of the issue and its impact;
- steps to reproduce it using the fictional sample documents;
- the affected version, commit or branch; and
- any suggested mitigation.

Reports will be reviewed as maintainer time allows. Please allow reasonable time for a fix before public disclosure.

## Handling secrets and documents

- Never commit `.env` files, API keys or real company/client documents.
- The documents in `docs_sample_fabricated/` are fictional samples for local testing; see `CORPUS_README.md`.
- If you believe a secret has been committed, report it privately as above and rotate the secret immediately.
