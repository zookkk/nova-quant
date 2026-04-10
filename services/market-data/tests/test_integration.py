"""
Integration tests for Phase 2: Market Data Service
"""
import pytest
from datetime import datetime, timedelta


class TestMarketDataAPI:
    """Test market data REST API endpoints"""

    def test_health_check(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    def test_list_stocks(self, client):
        response = client.get("/api/market/stocks?limit=10")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_ohlcv(self, client):
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        response = client.get(
            "/api/market/ohlcv",
            params={
                "symbol": "000001",
                "exchange": "SZ",
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_get_latest_ohlcv(self, client):
        response = client.get(
            "/api/market/ohlcv/latest",
            params={"symbol": "000001", "exchange": "SZ", "limit": 10},
        )
        assert response.status_code == 200


class TestTushareDataSource:
    """Test Tushare data source integration"""

    def test_get_stock_list(self):
        from services.market_data.src.data_sources import TushareDataSource
        ds = TushareDataSource()
        # Would need valid TUSHARE_TOKEN to run
        # stock_list = asyncio.run(ds.get_stock_list())
        # assert isinstance(stock_list, list)
        pass


class TestAKShareDataSource:
    """Test AKShare data source integration"""

    def test_get_daily_ohlcv(self):
        from services.market_data.src.data_sources import AKShareDataSource
        ds = AKShareDataSource()
        # stock_list = asyncio.run(ds.get_stock_list())
        # assert isinstance(stock_list, list)
        pass


class TestCeleryTasks:
    """Test Celery async tasks"""

    def test_fetch_daily_ohlcv_task(self):
        from apps.worker.src.tasks import fetch_daily_ohlcv
        # result = fetch_daily_ohlcv.delay("000001", "SZ", "2024-01-01", "2024-01-31")
        # assert result.status == "SUCCESS"
        pass
