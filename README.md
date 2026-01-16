# GitHub Star Top 100

一个小工具：通过 GitHub Search API 获取 **Star 数最高的 Top 100 仓库**，并输出 **JSON + Markdown**。

## 运行环境

- Python 3.11+
- 可选：设置 `GITHUB_TOKEN`（或 `GH_TOKEN`）以提升速率限制

## 使用方式

默认查询（等价于 `stars:>0`，按 star 降序）：

```bash
python3 github_star_top100.py
```

按语言筛选（会将 `language:<LANG>` 追加到 query）：

```bash
python3 github_star_top100.py --language Python
```

自定义搜索条件（GitHub Search qualifiers）：

```bash
python3 github_star_top100.py --q "stars:>50000 archived:false"
python3 github_star_top100.py --q "topic:machine-learning stars:>10000" --language Python
```

指定输出路径：

```bash
python3 github_star_top100.py --json out/top100.json --markdown out/top100.md
```

设置 token（可选）：

```bash
GITHUB_TOKEN=xxxx python3 github_star_top100.py --language Go
```

## 输出

- `top100.json`：结构化数据（包含 rank/full_name/url/description/stars/language）
- `top100.md`：Markdown 表格，便于直接贴到文档里

