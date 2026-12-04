"""
SQLite 数据库初始化和连接管理
"""
import aiosqlite
import os
import config


async def get_db() -> aiosqlite.Connection:
    """获取数据库连接"""
    db = await aiosqlite.connect(config.DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    """初始化数据库表"""
    os.makedirs(config.DATA_DIR, exist_ok=True)

    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")

        # 用户表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TEXT NOT NULL
            )
        """)

        # API Key 表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL DEFAULT '',
                is_shared INTEGER DEFAULT 0,
                name TEXT NOT NULL,
                provider TEXT NOT NULL,
                encrypted_key TEXT NOT NULL,
                base_url TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # 模型配置表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS models (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL DEFAULT '',
                is_shared INTEGER DEFAULT 0,
                name TEXT NOT NULL,
                api_key_id TEXT NOT NULL,
                api_format TEXT NOT NULL DEFAULT 'openai_chat',
                model_name TEXT NOT NULL,
                temperature REAL DEFAULT 1.0,
                top_p REAL DEFAULT 1.0,
                thinking INTEGER DEFAULT 0,
                thinking_default TEXT DEFAULT 'unknown',
                thinking_off_param TEXT DEFAULT 'unknown',
                thinking_on_param TEXT DEFAULT 'unknown',
                extra_params TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (api_key_id) REFERENCES api_keys(id) ON DELETE CASCADE
            )
        """)

        # 对话表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                model_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # 消息表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                order_index INTEGER NOT NULL,
                stats TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)

        # 数据集表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # 数据集条目表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dataset_items (
                id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                messages TEXT NOT NULL,
                expected_answer TEXT DEFAULT '',
                variables TEXT DEFAULT '{}',
                name TEXT DEFAULT '',
                description TEXT DEFAULT '',
                order_index INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
            )
        """)

        # 评测任务表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS eval_tasks (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                dataset_id TEXT NOT NULL,
                model_ids TEXT NOT NULL,
                eval_mode TEXT NOT NULL DEFAULT 'last_only',
                match_type TEXT NOT NULL DEFAULT 'exact',
                threshold REAL DEFAULT 0.9,
                llm_judge_model_id TEXT,
                temperature REAL,
                top_p REAL,
                thinking INTEGER,
                status TEXT NOT NULL DEFAULT 'pending',
                results TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
            )
        """)
        try:
            await db.execute("ALTER TABLE eval_tasks ADD COLUMN temperature REAL")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE eval_tasks ADD COLUMN top_p REAL")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE eval_tasks ADD COLUMN thinking INTEGER")
        except Exception:
            pass

        try:
            await db.execute("ALTER TABLE messages ADD COLUMN reasoning_content TEXT")
        except Exception:
            pass

        try:
            await db.execute("ALTER TABLE messages ADD COLUMN tool_calls TEXT")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE messages ADD COLUMN tool_call_id TEXT")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE messages ADD COLUMN name TEXT")
        except Exception:
            pass

        # 思考参数兼容性字段迁移
        try:
            await db.execute("ALTER TABLE models ADD COLUMN thinking_default TEXT DEFAULT 'unknown'")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE models ADD COLUMN thinking_off_param TEXT DEFAULT 'unknown'")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE models ADD COLUMN thinking_on_param TEXT DEFAULT 'unknown'")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE models ADD COLUMN extra_params TEXT DEFAULT '{}'")
        except Exception:
            pass

        try:
            await db.execute("ALTER TABLE dataset_items ADD COLUMN name TEXT DEFAULT ''")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE dataset_items ADD COLUMN description TEXT DEFAULT ''")
        except Exception:
            pass

        # 添加 system_prompt 和 tools 到 conversations
        try:
            await db.execute("ALTER TABLE conversations ADD COLUMN system_prompt TEXT DEFAULT ''")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE conversations ADD COLUMN tools TEXT DEFAULT ''")
        except Exception:
            pass

        # 添加 system_prompt 和 tools 到 dataset_items
        try:
            await db.execute("ALTER TABLE dataset_items ADD COLUMN system_prompt TEXT DEFAULT ''")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE dataset_items ADD COLUMN tools TEXT DEFAULT ''")
        except Exception:
            pass
            
        # 多用户与共享数据迁移
        import bcrypt
        import uuid
        from datetime import datetime, timezone
        
        try:
            await db.execute("ALTER TABLE api_keys ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
            await db.execute("ALTER TABLE api_keys ADD COLUMN is_shared INTEGER DEFAULT 0")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE models ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
            await db.execute("ALTER TABLE models ADD COLUMN is_shared INTEGER DEFAULT 0")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE conversations ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE datasets ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE eval_tasks ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")
        except Exception:
            pass
            
        # 初始化管理员账户并迁移数据
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            if row[0] == 0:
                admin_id = str(uuid.uuid4())
                hashed_pw = bcrypt.hashpw("tangluyang".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                now_str = datetime.now(timezone.utc).isoformat()
                await db.execute(
                    "INSERT INTO users (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                    (admin_id, "tangluyang", hashed_pw, "admin", now_str)
                )
                
                # 更新所有历史数据的 user_id 为管理员 ID
                tables_to_migrate = ["api_keys", "models", "conversations", "datasets", "eval_tasks"]
                for table in tables_to_migrate:
                    await db.execute(f"UPDATE {table} SET user_id = ? WHERE user_id = '' OR user_id IS NULL", (admin_id,))


        # 全局设置表
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        # 插入默认设置
        await db.execute("""
            INSERT OR IGNORE INTO settings (key, value) VALUES ('similarity_threshold', '0.9')
        """)

        await db.commit()
        print("数据库初始化完成")
