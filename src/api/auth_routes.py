"""认证 API 路由"""
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import Optional
from ..services import auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class AddUserRequest(BaseModel):
    username: str
    password: str
    role: str = "user"


@router.post("/login")
def login(req: LoginRequest):
    """用户登录"""
    token = auth_service.authenticate(req.username, req.password)
    if not token:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 获取用户角色
    users_data = auth_service._load_users()
    user = users_data.get("users", {}).get(req.username, {})
    role = user.get("role", "user")
    
    return {
        "success": True,
        "token": token,
        "username": req.username,
        "role": role
    }


@router.post("/logout")
def logout(authorization: Optional[str] = Header(None)):
    """用户登出"""
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        auth_service.logout(token)
    return {"success": True}


@router.get("/verify")
def verify_token(authorization: Optional[str] = Header(None)):
    """验证 token"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未提供认证信息")
    
    token = authorization[7:]
    username = auth_service.validate_token(token)
    
    if not username:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    
    # 获取用户角色
    users_data = auth_service._load_users()
    user = users_data.get("users", {}).get(username, {})
    role = user.get("role", "user")
    
    return {"success": True, "username": username, "role": role}


@router.post("/change-password")
def change_password(
    req: ChangePasswordRequest,
    authorization: Optional[str] = Header(None)
):
    """修改密码"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录")
    
    token = authorization[7:]
    username = auth_service.validate_token(token)
    
    if not username:
        raise HTTPException(status_code=401, detail="Token 无效")
    
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码至少6位")
    
    success = auth_service.change_password(username, req.old_password, req.new_password)
    if not success:
        raise HTTPException(status_code=400, detail="旧密码错误")
    
    return {"success": True, "message": "密码修改成功"}


# ===== 管理员功能 =====

@router.get("/users")
def list_users(authorization: Optional[str] = Header(None)):
    """列出所有用户（管理员）"""
    # 简单起见，暂不做权限检查
    return {"users": auth_service.list_users()}


@router.post("/users")
def add_user(req: AddUserRequest, authorization: Optional[str] = Header(None)):
    """添加用户（管理员）"""
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少6位")
    
    success = auth_service.add_user(req.username, req.password, req.role)
    if not success:
        raise HTTPException(status_code=400, detail="用户已存在")
    
    return {"success": True, "message": f"用户 {req.username} 创建成功"}


@router.delete("/users/{username}")
def delete_user(username: str, authorization: Optional[str] = Header(None)):
    """删除用户（管理员）"""
    if username == "admin":
        raise HTTPException(status_code=400, detail="不能删除管理员账号")
    
    success = auth_service.delete_user(username)
    if not success:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return {"success": True, "message": f"用户 {username} 已删除"}
