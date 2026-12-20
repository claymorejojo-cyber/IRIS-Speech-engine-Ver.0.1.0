"""IRIS-Speech-engine (based on AivisSpeech Engine)."""

import os

__version__ = "latest"

# IRIS-Speech-engine 独自バージョン
IRIS_ENGINE_VERSION = "0.1.0"

# 環境変数 TRANSFORMERS_NO_ADVISORY_WARNINGS を設定して transformers の warning_advice() を無効化
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
