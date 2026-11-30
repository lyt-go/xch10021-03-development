"""业务路由汇总：通用模块共用资源路由，污染源取证走专用领域路由。"""
from __future__ import annotations

from app.routers import investigation, resource

# resource 含通配 /api/{module}，专用取证路由先注册以优先精确匹配。
ROUTERS = [investigation, resource]
