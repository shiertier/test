# GitHub Star Top 100

一个最小 CLI：用 GitHub Search API 按 stars 降序获取 Top 100 仓库，同时输出 JSON + Markdown。

## 依赖

- Python 3.12+

## 使用

```bash
python gh_star_top.py
python gh_star_top.py --language Python
python gh_star_top.py --q "topic:cli archived:false"
```

默认输出：

- `top100.json`
- `top100.md`

可选参数：

- `--language <x>`：追加 `language:<x>`
- `--q "<qualifiers>"`：追加额外查询条件
- `--limit <1-100>`：默认 100
- `--json-out <path>` / `--md-out <path>`：自定义输出路径

## 测试

```bash
python -m unittest discover -s tests
```

## Token（推荐）

不带 Token 很快会触发 GitHub API rate limit。可通过环境变量提供：

```bash
export GITHUB_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
python gh_star_top.py --language Python
```
