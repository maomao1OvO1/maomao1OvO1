# 维护约定

先读本文件与 README，再动代码。

本仓库是 GitHub 个人主页仓库。手写代码与配置只有 `scripts/code_stats.py` 和 `.github/workflows/` 下的三个工作流；`code-stats.json`、`code-stats.svg`、`profile-3d-contrib/profile-*.svg` 与 `output` 分支里的贪吃蛇 SVG 都是自动生成的产物，不手改，也不给生成物加注释。`assets/` 里是图片资源。

## 注释要求

任何 AI 或人修改本仓库代码时，新增或修改函数、脚本逻辑、工作流步骤、生成物结构，必须同时写或更新中文新手向注释。只改代码不写注释视为未完成，不允许提交。

- 注释说明：代码做什么、参数与返回值、数据从哪来到哪去、副作用（网络请求、写文件）、为什么这样做、改错会出什么问题、要同步改哪些文件。
- 面向所有读者，中立口吻；不写第一人称（我/我们/我的）与第二人称（你/你的），不写私人称呼、私人设备/路径/账号，不写给某个人看的留言。
- 旧注释与现状不符时在原处改写或删除，只保留对当前代码的正确说明；不追加【日期注记】层叠旧说明；文件头不写长变更日志，历史放提交记录。
- 不逐行复读代码，不写空话、表情和 AI 套话，不写工作汇报式的说明。
- 不泄漏密钥、口令、token 与私人信息。`scripts/code_stats.py` 只从环境变量 `GH_TOKEN` / `GITHUB_TOKEN` 读取令牌，代码与注释里不写具体值。
- 只改注释/文档时不得改变程序行为，不递增版本号，不改依赖。
- YAML 工作流只在块标量（`run: |`、`outputs: |`）之外加 `#` 注释；块标量内的行是脚本或配置内容，插入 `#` 行会改变执行内容。行尾注释前留一个空格。
- 工作流注释加在触发条件、权限、步骤和关键参数处；修改工作流逻辑时，用注释说明原因与影响。

## 生成物与工作流

- `scripts/code_stats.py` 由 `.github/workflows/code-stats.yml` 调用：统计公开仓库的代码总量，写出 `code-stats.json` 与 `code-stats.svg`，并提交回默认分支。修改统计口径或输出字段时，同步检查 README 引用的徽章字段（`human`）和总览图。
- `code-stats.json`、`code-stats.svg`、`profile-3d-contrib/profile-*.svg` 由 Actions 或 `scripts/code_stats.py` 生成，不手工编辑；需要更新时改脚本或工作流后让 Actions 重跑。
- 3D 贡献图由 `.github/workflows/3d-contrib.yml` 调用上游 action 生成；贡献贪吃蛇由 `.github/workflows/snake.yml` 生成并发布到 `output` 分支。README 引用 `profile-3d-contrib/profile-season-animate.svg` 与 `output` 分支的 `snake.svg`。
- `README.md` 是个人主页展示文档，作者署名与个人介绍属于主页的正常展示内容；新增或改写仓库说明、维护约定时仍按中立口吻，不写私人联系方式或本机路径。

## 验证方式

在仓库根目录执行：

1. 语法检查：`python -m py_compile scripts/code_stats.py`。
2. 去注释等价：对改动前与改动后的 `scripts/code_stats.py` 分别取语法树并比较，两份结果应一致（纯注释改动不改变语法树）。可先用 `git show HEAD:scripts/code_stats.py` 保存改动前版本，再分别执行 `python -c "import ast; print(ast.dump(ast.parse(open('文件路径', encoding='utf-8').read())))"`。
3. 工作流语法：用 YAML 解析器加载 `.github/workflows/*.yml`（例如 Python 的 PyYAML `yaml.safe_load`），改动前后解析结果应一致；没有解析器时至少确认新增行全部是整行 `#` 注释且位于块标量之外。
4. 用 `git diff --stat` 与 `git diff` 核对只改了注释/文档，并扫描新增注释里没有禁用的人称词、Emoji 或本机路径。
5. 不要随意在本地运行 `scripts/code_stats.py`：它会调用 GitHub API 并覆盖 `code-stats.json` 与 `code-stats.svg`；需要试跑时先确认目录与网络环境，或只在临时目录运行。

## 文档修改

- `README.md` 的「维护约定 / 代码注释」指向本文件；改动规则时两处保持一致。
- 自动生成的数据文件不手改；需要更正数据时改生成它们的脚本或工作流，或等待 Actions 重跑。
