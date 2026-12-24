"""path2_web —— path2 dag pattern 的 web 后端(发现/扫描/序列化/诊断)。

纯投影层:import path2_apps 跑 analyze/diagnose,把 path2.dag 数据结构投影成 JSON。
唯一动手的例外是 POST /repairs/jump:把用户要去的那个终端窗口调到最前(annotation/fix_jump.py)。
path2 本身不引入任何 web 依赖。
"""
