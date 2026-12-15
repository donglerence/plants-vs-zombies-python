"""植物大战僵尸（Python · 2.5D 重制版）—— 程序入口。

运行方式：
    python main.py
"""

from __future__ import annotations

import sys


def main() -> int:
    try:
        from pvz.game import Game
    except ImportError as exc:  # 缺少依赖时给出提示
        print("无法导入 pygame，请先安装依赖：")
        print("    python -m pip install -r requirements.txt")
        print(f"详细错误：{exc}")
        return 1

    Game().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
