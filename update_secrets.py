"""
更新 GitHub Secrets 的工具模块
使用 GitHub API + libsodium 加密
"""
import base64
import os
import requests
from nacl import encoding, public
from utils import load_tokens


def encrypt_secret(public_key: str, secret_value: str) -> str:
    """使用 GitHub 公钥加密 secret 值"""
    public_key_bytes = public.PublicKey(
        public_key.encode("utf-8"), encoding.Base64Encoder
    )
    sealed_box = public.SealedBox(public_key_bytes)
    encrypted = sealed_box.encrypt(secret_value.encode("utf-8"))
    return base64.b64encode(encrypted).decode("utf-8")


def get_repo_public_key(token: str, owner: str, repo: str) -> dict:
    """获取仓库的公钥（用于加密 secrets）"""
    url = f"https://api.github.com/repos/{owner}/{repo}/actions/secrets/public-key"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    return resp.json()


def update_secret(token: str, owner: str, repo: str, secret_name: str, secret_value: str) -> bool:
    """更新单个 GitHub Secret"""
    key_data = get_repo_public_key(token, owner, repo)
    encrypted_value = encrypt_secret(key_data["key"], secret_value)
    
    url = f"https://api.github.com/repos/{owner}/{repo}/actions/secrets/{secret_name}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    data = {
        "encrypted_value": encrypted_value,
        "key_id": key_data["key_id"]
    }
    resp = requests.put(url, headers=headers, json=data)
    resp.raise_for_status()
    return True


def update_epic_tokens(tokens_file: str = None) -> bool:
    """更新所有 Epic 相关的 GitHub Secrets"""
    github_token = os.environ.get("GH_PAT")
    repo_full_name = os.environ.get("GITHUB_REPOSITORY")
    
    if not github_token:
        print("Warning: GH_PAT not set, skipping secrets update")
        return False
    
    if not repo_full_name:
        print("Warning: GITHUB_REPOSITORY not set")
        return False
    
    owner, repo = repo_full_name.split("/")
    tokens = load_tokens()
    
    secrets_map = {
        "EPIC_ACCESS_TOKEN": tokens.get("access_token", ""),
        "EPIC_REFRESH_TOKEN": tokens.get("refresh_token", ""),
        "EPIC_ACCOUNT_ID": tokens.get("account_id", ""),
        "EPIC_DISPLAY_NAME": tokens.get("display_name", "")
    }
    
    updated = 0
    for secret_name, secret_value in secrets_map.items():
        if secret_value:
            try:
                update_secret(github_token, owner, repo, secret_name, secret_value)
                print(f"✓ Updated {secret_name}")
                updated += 1
            except Exception as e:
                print(f"✗ Failed to update {secret_name}: {e}")
    
    print(f"\nUpdated {updated}/{len(secrets_map)} secrets")
    return updated > 0


if __name__ == "__main__":
    update_epic_tokens()
