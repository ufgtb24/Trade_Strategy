"""悬停说明的中英两版(后端一侧)。

界面顶栏的 `tip: en | zh` 只切换悬停说明。接口里会进悬停的固定说明句子(mapping 的问题、反馈状态读不到的原因、
保存被拒的原因、本机指纹读不到的原因)写成 bi(en, zh),放进同级的 `<字段>_bi`;原字段保留原值不变
(Python 一侧的代码和测试读它),等于同一个 bi 里原来那种语言的版本,文字只写一处。前端只读 `_bi`。
拼进句子的数据(app 名、node 名、日期、编号、异常原话)两版原样。

例外(有意不翻,两版原样带着):保存被拒里逐字段的形状校验原话(annotation/store.py 的 _op_problems 一族返回的
中文句子)。它们只在前端发错形状时出现,是开发期报错,按原样报错处理;外面那层「op i: / 第 i 条：」照常两版。
读不出的题文件(`/questions` 的 problems_bi)、说明文件(`/remarks` 的 problems_bi)也原样带着:原因是 annotation/questions.py、
annotation/remarks.py 逐字段的形状原话;读不出的毛病记录(`/progress` 的 fixes_problems_bi,annotation/tool_bugs.py)同样。它们不只在开发期出现,两台机器代码版本不一致时(格式版本更新、题型不认识)也会出现,
en 档下悬停里的原因仍只有中文:这是认可过的例外,要两版得让 problems() 给出结构化的原因;
「位置: / 位置：」照常两版,外面那层说明由页面加。
"""
from __future__ import annotations


def bi(en: str, zh: str) -> dict[str, str]:
    """一条说明的两版 {en, zh};任一版为空串即 ValueError(没有说明时用 None,不要写 bi('', ''))。"""
    if not en or not zh:
        raise ValueError(f"bi(): both versions are required (en={en!r}, zh={zh!r})")
    return {"en": en, "zh": zh}
