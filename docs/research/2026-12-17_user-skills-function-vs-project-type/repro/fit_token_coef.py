"""用 measure_token_ratio.py 的输出拟合 tok ≈ a×中日韩字符 + b×其余字符（只读）。
步骤：python3 measure_token_ratio.py <转录...> 的输出过滤 0.2<tok/char<2.5，取 cjk/other/delta 三列写成 TSV，再跑本脚本。
输出两组系数：不裁剪的最小二乘，以及逐轮丢掉残差最大 20% 的裁剪版（后者偏低，引用时给区间）。
"""
import sys
import numpy as np
rows = [list(map(float, l.split('\t'))) for l in open(sys.argv[1]) if l.strip()]
A = np.array([[r[0], r[1]] for r in rows]); y = np.array([r[2] for r in rows])
coef, *_ = np.linalg.lstsq(A, y, rcond=None)
print('untrimmed', coef, len(y))
idx = np.arange(len(y))
for it in range(5):
    coef, *_ = np.linalg.lstsq(A[idx], y[idx], rcond=None)
    res = np.abs(y - A @ coef) / np.maximum(y, 1)
    idx = np.where(res < np.percentile(res[idx], 80))[0]
print('trimmed x5', coef, len(idx))
