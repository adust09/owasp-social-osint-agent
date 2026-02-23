# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OWASP Social OSINT Agent — an autonomous OSINT investigation agent that uses vision-capable LLMs to analyze user activity across 6 social media platforms (Twitter, Reddit, Bluesky, GitHub, HackerNews, Mastodon). Python 3.11+, Docker-first deployment.

## Commands

```bash
# Install
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run
python -m socialosintagent.main              # Interactive CLI
python -m socialosintagent.main --stdin      # JSON via stdin (see input.json.example)
python -m socialosintagent.main --offline    # Cached data only, no network

# Docker
docker-compose build
docker-compose run --rm social-osint-agent

# Tests
pytest                                                  # All tests
pytest socialosintagent/tests/test_analyzer.py          # Single file
pytest socialosintagent/tests/test_analyzer.py::test_name  # Single test
pytest -m api                                           # Only @pytest.mark.api tests
pytest -m slow                                          # Only @pytest.mark.slow tests
```

No linter is configured. Test framework: pytest + pytest-mock. Config in `pytest.ini`.

## Architecture

### Two-Phase Analysis Pipeline

1. **Data Collection**: For each platform/username target, check 24h file cache → fetch via platform API → download media to `data/media/` → save normalized data to `data/cache/`
2. **LLM Analysis**: Process images through vision model → consolidate text + vision results → send to text LLM with XML-wrapped content → output markdown/JSON report

### Key Modules

- **`analyzer.py`** — Orchestrator. `SocialOSINTAgent.analyze()` drives the entire pipeline. Uses `FetchResult` to track per-target success/failure/rate-limit status.
- **`llm.py`** — LLM interactions with prompt injection defense-in-depth: XML escaping (`xml_escape`), line-level delimiting (`delimit_lines`), injection pattern detection (`detect_injection_attempt`), query sanitization (500 char limit).
- **`platforms/base_fetcher.py`** — Abstract base using Template Method pattern. Subclasses implement `_fetch_profile()`, `_fetch_batch()`, `_normalize()`.
- **`platforms/__init__.py`** — `FETCHERS` dict maps platform name → `fetch_data` function. This is the factory registry.
- **`cache.py`** — File-based cache with 24h TTL. Path traversal protection via character allowlist in `get_cache_path()`.
- **`cli_handler.py`** — Interactive Rich-based CLI. Supports `/loadmore`, `/refresh`, `/help`, `/exit` commands during analysis.
- **`client_manager.py`** — Lazy-initializes API clients per platform on first use.
- **`image_processor.py`** — Pillow-based preprocessing (resize, format conversion) with graceful degradation on failure.
- **`utils.py`** — Shared constants (`SAFE_CDN_DOMAINS`), TypedDict data models, `download_media()` with CDN allowlist enforcement.

### Data Models (TypedDicts in `utils.py`)

`NormalizedProfile` → `NormalizedPost` (with `NormalizedMedia[]`) → `UserData` container. All platform fetchers normalize to these shared types.

### Security Patterns

- **CDN Allowlist**: Media downloads restricted to platform-trusted CDNs in `SAFE_CDN_DOMAINS`. Override with `EXTRA_*_CDNS` env vars. Flag `--unsafe-allow-external-media` bypasses.
- **Prompt Injection Mitigation**: All user-generated content is XML-escaped, line-delimited with "DATA:" prefix, and scanned against 13+ injection regex patterns before LLM processing.
- **Cache Path Safety**: Only `[a-zA-Z0-9_-@]` allowed in cache filenames, max 100 chars.

### Data Directories

```
data/cache/    — Normalized JSON per user (24h TTL)
data/media/    — Downloaded images (permanent)
data/outputs/  — Generated reports
logs/          — analyzer.log
```

### Adding a New Platform

1. Create `socialosintagent/platforms/newplatform.py` extending `BaseFetcher`
2. Implement `_fetch_profile()`, `_fetch_batch()`, `_normalize()`
3. Add `fetch_data` entry to `FETCHERS` dict in `platforms/__init__.py`
4. Add CDN domains to `SAFE_CDN_DOMAINS` in `utils.py`
5. Add API client setup in `client_manager.py`
6. Add env vars to `env.example`

### Configuration

All config via `.env` file (see `env.example`). Required: `LLM_API_KEY`, `LLM_API_BASE_URL`, `ANALYSIS_MODEL`, `IMAGE_ANALYSIS_MODEL`. Platform API keys are optional — only configured platforms are available.

