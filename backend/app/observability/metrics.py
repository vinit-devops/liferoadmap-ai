from datetime import datetime, timezone

import boto3
import structlog

from app.config import Settings

logger = structlog.get_logger(__name__)


class MetricsEmitter:
    def __init__(self, settings: Settings) -> None:
        self._enabled = bool(settings.aws_access_key_id and settings.aws_secret_access_key)
        self._client = None
        if self._enabled:
            self._client = boto3.client(
                "cloudwatch",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )
        self._namespace = "LifeMap/Voice"

    def put_timing(self, metric_name: str, value_ms: float, conversation_id: str = "") -> None:
        if not self._enabled:
            return
        try:
            if self._client is None:
                return
            self._client.put_metric_data(
                Namespace=self._namespace,
                MetricData=[
                    {
                        "MetricName": metric_name,
                        "Timestamp": datetime.now(timezone.utc),
                        "Unit": "Milliseconds",
                        "Value": value_ms,
                        "Dimensions": [{"Name": "ConversationId", "Value": conversation_id or "unknown"}],
                    }
                ],
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("cloudwatch_metric_failed", metric_name=metric_name, error=str(exc))

    def put_count(self, metric_name: str, count: float = 1.0) -> None:
        if not self._enabled:
            return
        try:
            if self._client is None:
                return
            self._client.put_metric_data(
                Namespace=self._namespace,
                MetricData=[
                    {
                        "MetricName": metric_name,
                        "Timestamp": datetime.now(timezone.utc),
                        "Unit": "Count",
                        "Value": count,
                    }
                ],
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("cloudwatch_metric_failed", metric_name=metric_name, error=str(exc))
