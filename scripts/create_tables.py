#!/usr/bin/env python3
"""创建 DynamoDB 表"""
import boto3
import sys

REGION = sys.argv[1] if len(sys.argv) > 1 else "cn-north-1"
TABLE_PREFIX = "vpc-topology"


def create_tables():
    dynamodb = boto3.client("dynamodb", region_name=REGION)
    
    # 工作空间表
    try:
        dynamodb.create_table(
            TableName=f"{TABLE_PREFIX}-workspaces",
            KeySchema=[
                {"AttributeName": "id", "KeyType": "HASH"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "id", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST"
        )
        print(f"✓ 创建表 {TABLE_PREFIX}-workspaces")
    except dynamodb.exceptions.ResourceInUseException:
        print(f"- 表 {TABLE_PREFIX}-workspaces 已存在")
    
    # 快照表
    try:
        dynamodb.create_table(
            TableName=f"{TABLE_PREFIX}-snapshots",
            KeySchema=[
                {"AttributeName": "workspace_id", "KeyType": "HASH"},
                {"AttributeName": "snapshot_id", "KeyType": "RANGE"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "workspace_id", "AttributeType": "S"},
                {"AttributeName": "snapshot_id", "AttributeType": "S"},
                {"AttributeName": "vpc_id", "AttributeType": "S"}
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "vpc-id-index",
                    "KeySchema": [
                        {"AttributeName": "vpc_id", "KeyType": "HASH"},
                        {"AttributeName": "snapshot_id", "KeyType": "RANGE"}
                    ],
                    "Projection": {"ProjectionType": "ALL"}
                }
            ],
            BillingMode="PAY_PER_REQUEST"
        )
        print(f"✓ 创建表 {TABLE_PREFIX}-snapshots")
    except dynamodb.exceptions.ResourceInUseException:
        print(f"- 表 {TABLE_PREFIX}-snapshots 已存在")
    
    print("\n完成！表将在几秒内可用。")


if __name__ == "__main__":
    create_tables()
