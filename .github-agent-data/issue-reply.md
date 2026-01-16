已在分支 `ai-feat/issue-6-smoke-test` 提交变更（commit `0037406`）。

- 变更：新增 `smoke.txt`，内容为 `ok`。
- PR：当前环境无法访问 GitHub，未能直接创建；恢复网络后可运行：
  - `git push -u origin ai-feat/issue-6-smoke-test`
  - `gh pr create --title "feat(smoke): add smoke test file" --body "Closes #6\n\nAdds smoke.txt for the PR creation smoke test." --base main --head ai-feat/issue-6-smoke-test`
