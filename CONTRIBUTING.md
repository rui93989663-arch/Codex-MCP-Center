# 投稿 / Contributing

只推荐公开的 MCP 项目。请先确认仓库尚未收录，再编辑 [community.json](community.json)，向数组追加一项。只修改该文件，提交 Pull Request，说明测试平台、依赖、权限及实际验证结果。不要提交密钥、安装命令、二进制文件或本机配置。

Suggest a public MCP project by adding one object to the array in [community.json](community.json). Check for duplicates first. Open a PR changing only that file. Describe the platform, prerequisites, permissions and what you tested. Do not include secrets, commands, binaries or local settings.

```json
[
  {"title":"Example","repo":"owner/project","desc":"Brief description of capabilities and prerequisites","cat":"开发工具"}
]
```

在仓库根目录运行 / Validate from the repository root:

```powershell
python -I community.py
```

维护者应人工核对项目归属、许可证、维护状态及风险。自动检查仅校验数据格式，不能证明项目安全。合并后订阅者可同步目录，不会自动安装。

Maintainers should verify ownership, licensing, maintenance status and risks. Schema checks alone do not establish safety. Merged listings are discoverable but never auto-installed.
