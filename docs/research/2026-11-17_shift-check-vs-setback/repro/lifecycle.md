# 10 条反馈的生命周期（原始数据）

由 `repro/lifecycle.py` 生成。

## 修改记录（read_annotations 按批次序号逐个重放）

| 反馈 | 批次序号 | 修改引用（批次文件时间戳） | 动作 | 版本指纹 |
|---|---|---|---|---|
| CAPR f-pc-104 | 297 | pc-20261116T034148.054Z-297#0 | 新建 | app_ver 1afa716bc5248d4b |
| CRNC f-pc-74 | 181 | pc-20261111T063129.213Z-181#0 | 新建 | app_ver 1afa716bc5248d4b |
| CRNC f-pc-74 | 300 | pc-20261117T015401.584Z-300#0 | 改 reference | app_ver 不变（1afa716bc5248d4b） |
| INDO f-pc-72 | 176 | pc-20261111T060815.647Z-176#0 | 新建 | app_ver 1afa716bc5248d4b |
| INDO f-pc-72 | 177 | pc-20261111T060912.401Z-177#0 | 改 family_start、start、target | app_ver 不变（1afa716bc5248d4b） |
| IXHL f-pc-94 | 267 | pc-20261116T025916.647Z-267#0 | 新建 | app_ver 1afa716bc5248d4b |
| IXHL f-pc-94 | 268 | pc-20261116T030046.293Z-268#0 | 改 note | app_ver 不变（1afa716bc5248d4b） |
| IXHL f-pc-94 | 269 | pc-20261116T030112.937Z-269#0 | 改 note | app_ver 不变（1afa716bc5248d4b） |
| IXHL f-pc-94 | 270 | pc-20261116T030404.253Z-270#1 | 改 issue | app_ver 不变（1afa716bc5248d4b） |
| IXHL f-pc-90 | 243 | pc-20261116T021546.911Z-243#0 | 新建 | app_ver 1afa716bc5248d4b |
| IXHL f-pc-90 | 300 | pc-20261117T015401.584Z-300#1 | 改 reference | app_ver 不变（1afa716bc5248d4b） |
| IZM f-pc-101 | 289 | pc-20261116T032011.098Z-289#0 | 新建 | app_ver 1afa716bc5248d4b |
| KULR f-pc-89 | 242 | pc-20261111T081721.869Z-242#0 | 新建 | app_ver 1afa716bc5248d4b |
| LUMN f-pc-95 | 270 | pc-20261116T030404.253Z-270#0 | 新建 | app_ver 1afa716bc5248d4b |
| LUMN f-pc-95 | 300 | pc-20261117T015401.584Z-300#2 | 改 reference | app_ver 不变（1afa716bc5248d4b） |
| QBTS f-pc-92 | 265 | pc-20261116T025228.972Z-265#0 | 新建 | app_ver 1afa716bc5248d4b |
| QBTS f-pc-92 | 300 | pc-20261117T015401.584Z-300#3 | 改 reference | app_ver 不变（1afa716bc5248d4b） |
| TNXP f-pc-93 | 266 | pc-20261116T025722.461Z-266#0 | 新建 | app_ver 1afa716bc5248d4b |
| TNXP f-pc-93 | 289 | pc-20261116T032011.098Z-289#1 | 改 issue | app_ver 不变（1afa716bc5248d4b） |

## 各版状态（现行判法回头算；范围里买点天数）

| 反馈 | 第 1 版 | 第 2 版 | 第 3 版 |
|---|---|---|---|
| CAPR f-pc-104 point | matched（范围里 1 天） | unmatched（范围里 0 天） | unmatched（范围里 0 天） |
| CRNC f-pc-74 family | matched（范围里 7 天） | matched（范围里 6 天） | matched（范围里 6 天） |
| INDO f-pc-72 range | matched（范围里 18 天） | matched（范围里 18 天） | matched（范围里 18 天） |
| IXHL f-pc-94 point | matched（范围里 1 天） | unmatched（范围里 0 天） | unmatched（范围里 0 天） |
| IXHL f-pc-90 family | matched（范围里 13 天） | matched（范围里 6 天） | unmatched（范围里 0 天） |
| IZM f-pc-101 point | matched（范围里 1 天） | unmatched（范围里 0 天） | unmatched（范围里 0 天） |
| KULR f-pc-89 range | matched（范围里 7 天） | matched（范围里 6 天） | matched（范围里 5 天） |
| LUMN f-pc-95 family | matched（范围里 21 天） | matched（范围里 21 天） | matched（范围里 20 天） |
| QBTS f-pc-92 family | matched（范围里 3 天） | matched（范围里 0 天） | matched（范围里 0 天） |
| TNXP f-pc-93 point | matched（范围里 1 天） | matched（范围里 1 天） | matched（范围里 1 天） |
