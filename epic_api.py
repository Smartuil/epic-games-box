"""
Epic Games API 客户端
基于逆向工程的非官方 API
"""
import requests
import base64
from typing import Optional, Dict, Any


class EpicGamesAPI:
    """Epic Games API 客户端"""
    
    OAUTH_HOST = "account-public-service-prod.ol.epicgames.com"
    LAUNCHER_HOST = "launcher-public-service-prod06.ol.epicgames.com"
    
    # Launcher 客户端凭据（公开的，被多个开源项目使用）
    LAUNCHER_CLIENT_ID = "34a02cf8f4414e29b15921876da36f9a"
    LAUNCHER_CLIENT_SECRET = "daafbccc737745039dffe53d94fc76cf"
    
    def __init__(self):
        self.session = requests.Session()
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.account_id: Optional[str] = None
        self.display_name: Optional[str] = None
    
    def _get_basic_auth(self) -> str:
        """生成 Basic Auth 头"""
        credentials = f"{self.LAUNCHER_CLIENT_ID}:{self.LAUNCHER_CLIENT_SECRET}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"
    
    def _get_bearer_auth(self) -> str:
        """生成 Bearer Auth 头"""
        return f"Bearer {self.access_token}"
    
    def get_auth_url(self) -> str:
        """获取用户需要访问的认证 URL"""
        return f"https://www.epicgames.com/id/api/redirect?clientId={self.LAUNCHER_CLIENT_ID}&responseType=code"
    
    def auth_with_authorization_code(self, code: str) -> Dict[str, Any]:
        """使用 authorization code 进行认证"""
        url = f"https://{self.OAUTH_HOST}/account/api/oauth/token"
        
        headers = {
            "Authorization": self._get_basic_auth(),
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "authorization_code",
            "code": code
        }
        
        response = self.session.post(url, headers=headers, data=data)
        
        if response.status_code == 200:
            result = response.json()
            self.access_token = result.get("access_token")
            self.refresh_token = result.get("refresh_token")
            self.account_id = result.get("account_id")
            self.display_name = result.get("displayName")
            return result
        return {"error": response.status_code, "message": response.text}
    
    def refresh_access_token(self) -> Dict[str, Any]:
        """刷新 access token"""
        if not self.refresh_token:
            return {"error": "No refresh token available"}
        
        url = f"https://{self.OAUTH_HOST}/account/api/oauth/token"
        
        headers = {
            "Authorization": self._get_basic_auth(),
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token
        }
        
        response = self.session.post(url, headers=headers, data=data)
        
        if response.status_code == 200:
            result = response.json()
            self.access_token = result.get("access_token")
            self.refresh_token = result.get("refresh_token")
            return result
        return {"error": response.status_code, "message": response.text}
    
    def get_library(self) -> Dict[str, Any]:
        """获取游戏库（用户拥有的游戏）"""
        if not self.access_token or not self.account_id:
            return {"error": "Not authenticated"}
        
        url = f"https://entitlement-public-service-prod08.ol.epicgames.com/entitlement/api/account/{self.account_id}/entitlements"
        
        headers = {"Authorization": self._get_bearer_auth()}
        params = {"count": 5000}
        
        try:
            response = self.session.get(url, headers=headers, params=params, timeout=30)
            if response.status_code == 200:
                entitlements = response.json()
                games = [e for e in entitlements if e.get("entitlementType") == "EXECUTABLE"]
                return {
                    "total_entitlements": len(entitlements),
                    "games_count": len(games),
                    "games": games,
                    "all_entitlements": entitlements
                }
            return {"error": response.status_code, "message": response.text}
        except Exception as e:
            return {"error": "connection_failed", "message": str(e)}
    
    def get_assets(self) -> Dict[str, Any]:
        """获取资产列表"""
        if not self.access_token:
            return {"error": "Not authenticated"}
        
        url = f"https://{self.LAUNCHER_HOST}/launcher/api/public/assets/Windows"
        
        headers = {"Authorization": self._get_bearer_auth()}
        params = {"label": "Live"}
        
        try:
            response = self.session.get(url, headers=headers, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "message": response.text}
        except Exception as e:
            return {"error": "connection_failed", "message": str(e)}
    
    def get_catalog_items(self, namespace: str, catalog_ids: list) -> Dict[str, Any]:
        """批量获取商品目录项详情"""
        if not self.access_token:
            return {"error": "Not authenticated"}
        
        url = f"https://catalog-public-service-prod06.ol.epicgames.com/catalog/api/shared/namespace/{namespace}/bulk/items"
        
        headers = {"Authorization": self._get_bearer_auth()}
        params = {
            "id": ",".join(catalog_ids),
            "includeDLCDetails": "false",
            "includeMainGameDetails": "false",
            "country": "CN",
            "locale": "zh-CN"
        }
        
        try:
            response = self.session.get(url, headers=headers, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "message": response.text}
        except Exception as e:
            return {"error": "connection_failed", "message": str(e)}
    
    def get_store_product(self, namespace: str, slug: str = None) -> Dict[str, Any]:
        """通过 GraphQL 获取商店产品信息（包含本地化名称）"""
        url = "https://graphql.epicgames.com/graphql"
        
        # 使用 namespace 查询
        query = """
        query getProductByNamespace($namespace: String!, $locale: String!) {
            Catalog {
                catalogOffers(namespace: $namespace, locale: $locale, params: {count: 100}) {
                    elements {
                        id
                        title
                        description
                        namespace
                        productSlug
                        urlSlug
                        keyImages {
                            type
                            url
                        }
                    }
                }
            }
        }
        """
        
        headers = {
            "Content-Type": "application/json",
        }
        
        payload = {
            "query": query,
            "variables": {
                "namespace": namespace,
                "locale": "zh-CN"
            }
        }
        
        try:
            response = self.session.post(url, headers=headers, json=payload, timeout=30)
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "message": response.text}
        except Exception as e:
            return {"error": "connection_failed", "message": str(e)}
    
    def search_store(self, keywords: str) -> Dict[str, Any]:
        """在商店中搜索游戏"""
        url = "https://graphql.epicgames.com/graphql"
        
        query = """
        query searchStoreQuery($keywords: String!, $locale: String!, $country: String!) {
            Catalog {
                searchStore(keywords: $keywords, locale: $locale, country: $country, count: 10) {
                    elements {
                        title
                        id
                        namespace
                        description
                        productSlug
                        urlSlug
                    }
                }
            }
        }
        """
        
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "query": query,
            "variables": {
                "keywords": keywords,
                "locale": "zh-CN",
                "country": "CN"
            }
        }
        
        try:
            response = self.session.post(url, headers=headers, json=payload, timeout=30)
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "message": response.text}
        except Exception as e:
            return {"error": "connection_failed", "message": str(e)}
