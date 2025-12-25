"""
GitHub Actions 用的同步脚本
自动刷新 token 并获取游戏库数据
"""
import sys
from epic_api import EpicGamesAPI
from utils import (
    load_tokens, save_tokens, tokens_from_api, tokens_to_api,
    save_json, TOKENS_FILE, OUTPUT_DIR
)
from update_secrets import update_epic_tokens


def main():
    api = EpicGamesAPI()
    
    # 加载 tokens
    try:
        tokens = load_tokens()
        tokens_to_api(api, tokens)
    except Exception as e:
        print(f"Error loading tokens: {e}")
        sys.exit(1)
    
    if not api.refresh_token:
        print("Error: No refresh_token found")
        sys.exit(1)
    
    # 刷新 token
    print("Refreshing access token...")
    result = api.refresh_access_token()
    
    if "error" in result:
        print(f"Token refresh failed: {result}")
        print("\n⚠️  Refresh token may have expired!")
        print("Please run epic_auth.py locally to get new tokens,")
        print("then update GitHub Secrets.")
        sys.exit(1)
    
    print(f"Token refreshed for: {api.display_name}")
    save_tokens(tokens_from_api(api))
    
    # 更新 GitHub Secrets
    print("\nUpdating GitHub Secrets...")
    update_epic_tokens(TOKENS_FILE)
    
    # 获取游戏库
    print("\nFetching library...")
    library = api.get_library()
    
    if "error" in library:
        print(f"Failed to fetch library: {library}")
        sys.exit(1)
    
    # 保存数据
    output_file = save_json(library, "output_library.json")
    games_count = library.get("games_count", 0)
    total = library.get("total_entitlements", 0)
    print(f"\n✓ Library synced: {games_count} games, {total} total entitlements")
    print(f"✓ Saved to {output_file}")
    
    # 获取资产
    print("\nFetching assets...")
    assets = api.get_assets()
    
    if not isinstance(assets, dict) or "error" not in assets:
        assets_file = save_json(assets, "output_assets.json")
        print(f"✓ Assets saved: {len(assets) if isinstance(assets, list) else 'unknown'} items")


if __name__ == "__main__":
    main()
