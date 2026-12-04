"""把賠率換算成機率。"""
import numpy as np


def implied(odds):
    """odds: 每列為（主勝, 平, 客勝）的十進位賠率。回傳（去抽成機率, 抽成率）。"""
    q = 1 / np.asarray(odds, dtype=float)
    total = q.sum(axis=1, keepdims=True)
    return q / total, total[:, 0] - 1
