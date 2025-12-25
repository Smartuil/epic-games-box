"""
公共工具模块
统一管理路径、tokens 读写、JSON 输出等
"""
import json
import os
from typing import Any, Optional

# 路径常量
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output")
TOKENS_FILE = os.path.join(SCRIPT_DIR, "tokens.json")

# 确保输出目录存在
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_tokens() -> dict:
    """加载 tokens.json"""
    with open(TOKENS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_tokens(data: dict) -> None:
    """保存 tokens 到文件"""
    with open(TOKENS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("✓ Tokens saved")


def tokens_from_api(api) -> dict:
    """从 API 对象提取 tokens 字典"""
    return {
        "access_token": api.access_token,
        "refresh_token": api.refresh_token,
        "account_id": api.account_id,
        "display_name": api.display_name
    }


def tokens_to_api(api, tokens: dict) -> None:
    """将 tokens 字典加载到 API 对象"""
    api.access_token = tokens.get("access_token")
    api.refresh_token = tokens.get("refresh_token")
    api.account_id = tokens.get("account_id")
    api.display_name = tokens.get("display_name")


def save_json(data: Any, filename: str) -> str:
    """保存数据到 output 目录，返回完整路径"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return filepath


def print_json(data: Any, title: Optional[str] = None, save_to: Optional[str] = None) -> None:
    """格式化打印 JSON，可选保存到文件"""
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    
    if title:
        print(f"\n{'='*50}")
        print(f" {title}")
        print(f"{'='*50}")
    
    # 数据太长只显示摘要
    if len(json_str) > 2000:
        print(f"数据较大 ({len(json_str)} 字符)，只显示前 2000 字符...")
        print(json_str[:2000])
        print("\n... (数据已截断)")
    else:
        print(json_str)
    
    if save_to:
        filepath = save_json(data, save_to)
        print(f"\n✓ 完整数据已保存到: {filepath}")
