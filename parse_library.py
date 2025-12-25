"""
解析 output_library.json，获取实际的游戏和资产名称
使用 GraphQL API 获取本地化的游戏名称
"""
import json
import os
import re
import time
from collections import defaultdict
from epic_api import EpicGamesAPI
from utils import (
    load_tokens, save_tokens, tokens_from_api, tokens_to_api,
    save_json, OUTPUT_DIR
)


def clean_title(title: str) -> str:
    """清理标题，移除内部后缀"""
    if not title:
        return title
    
    # 常见的内部后缀模式
    patterns_to_remove = [
        r'_Desktop_BaseGameAudience$',
        r'Desktop_BaseGameAudience$',
        r'_EditionAudience$',
        r'EditionAudience$',
        r'GeneralAudience$',
        r'General Audience$',
        r' Audience$',
        r'_Audience$',
        r'^Dev(?=[A-Z])',  # Dev 后跟大写字母
    ]
    
    result = title
    for pattern in patterns_to_remove:
        result = re.sub(pattern, '', result).strip()
    
    # 如果清理后为空或太短，使用原标题
    if len(result) < 2:
        result = title
    
    return result


def get_store_title(api: EpicGamesAPI, namespace: str) -> str:
    """通过 GraphQL 获取商店中的游戏标题"""
    try:
        result = api.get_store_product(namespace)
        if result and "data" in result:
            catalog = result.get("data", {}).get("Catalog", {})
            offers = catalog.get("catalogOffers", {}).get("elements", [])
            if offers:
                # 返回第一个有效标题
                for offer in offers:
                    title = offer.get("title", "")
                    if title and not title.startswith("Dev") and "Audience" not in title:
                        return title
    except Exception:
        pass
    return ""


def parse_library():
    # 读取游戏库数据
    library_file = os.path.join(OUTPUT_DIR, "output_library.json")
    if not os.path.exists(library_file):
        print("错误: output_library.json 不存在，请先运行 epic_auth.py 获取数据")
        return
    
    with open(library_file, "r", encoding="utf-8") as f:
        library = json.load(f)
    
    # 尝试从 all_entitlements 或 games 字段读取
    all_entitlements = library.get("all_entitlements", [])
    if not all_entitlements:
        all_entitlements = library.get("games", [])
    
    print(f"共 {len(all_entitlements)} 条权限记录")
    
    # 按 namespace 分组，收集 catalogItemId
    ns_items = defaultdict(set)
    entitlement_map = {}  # 用于快速查找权限记录
    
    for item in all_entitlements:
        ns = item.get("namespace", "")
        catalog_id = item.get("catalogItemId", "")
        if ns and catalog_id:
            ns_items[ns].add(catalog_id)
            entitlement_map[catalog_id] = item
    
    # 分离游戏和 UE 资产
    ue_items = ns_items.pop("ue", set())
    game_namespaces = ns_items
    
    print(f"\n📊 统计:")
    print(f"  - 游戏命名空间: {len(game_namespaces)} 个")
    print(f"  - UE 资产: {len(ue_items)} 个")
    
    # 初始化 API
    api = EpicGamesAPI()
    try:
        tokens = load_tokens()
        tokens_to_api(api, tokens)
    except FileNotFoundError:
        print("\n错误: 未找到 tokens.json，请先运行 epic_auth.py 进行认证")
        return
    
    # 刷新 token
    print("\n正在刷新令牌...")
    result = api.refresh_access_token()
    if "error" in result:
        print(f"令牌刷新失败: {result}")
        return
    save_tokens(tokens_from_api(api))
    print("令牌刷新成功!")
    
    # 获取游戏名称
    print("\n" + "=" * 60)
    print(" 获取游戏名称（使用 GraphQL API 获取本地化名称）")
    print("=" * 60)
    
    games_result = []
    failed_games = []
    
    total_ns = len(game_namespaces)
    for i, (ns, catalog_ids) in enumerate(game_namespaces.items(), 1):
        catalog_ids_list = list(catalog_ids)[:10]
        
        try:
            # 先尝试用 GraphQL 获取商店标题
            store_title = get_store_title(api, ns)
            
            # 再获取 catalog 信息
            result = api.get_catalog_items(ns, catalog_ids_list)
            
            if isinstance(result, dict) and "error" not in result:
                for cid, info in result.items():
                    raw_title = info.get("title", "")
                    
                    # 优先使用商店标题，否则清理原始标题
                    if store_title:
                        final_title = store_title
                    else:
                        final_title = clean_title(raw_title)
                    
                    if raw_title:
                        ent = entitlement_map.get(cid, {})
                        grant_date = ent.get("grantDate", "")[:10] if ent.get("grantDate") else ""
                        
                        games_result.append({
                            "title": final_title,
                            "original_title": raw_title,
                            "namespace": ns,
                            "catalogItemId": cid,
                            "grantDate": grant_date,
                            "type": "game"
                        })
                        print(f"  [{i}/{total_ns}] {final_title} ({grant_date})")
            else:
                failed_games.append(ns)
            
            # 避免请求过快
            if i % 3 == 0:
                time.sleep(0.5)
                
        except Exception as e:
            print(f"  错误: {ns} - {e}")
            failed_games.append(ns)
    
    # 获取 UE 资产名称
    print("\n" + "=" * 60)
    print(" 获取 UE 资产名称")
    print("=" * 60)
    
    ue_result = []
    ue_items_list = list(ue_items)
    
    # UE 资产分批查询（每批 50 个）
    batch_size = 50
    for batch_start in range(0, len(ue_items_list), batch_size):
        batch = ue_items_list[batch_start:batch_start + batch_size]
        
        try:
            result = api.get_catalog_items("ue", batch)
            
            if isinstance(result, dict) and "error" not in result:
                for cid, info in result.items():
                    title = info.get("title", "")
                    if title:
                        ent = entitlement_map.get(cid, {})
                        grant_date = ent.get("grantDate", "")[:10] if ent.get("grantDate") else ""
                        
                        ue_result.append({
                            "title": title,
                            "namespace": "ue",
                            "catalogItemId": cid,
                            "grantDate": grant_date,
                            "type": "ue_asset"
                        })
            
            time.sleep(0.3)
            
        except Exception as e:
            print(f"  批次错误: {e}")
        
        # 显示进度
        progress = min(batch_start + batch_size, len(ue_items_list))
        print(f"  已处理: {progress}/{len(ue_items_list)}", end="\r")
    
    print(f"\n  获取到 {len(ue_result)} 个 UE 资产名称")
    
    # 按日期排序
    games_result.sort(key=lambda x: x.get("grantDate", ""), reverse=True)
    ue_result.sort(key=lambda x: x.get("grantDate", ""), reverse=True)
    
    # 去重（同一个 namespace 可能有多个条目）
    seen_ns = set()
    unique_games = []
    for game in games_result:
        ns = game.get("namespace")
        if ns not in seen_ns:
            seen_ns.add(ns)
            unique_games.append(game)
    games_result = unique_games
    
    # 保存结果
    final_result = {
        "games": games_result,
        "ue_assets": ue_result,
        "summary": {
            "total_games": len(games_result),
            "total_ue_assets": len(ue_result),
            "failed_namespaces": failed_games
        }
    }
    
    output_file = save_json(final_result, "parsed_library.json")
    
    # 显示结果
    print("\n" + "=" * 60)
    print(" 结果")
    print("=" * 60)
    print(f"\n🎮 游戏 ({len(games_result)} 个):")
    for i, game in enumerate(games_result[:30], 1):
        print(f"  {i:2}. {game['title']} ({game['grantDate']})")
    if len(games_result) > 30:
        print(f"  ... 还有 {len(games_result) - 30} 个游戏")
    
    print(f"\n📦 UE 资产 ({len(ue_result)} 个):")
    for i, asset in enumerate(ue_result[:20], 1):
        print(f"  {i:2}. {asset['title']} ({asset['grantDate']})")
    if len(ue_result) > 20:
        print(f"  ... 还有 {len(ue_result) - 20} 个资产")
    
    print(f"\n✓ 结果已保存到: {output_file}")


if __name__ == "__main__":
    parse_library()
