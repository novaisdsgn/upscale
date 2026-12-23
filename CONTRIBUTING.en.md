# Contribute to Tucano

[Português](CONTRIBUTING.md) · [Open an issue](https://github.com/novaisdsgn/upscale/issues/new/choose)

Portuguese and English are welcome. Good first contributions include checking a translation, testing the gallery on a phone or [repeating the benchmark](benchmarks/README.md) on another GPU.

## Report a problem

Search existing issues and choose a template. Include the Tucano version, Windows version, GPU, driver, format, dimensions, scale and mode. Describe steps, expected behavior and actual results. Use a public sample. Remove usernames, file paths, prompts, private screenshots and credentials from attachments. Keep sensitive security details out of public issues.

## Submit a change

1. Fork and branch from `main`. Use `estudio` for the app and `docs` for the website. The `legado-1.x` directory is a historical reference.
2. Keep changes focused. Update both languages, links and accessible labels. Preserve originals, profile data and explicit consent to connect to Flow.
3. For the site, run `python -m http.server 8000 --bind 127.0.0.1 --directory docs`. Check `/` and `/en.html` on narrow and wide screens. Test keyboard navigation, language switching, gallery controls, themes and dialogs. For automated checks see [tests](tests/README.md).
4. For the app, follow the [build guide](estudio/README.en.md) and run `cargo test --locked --release --test flows` in `estudio`. The optional native GPU test needs a prepared engine. Run it with `cargo test --locked --release --test flows native_formats -- --ignored`.
5. Review `git diff --check`. Open a pull request explaining the problem, solution and tests. Include redacted screenshots for UI changes. Mention limitations and licenses for new components. Keep binaries, local databases and private data out of commits.
