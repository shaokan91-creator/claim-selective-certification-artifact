# Threshold-Only 调参透明度报告

## 选择策略

- split: `dev_eval`
- objective: Among candidates with UCCR=0, maximize PAU, then Action Accuracy, then F1.
- tie-break: Prefer more conservative condition_limited threshold when the main metrics tie.
- 候选数: `108`

## 选中阈值

- support=`0.35`, conflict=`0.55`, condition_limited=`0.30`
- dev: UCCR=`0.0000`, PAU=`0.9933`, F1=`0.9754`, Action Acc=`0.5223`
- test transfer: UCCR=`0.0000`, PAU=`0.9732`, F1=`0.9620`, Action Acc=`0.5517`

## Top 候选（dev）

| support | conflict | condition | UCCR | PAU | F1 | Action Acc |
|---:|---:|---:|---:|---:|---:|---:|
| 0.35 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| 0.35 | 0.55 | 0.25 | 0.0000 | 0.9933 | 0.9754 | 0.5223 |
| 0.40 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.5191 |
| 0.45 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.5191 |
| 0.40 | 0.55 | 0.25 | 0.0000 | 0.9933 | 0.9754 | 0.5191 |
| 0.45 | 0.55 | 0.25 | 0.0000 | 0.9933 | 0.9754 | 0.5191 |
| 0.50 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.5159 |
| 0.50 | 0.55 | 0.25 | 0.0000 | 0.9933 | 0.9754 | 0.5159 |
| 0.55 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.4745 |
| 0.60 | 0.55 | 0.30 | 0.0000 | 0.9933 | 0.9754 | 0.4745 |

## 结论

当前 threshold-only baseline 不再是手工挑选的弱点，而是一个在 dev 上按安全优先网格搜索得到、并原样迁移到 test 的可复现 operating point。

