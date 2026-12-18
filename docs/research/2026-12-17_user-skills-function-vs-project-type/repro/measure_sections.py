"""按文件与行号区间统计字符数并估 token（只读）。
token 估算：tok ≈ a×中日韩字符 + 0.46×其余字符，a 取 1.15（裁剪回归，偏低）与 1.30（不裁剪回归）两端，
系数由 measure_token_ratio.py + fit_token_coef.py 在本机会话转录上回归得到。输出列：字符数、token 低值、token 高值。
用法：python3 measure_sections.py   （区间写在 ITEMS 里）
"""
import os, re
H = os.path.expanduser
S = H('~/.claude/skills')
def est(t):
    cjk = len(re.findall(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]', t))
    o = len(t) - cjk
    return len(t), round(1.15 * cjk + 0.46 * o), round(1.30 * cjk + 0.46 * o)
def lines(path, ranges):
    L = open(path, encoding='utf-8').read().split('\n')
    out = []
    for a, b in ranges:
        out += L[a - 1:b]
    return '\n'.join(out)
def desc(path):
    t = open(path, encoding='utf-8').read().split('---')[1]
    m = re.search(r'^description:\s*(.*)$', t, re.M)
    return m.group(1)
ITEMS = [
 # (标签, 文件, 区间列表)；区间为 None 表示整文件
 ('test-suite 全文', f'{S}/test-suite/SKILL.md', None),
 ('test-suite 显卡相关', f'{S}/test-suite/SKILL.md', [(19,19),(24,24),(29,29),(35,37),(48,55),(98,98),(101,102),(118,118)]),
 ('test-suite 慢清单/页面测试/浏览器/结果目录/本机服务', f'{S}/test-suite/SKILL.md', [(73,81),(115,115),(119,121),(141,150)]),
 ('test-suite 内存包装 wrap/slice', f'{S}/test-suite/SKILL.md', [(95,97),(122,123)]),
 ('test-suite 按 import 挑测试(Python 专属)', f'{S}/test-suite/SKILL.md', [(57,71)]),
 ('parallel-tickets 全文', f'{S}/parallel-tickets/SKILL.md', None),
 ('parallel-tickets 长作业/重活/GPU/计时', f'{S}/parallel-tickets/SKILL.md', [(49,51),(74,74),(82,82),(93,93),(98,98),(134,134),(140,143),(154,169),(183,183),(192,197),(247,247)]),
 ('parallel-tickets 周限额(账号级)', f'{S}/parallel-tickets/SKILL.md', [(24,24),(38,39),(105,109),(199,201),(204,204)]),
 ('ticket-agent.md 全文', f'{S}/parallel-tickets/references/ticket-agent.md', None),
 ('ticket-agent.md 长作业/重活/GPU/计时', f'{S}/parallel-tickets/references/ticket-agent.md', [(64,78),(82,82),(115,117),(131,131),(143,145)]),
 ('ticket-agent.md 后台跑+check(通用)', f'{S}/parallel-tickets/references/ticket-agent.md', [(56,56)]),
 ('ticket-agent.md test-suite 依赖', f'{S}/parallel-tickets/references/ticket-agent.md', [(30,30),(43,45)]),
 ('question-agent.md 全文', f'{S}/parallel-tickets/references/question-agent.md', None),
 ('human-ticket 全文', f'{S}/human-ticket/SKILL.md', None),
 ('human-ticket python/长作业/GPU/训练', f'{S}/human-ticket/SKILL.md', [(74,74),(76,76),(99,99),(106,106)]),
 ('write-user-doc 全文', f'{S}/write-user-doc/SKILL.md', None),
 ('write-user-doc 统计概念表', f'{S}/write-user-doc/SKILL.md', [(38,57)]),
 ('worktree-prep 全文', f'{S}/worktree-prep/SKILL.md', None),
 ('agent-team 全文', f'{S}/agent-team/SKILL.md', None),
 ('customize-issue-tracker 全文', f'{S}/customize-issue-tracker/SKILL.md', None),
 ('clash-verge-add-isp 全文', f'{S}/clash-verge-add-isp/SKILL.md', None),
 ('dlproxy 全文', f'{S}/dlproxy/SKILL.md', None),
 ('env-note-keeper 全文', f'{S}/env-note-keeper/SKILL.md', None),
 ('implementation-tickets.md 全文(源)', f'{S}/customize-issue-tracker/references/implementation-tickets.md', None),
 ('implementation-tickets.md 长作业/GPU', f'{S}/customize-issue-tracker/references/implementation-tickets.md', [(277,284),(427,454),(543,545),(560,562)]),
 ('decision-tickets.md 全文(源)', f'{S}/customize-issue-tracker/references/decision-tickets.md', None),
 ('decision-tickets.md 计算重活/Targeted evidence', f'{S}/customize-issue-tracker/references/decision-tickets.md', [(259,262),(295,328)]),
 ('review-planning.md 全文(源)', f'{S}/customize-issue-tracker/references/review-planning.md', None),
 ('spec-synthesis.md 全文(源)', f'{S}/customize-issue-tracker/references/spec-synthesis.md', None),
 ('issue-tracker ours 全文(源)', f'{S}/customize-issue-tracker/references/issue-tracker-local.ours.md', None),
 ('rules/color-vision.md', H('~/.claude/rules/color-vision.md'), None),
 ('rules/playwright.md', H('~/.claude/rules/playwright.md'), None),
 ('rules/proxy.md', H('~/.claude/rules/proxy.md'), None),
 ('rules/ui-text-style.md', H('~/.claude/rules/ui-text-style.md'), None),
 ('rules/scratch-records.md', H('~/.claude/rules/scratch-records.md'), None),
 ('~/.claude/CLAUDE.md 全文', H('~/.claude/CLAUDE.md'), None),
 ('CLAUDE.md L15-16 实施票方式', H('~/.claude/CLAUDE.md'), [(15,16)]),
 ('CLAUDE.md L20 Matt 票务约定', H('~/.claude/CLAUDE.md'), [(20,20)]),
 ('CLAUDE.md L21-22 主目录/worktree', H('~/.claude/CLAUDE.md'), [(21,22)]),
 ('CLAUDE.md L23 大文件', H('~/.claude/CLAUDE.md'), [(23,23)]),
 ('CLAUDE.md L4 实验结果汇报', H('~/.claude/CLAUDE.md'), [(4,4)]),
 ('TS CLAUDE.md 全文', H('~/PycharmProjects/Trade_Strategy/CLAUDE.md'), None),
 ('TS CLAUDE.md 测试段 L91-96', H('~/PycharmProjects/Trade_Strategy/CLAUDE.md'), [(91,96)]),
 ('TS CLAUDE.md 页面测试 L94-96', H('~/PycharmProjects/Trade_Strategy/CLAUDE.md'), [(94,96)]),
 ('TS CLAUDE.md worktree 段 L98-105', H('~/PycharmProjects/Trade_Strategy/CLAUDE.md'), [(98,105)]),
 ('SF AGENTS.md 重活预算 L40-55', H('~/Projects2023/ShapeFormer/AGENTS.md'), [(40,55)]),
 ('ShapeFormer AGENTS.md 全文', H('~/Projects2023/ShapeFormer/AGENTS.md'), None),
 ('ShapeFormer AGENTS.md 重活预算/后台/worktree/测试', H('~/Projects2023/ShapeFormer/AGENTS.md'), [(40,101)]),
 ('ShapeFormer impl-tickets 扩展:看样本(previews)', H('~/Projects2023/ShapeFormer/docs/agents/implementation-tickets.md'), [(573,601)]),
]
if __name__ == '__main__':
    for lab, p, r in ITEMS:
        t = open(p, encoding='utf-8').read() if r is None else lines(p, r)
        c, lo, hi = est(t)
        print(f'{lab}\t{c}\t{lo}\t{hi}')
    print('--- 描述清单（每轮常驻）')
    for d in ['agent-team','clash-verge-add-isp','dlproxy','env-note-keeper','test-suite','worktree-prep','write-user-doc','customize-issue-tracker','human-ticket','parallel-tickets']:
        t = desc(f'{S}/{d}/SKILL.md'); c, k, _ = est(t)
        dis = 'disable-model-invocation: true' in open(f'{S}/{d}/SKILL.md', encoding='utf-8').read().split('---')[1]
        print(f'{d}\t{c}\t{k}\t{"不进清单" if dis else "进清单"}')
