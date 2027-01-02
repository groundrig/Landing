# Groundrig Landing

Product overview site for Groundrig, a Rust kit for building an agent harness.

![Groundrig: one core crate, four ways in](docs/images/groundrig-four-surfaces.png)

## Local preview

```bash
python3 -m http.server --directory site 8080
```

Then open `http://127.0.0.1:8080/`.

## Checks

```bash
python3 scripts/check_site.py
```

## Deploy

GitHub Pages publishes the `site/` folder from `main` through `.github/workflows/pages.yml`.
