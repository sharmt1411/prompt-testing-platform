"""
提示词测试平台 - 配置文件
"""
import os

# 数据库路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "prompt_test.db")

# 服务器配置
HOST = "127.0.0.1"
PORT = 8766

# 加密密钥（首次运行自动生成，存储在 data 目录）
ENCRYPTION_KEY_PATH = os.path.join(DATA_DIR, ".encryption_key")

# 前端静态文件路径
FRONTEND_DIST_DIR = os.path.join(BASE_DIR, "frontend", "dist")

# JWT 鉴权配置
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "default-dev-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days
