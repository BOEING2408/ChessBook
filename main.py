#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中国象棋棋谱应用 - 主入口
"""
import sys
import os

# 确保当前目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from chess_app import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("象棋棋谱")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("ChessBook")

    # 设置全局字体
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # 设置高 DPI 支持（PyQt6 默认启用）
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
