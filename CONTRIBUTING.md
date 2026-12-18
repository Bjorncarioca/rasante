# Contributing

Thank you for helping. Rasante is small on purpose: every rule it follows has a test, and a change is accepted when the tests
prove it.

## Reporting a bug

Open an issue with the **Bug** form. The most useful reports say:

- what you said or did, word for word;
- what you expected and what happened;
- the platform and version, and which AI you use;
- if you turned the diary on, the lines from that moment (Settings → Diary). Remove anything private first.

Security problems go to [SECURITY.md](SECURITY.md), never to a public issue.

## Suggesting a feature

Open an issue with the **Feature** form. Describe what you want to say to Rasante and what should happen on the screen.

## Sending a change

1. Fork the repository and create a branch from `main`.
2. Set up: Python 3.13 with `pip install -r requisitos.txt`, and Node.js for `interface/camada`
   (`npm install` there). The voice models come from the `modelos-1` release.
3. Make the change small and focused. Code, comments and names are in Portuguese; keep it that way.
4. Add or update a test in `provas/` that fails without your change and passes with it. A rule without a test is not merged.
5. Run the tests: every `python provas/test_*.py` and, for the panel, the `provas/*.cjs` files. `provas/mutantes.py` must
   still catch every planted defect.
6. Open a pull request saying what changed, why, and how you tested it.

## Contributor terms

By sending a contribution you confirm that you wrote it or have the right to send it, and you agree that it is licensed
under the project license ([LICENSE.md](LICENSE.md)) and that the copyright holder may also offer it under the commercial
license that funds the project. If you cannot agree to that, open an issue describing the idea instead.

## Code of Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).
