"""
提示词测试平台 - 启动入口
"""
import os
import uvicorn
import config


def main():
    # 确保 data 目录存在
    os.makedirs(config.DATA_DIR, exist_ok=True)

    print("=" * 50)
    print("  提示词测试平台")
    print(f"  访问地址: http://{config.HOST}:{config.PORT}")
    print("=" * 50)

    uvicorn.run(
        "backend.app:app",
        host=config.HOST,
        port=config.PORT,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
