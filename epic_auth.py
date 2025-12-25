"""
Epic Games 本地认证脚本（交互式）
用于首次登录获取 tokens
"""
import webbrowser
from epic_api import EpicGamesAPI
from utils import (
    load_tokens, save_tokens, tokens_from_api, tokens_to_api,
    print_json
)


def main():
    api = EpicGamesAPI()
    
    print("=" * 60)
    print(" Epic Games 数据获取工具")
    print("=" * 60)
    
    # 尝试加载已保存的令牌
    try:
        tokens = load_tokens()
        tokens_to_api(api, tokens)
        print(f"\n已加载保存的令牌")
        print(f"账户: {api.display_name} ({api.account_id})")
        
        # 尝试刷新令牌
        print("\n正在刷新令牌...")
        result = api.refresh_access_token()
        if "error" not in result:
            print("令牌刷新成功!")
            save_tokens(tokens_from_api(api))
        else:
            print(f"令牌刷新失败: {result}")
            print("需要重新认证")
            api.access_token = None
    except FileNotFoundError:
        print("\n未找到已保存的令牌，需要认证")
    
    # 如果没有有效令牌，进行认证
    if not api.access_token:
        print("\n" + "=" * 60)
        print(" 步骤 1: 获取 Authorization Code")
        print("=" * 60)
        
        auth_url = api.get_auth_url()
        print(f"\n请访问以下 URL 并登录你的 Epic Games 账户:")
        print(f"\n{auth_url}")
        
        open_browser = input("\n是否自动打开浏览器? (y/n): ").strip().lower()
        if open_browser == 'y':
            webbrowser.open(auth_url)
        
        print("\n登录后，页面会显示一个 JSON 响应，其中包含 'authorizationCode' 字段")
        print("复制该 code 值并粘贴到下面:")
        
        code = input("\n请输入 authorization code: ").strip()
        
        if not code:
            print("未输入 code，退出")
            return
        
        print("\n正在认证...")
        result = api.auth_with_authorization_code(code)
        
        if "error" in result:
            print(f"认证失败: {result}")
            return
        
        print(f"\n认证成功!")
        print(f"账户: {api.display_name}")
        print(f"Account ID: {api.account_id}")
        
        save_tokens(tokens_from_api(api))
    
    # 交互式菜单
    while True:
        print("\n" + "=" * 60)
        print(" 选择要获取的数据")
        print("=" * 60)
        print("1. 游戏库（包含游戏和 UE 资产）")
        print("2. 资产列表（可下载的内容）")
        print("3. 退出")
        
        choice = input("\n请选择 (1-3): ").strip()
        
        if choice == "1":
            print("\n正在获取游戏库...")
            data = api.get_library()
            
            if "error" in data:
                print(f"获取失败: {data}")
                continue
            
            # 分离游戏和 UE 资产
            all_entitlements = data.get("all_entitlements", [])
            games = [e for e in all_entitlements if e.get("namespace") != "ue"]
            ue_assets = [e for e in all_entitlements if e.get("namespace") == "ue"]
            
            print(f"\n📊 统计:")
            print(f"  - 游戏数量: {len(games)}")
            print(f"  - UE 资产数量: {len(ue_assets)}")
            print(f"  - 总计: {len(all_entitlements)}")
            
            # 显示部分游戏
            print(f"\n🎮 游戏列表 (前20个):")
            for i, game in enumerate(games[:20], 1):
                name = game.get("entitlementName", "未知")
                date = game.get("grantDate", "")[:10] if game.get("grantDate") else ""
                print(f"  {i:2}. {name} ({date})")
            
            if len(games) > 20:
                print(f"  ... 还有 {len(games) - 20} 个游戏")
            
            print_json(data, None, "output_library.json")
            
        elif choice == "2":
            print("\n正在获取资产列表...")
            data = api.get_assets()
            
            if isinstance(data, dict) and "error" in data:
                print(f"获取失败: {data}")
                continue
            
            if isinstance(data, list):
                print(f"\n共 {len(data)} 个可下载资产")
            
            print_json(data, None, "output_assets.json")
            
        elif choice == "3":
            print("\n再见!")
            break
        else:
            print("无效选择，请重试")


if __name__ == "__main__":
    main()
