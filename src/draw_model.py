"""序位 logit：把賽前評分差 d 轉成主勝／平／客勝的機率。"""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def predict(coef, d):
    """coef = (beta, c1, c2)。輸入只能是 d 這一欄，其他形狀一律報錯。"""
    d = np.asarray(d, dtype=float)
    if d.ndim != 1:
        raise ValueError("平局模型的輸入只能有「賽前評分差 d」這一欄")
    beta, c1, c2 = coef
    away = expit(c1 - beta * d)
    not_home = expit(c2 - beta * d)
    return np.column_stack([1 - not_home, not_home - away, away])


def fit(d, result):
    """用最大概似法估計係數。"""
    d, result = np.asarray(d, dtype=float), np.asarray(result)
    rows = np.arange(len(result))

    def unpack(x):  # 除以 100 只是讓搜尋穩定；exp 保證 c2 > c1
        return x[0] / 100, x[1], x[1] + np.exp(x[2])

    def loss(x):
        return -np.log(np.clip(predict(unpack(x), d)[rows, result], 1e-12, 1)).mean()

    return tuple(float(v) for v in unpack(minimize(loss, [0.5, -0.5, 0.0], method="BFGS").x))
