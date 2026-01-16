# 回复

未创建 PR（按 Issue 要求）。

取数时间（UTC）：`2026-01-16T12:32:09Z`

我在当前运行环境中无法解析 `huggingface.co`（`curl: (6) Could not resolve host: huggingface.co`），因此无法从 Hugging Face 官方接口拉取并贴出今日 Trending 列表。

你可以在可联网环境运行以下命令获取前 10 个 `author/name`：

```bash
date -u +"%Y-%m-%dT%H:%M:%SZ"
curl -sS "https://huggingface.co/api/trending?type=model" | python -c 'import json,sys;print("\n".join([x.get("repoId","") for x in json.load(sys.stdin)[:10]]))'
curl -sS "https://huggingface.co/api/trending?type=dataset" | python -c 'import json,sys;print("\n".join([x.get("repoId","") for x in json.load(sys.stdin)[:10]]))'
```

