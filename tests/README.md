# NewsRader Tests

Comprehensive test suite for all NewsRader fetchers and components.

## 📋 Supported Platforms

All 6 platforms are tested:

1. ✅ **Hacker News** - Top stories with score filtering
2. ✅ **RSS Feeds** - Multiple feed parsing (HN, TechCrunch, BBC, etc.)
3. ✅ **Reddit** - Subreddit posts with sort methods (hot/new/top)
4. ✅ **Telegram** - Public channel messages (web scraping)
5. ✅ **Twitter/X** - User timelines via Nitter (no auth required)
6. ✅ **GitHub** - Repository releases and trending repos

## 🚀 Quick Start

### Install Test Dependencies

```bash
pip install pytest pytest-asyncio
```

### Run All Tests

```bash
# Run all tests
pytest tests/ -v

# Run with detailed output
pytest tests/ -v -s

# Run specific platform tests
pytest tests/test_fetchers.py::TestHackerNewsFetcher -v
pytest tests/test_fetchers.py::TestRSSFetcher -v
pytest tests/test_fetchers.py::TestRedditFetcher -v
```

### Run Integration Test

```bash
# Test all platforms together
pytest tests/test_fetchers.py::TestAllFetchersIntegration -v -s
```

## 📁 Test Structure

```
tests/
├── __init__.py              # Package marker
├── test_fetchers.py         # Main fetcher tests (all 6 platforms)
├── test_cache.py            # Dual-layer cache tests (TODO)
├── test_models.py           # Data model tests (TODO)
└── README.md                # This file
```

## 🧪 Test Categories

### Unit Tests
- Individual fetcher functionality
- Model validation
- Cache operations
- Utility functions

### Integration Tests
- All fetchers running together
- End-to-end pipeline testing
- Cross-component interactions

### Performance Tests
- Cache hit/miss rates
- Fetch latency measurements
- Concurrent request handling

## 🔧 Configuration

### Test Settings

Edit `tests/test_fetchers.py` to customize:

```python
TEST_HOURS = 24      # Time window for fetching
TEST_LIMIT = 5       # Items per source
```

### Platform-Specific Config

Some platforms may need configuration:

**Telegram:**
- May require API credentials for reliable access
- Web scraping mode used by default (limited)

**Twitter/X:**
- Uses Nitter instances (public, no auth)
- May skip if Nitter is down

**GitHub:**
- Works without token (rate limited: 60 req/hr)
- Add token for higher limits: `GITHUB_TOKEN=your_token`

## 📊 Expected Output

```
======================================================================
📊 INTEGRATION TEST SUMMARY
======================================================================
✅ Hacker News    : 3
✅ RSS            : 3
✅ Reddit         : 3
⚠️  Telegram      : Skipped: Rate limited
⚠️  Twitter/X     : Skipped: Nitter down
✅ GitHub         : 2
======================================================================
```

## 🐛 Troubleshooting

### Import Errors

```bash
# Ensure you're in the project root
cd e:\pythonProject\NewsRader

# Install dependencies
pip install -r requirements.txt
pip install pytest pytest-asyncio
```

### Async Test Errors

Make sure `pytest.ini` has:
```ini
asyncio_mode = auto
```

### Network Issues

- Some tests may fail due to rate limiting
- Use `--tb=short` for cleaner error output
- Run individual tests to isolate issues

### Platform Unavailable

- Telegram/Twitter may be skipped if services are down
- This is expected behavior (tests use `pytest.skip()`)

## 🎯 Test Coverage Goals

| Component | Current | Target |
|-----------|---------|--------|
| Fetchers | ✅ 100% | ✅ 100% |
| Cache | ⏸️ TODO | ✅ 100% |
| Models | ⏸️ TODO | ✅ 100% |
| Processors | ⏸️ TODO | ✅ 80% |
| Output | ⏸️ TODO | ✅ 80% |

## 📝 Writing New Tests

### Template for New Fetcher Tests

```python
class TestNewFetcher(BaseFetcherTest):
    """Tests for new platform."""
    
    @pytest.mark.asyncio
    async def test_fetch(self, http_client, since):
        """Test basic fetching."""
        config = {
            'enabled': True,
            # ... platform-specific config
        }
        
        fetcher = NewFetcher(config, http_client, cache=None)
        await self._test_fetcher(fetcher, "Platform Name", expected_min_items=1)
```

### Best Practices

1. Use `BaseFetcherTest` for common assertions
2. Mark async tests with `@pytest.mark.asyncio`
3. Handle optional platforms with `pytest.skip()`
4. Log results for debugging
5. Keep tests independent and idempotent

## 🔗 Related Documentation

- [DailyHotApi Features](../DAILYHOTAPI_COMPLETE_REPORT.md)
- [TrendRadar Features](../FINAL_COMPLETE_REPORT.md)
- [Main README](../README.md)

## 🤝 Contributing

When adding new fetchers:
1. Create fetcher in `src/fetchers/`
2. Add tests in `tests/test_fetchers.py`
3. Update this README
4. Ensure tests pass: `pytest tests/ -v`

---

**Last Updated:** May 18, 2026  
**Test Suite Version:** 1.0.0
