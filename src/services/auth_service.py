"""本地用户认证服务"""
import os
import json
import hashlib
import secrets
from typing import Dict, Optional
from datetime import datetime, timedelta

AUTH_FILE = os.path.join(os.path.dirname(__file__), "../../data/users.json")
SESSIONS_FILE = os.path.join(os.path.dirname(__file__), "../../data/sessions.json")


def _hash_password(password: str, salt: str = None) -> tuple:
    """哈希密码"""
    if salt is None:
        salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return hashed.hex(), salt


def _load_users() -> Dict:
    """加载用户数据"""
    if os.path.exists(AUTH_FILE):
        with open(AUTH_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"users": {}}


def _save_users(data: Dict):
    """保存用户数据"""
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)
    with open(AUTH_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _load_sessions() -> Dict:
    """加载会话数据"""
    if os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def _save_sessions(data: Dict):
    """保存会话数据"""
    os.makedirs(os.path.dirname(SESSIONS_FILE), exist_ok=True)
    with open(SESSIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_default_admin():
    """初始化默认管理员账号"""
    data = _load_users()
    if not data.get("users"):
        # 创建默认管理员 admin/admin123
        hashed, salt = _hash_password("admin123")
        data["users"] = {
            "admin": {
                "password_hash": hashed,
                "salt": salt,
                "role": "admin",
                "created_at": datetime.utcnow().isoformat()
            }
        }
        _save_users(data)
        print("已创建默认管理员账号: admin / admin123")


def authenticate(username: str, password: str) -> Optional[str]:
    """验证用户，返回 token"""
    data = _load_users()
    user = data.get("users", {}).get(username)
    
    if not user:
        return None
    
    hashed, _ = _hash_password(password, user["salt"])
    if hashed != user["password_hash"]:
        return None
    
    # 生成 token
    token = secrets.token_hex(32)
    sessions = _load_sessions()
    sessions[token] = {
        "username": username,
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": (datetime.utcnow() + timedelta(days=7)).isoformat()
    }
    _save_sessions(sessions)
    
    return token


def validate_token(token: str) -> Optional[str]:
    """验证 token，返回用户名"""
    sessions = _load_sessions()
    session = sessions.get(token)
    
    if not session:
        return None
    
    # 检查是否过期
    expires_at = datetime.fromisoformat(session["expires_at"])
    if datetime.utcnow() > expires_at:
        del sessions[token]
        _save_sessions(sessions)
        return None
    
    return session["username"]


def logout(token: str):
    """登出"""
    sessions = _load_sessions()
    if token in sessions:
        del sessions[token]
        _save_sessions(sessions)


def change_password(username: str, old_password: str, new_password: str) -> bool:
    """修改密码"""
    data = _load_users()
    user = data.get("users", {}).get(username)
    
    if not user:
        return False
    
    # 验证旧密码
    hashed, _ = _hash_password(old_password, user["salt"])
    if hashed != user["password_hash"]:
        return False
    
    # 设置新密码
    new_hashed, new_salt = _hash_password(new_password)
    user["password_hash"] = new_hashed
    user["salt"] = new_salt
    _save_users(data)
    
    return True


def add_user(username: str, password: str, role: str = "user") -> bool:
    """添加用户（管理员功能）"""
    data = _load_users()
    
    if username in data.get("users", {}):
        return False
    
    hashed, salt = _hash_password(password)
    if "users" not in data:
        data["users"] = {}
    
    data["users"][username] = {
        "password_hash": hashed,
        "salt": salt,
        "role": role,
        "created_at": datetime.utcnow().isoformat()
    }
    _save_users(data)
    return True


def list_users() -> list:
    """列出所有用户"""
    data = _load_users()
    return [
        {"username": k, "role": v.get("role", "user"), "created_at": v.get("created_at")}
        for k, v in data.get("users", {}).items()
    ]


def delete_user(username: str) -> bool:
    """删除用户"""
    data = _load_users()
    if username in data.get("users", {}):
        del data["users"][username]
        _save_users(data)
        return True
    return False


# 启动时初始化默认管理员
init_default_admin()
