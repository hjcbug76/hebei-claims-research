# -*- coding: utf-8 -*-
"""统一数据路径配置（2026-12-08 路径改造）

8 个换期脚本原来把源表路径写死为 D:\\河北财险行业分析工作台\\数据\\202610\\，
换电脑必须逐脚本改。现在集中到本文件：

优先级：
  1. 环境变量 QWEN_DATA_DIR（换机只需设这一处）
  2. 本包相对位置 ../../数据/202610（若本包放在项目 docs/ 下）
  3. 原 D 盘绝对路径（本机默认，数字零漂移）

所有查找都用 glob 唯一匹配，匹配不到直接报清晰错误，不再静默取 [0] 抛 IndexError。
"""
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD_DIR = r"D:\河北财险行业分析工作台\数据\202610"


def _pick_data_dir():
    env = os.environ.get("QWEN_DATA_DIR")
    if env and os.path.isdir(env):
        return os.path.normpath(env)
    rel = os.path.normpath(os.path.join(HERE, "..", "..", "数据", "202610"))
    if os.path.isdir(rel):
        return rel
    if os.path.isdir(OLD_DIR):
        return OLD_DIR
    return rel  # 让 FileNotFoundError 给出清晰路径


DATA_DIR = _pick_data_dir()
CARTYPE_DIR = os.path.join(DATA_DIR, "分车型", "解包")


def find_one(pattern):
    """在 DATA_DIR 下按 glob 模式找唯一源表。"""
    hits = sorted(glob.glob(os.path.join(DATA_DIR, pattern)))
    if not hits:
        raise FileNotFoundError(
            "源表未找到：%s\n数据目录：%s\n"
            "换机请设置环境变量 QWEN_DATA_DIR 指向本期数据目录。" % (pattern, DATA_DIR)
        )
    if len(hits) > 1:
        raise RuntimeError(
            "源表匹配到多个文件，请收紧模式：%s\n  %s" % (pattern, "\n  ".join(hits))
        )
    return hits[0]


def platform_xlsx():
    return find_one("*车险平台运行情况*.xlsx")


def oct_xlsx():
    return find_one("*10月*车险承保情况统计*.xlsx")


def nov_xlsx():
    return find_one("*11.23--11.29*.xlsx")


if __name__ == "__main__":
    print("DATA_DIR    =", DATA_DIR)
    print("CARTYPE_DIR =", CARTYPE_DIR)
    for fn in (platform_xlsx, oct_xlsx, nov_xlsx):
        try:
            print(fn.__name__, "=", os.path.basename(fn()))
        except Exception as e:
            print(fn.__name__, "= [缺失]", str(e).splitlines()[0])
