from __future__ import annotations

from typing import Any

from app.config import settings
from app.repositories.base import SecretRecord, SecretRepository


class DynamoDBSecretRepository(SecretRepository):
    def _table(self) -> Any:
        try:
            import boto3
        except ModuleNotFoundError as exc:
            raise RuntimeError("boto3 is required when STORAGE_BACKEND=dynamodb") from exc

        dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region)
        return dynamodb.Table(settings.secrets_table)

    def init_db(self) -> None:
        self._table().load()

    def cleanup_expired(self, now: int) -> int:
        return 0

    def create_secret(
        self,
        token: str,
        cipher_text: str,
        max_views: int,
        ttl_seconds: int,
        ttl_days: int,
        ttl_extra_hours: int,
        now: int,
    ) -> int:
        table = self._table()
        expires_at = now + ttl_seconds
        table.put_item(
            Item={
                "token": token,
                "cipher_text": cipher_text,
                "max_views": int(max_views),
                "views_used": 0,
                "ttl_days": int(ttl_days),
                "ttl_extra_hours": int(ttl_extra_hours),
                "expires_at_epoch": int(expires_at),
                "created_at_epoch": int(now),
            }
        )
        return expires_at

    def consume_secret(self, token: str, now: int) -> SecretRecord | None:
        from botocore.exceptions import ClientError

        table = self._table()
        response = table.get_item(Key={"token": token}, ConsistentRead=True)
        item = response.get("Item")

        if not item:
            return None

        expires_at = int(item["expires_at_epoch"])
        if expires_at <= now:
            table.delete_item(Key={"token": token})
            return None

        max_views = int(item["max_views"])
        current_views = int(item.get("views_used", 0))
        new_views = current_views + 1

        try:
            if new_views >= max_views:
                table.delete_item(
                    Key={"token": token},
                    ConditionExpression="views_used = :expected AND expires_at_epoch > :now",
                    ExpressionAttributeValues={
                        ":expected": current_views,
                        ":now": now,
                    },
                )
            else:
                table.update_item(
                    Key={"token": token},
                    UpdateExpression="SET views_used = :new_views",
                    ConditionExpression="views_used = :expected AND expires_at_epoch > :now",
                    ExpressionAttributeValues={
                        ":new_views": new_views,
                        ":expected": current_views,
                        ":now": now,
                    },
                )
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            if code == "ConditionalCheckFailedException":
                return None
            raise

        return SecretRecord(
            token=token,
            cipher_text=item["cipher_text"],
            max_views=max_views,
            views_used=new_views,
            expires_at_epoch=expires_at,
        )

    def revoke_secret(self, token: str) -> bool:
        from botocore.exceptions import ClientError

        table = self._table()
        try:
            table.delete_item(
                Key={"token": token},
                ConditionExpression="attribute_exists(token)",
            )
            return True
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            if code == "ConditionalCheckFailedException":
                return False
            raise
