# 学伴 · AI 一对一学习教练

面向中国小学数学的可运行 MVP：响应式网页、可本机启动的 FastAPI 服务、知识点图谱、练习与学情记录、可拖动 AI 助手及 OpenAI-compatible 模型接入预留。

> 当前版本是可运行的本地原型，不是“保证提分”或替代学校/教师的承诺。示例知识点和练习由项目原创编写，不包含 TapXWorld/ChinaTextbook 或商业题库的教材原文、扫描件、OCR 或题目。接入第三方材料前必须核验许可/授权。

## 当前可用功能

- 学习首页、学段/版本/年级筛选、知识点浏览和前置关系查看。
- 诊断式练习、即时反馈、错题记录、复习推荐与学习概览。
- 可拖动、可收起的悬浮 AI 助手；本地讲解可用，配置模型后可调用 OpenAI-compatible API。
- 响应式桌面/手机网页；键盘可操作、减少动态效果设置。
- FastAPI + SQLite 本地 API；会话记录存于本机 `data/learning.db`。

## 本机启动（Windows / macOS / Linux）

需要 Python 3.10+。

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

打开 http://127.0.0.1:8000 。交互式 API 文档：http://127.0.0.1:8000/docs 。

## 配置大模型（可选）

复制 `.env.example` 为 `.env` 并设置 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`。服务启动时读取环境变量；API Key 不进入浏览器存储，也不应提交到 Git。兼容 OpenAI Chat Completions 格式的服务可通过对应 base URL 接入。具体服务商的接口、区域可用性和条款以其官方文档为准。

如果未配置模型，助手使用本地安全回退讲解，不会假装调用了远端模型。

## 桌面快捷启动

`run-windows.bat` 可在 Windows 启动本机网页服务并打开默认浏览器。要制作独立 EXE，使用 PyInstaller：

```bash
pip install pyinstaller
pyinstaller --onefile --name Xueban --add-data "web;web" --add-data "backend/data;backend/data" -m uvicorn backend.main:app
```

打包参数和静态文件定位可能需按目标平台调整；本仓库提交不会在你的电脑上自动安装程序或创建桌面快捷方式。推荐后续用 PyInstaller/Nuitka 加安装器并在干净 Windows 虚拟机验收。

## 重要边界

- 首发示例数据是最小演示集，尚非完整小学课程标准、教材映射或专家审定题库。
- 人教版/苏教版/北师大版标记仅用于演示筛选；不得据此宣称题目经对应出版社审定。
- 手机短信登录、二维码跨设备登录、云端账号同步、语音/拍照识题尚未实现；需要身份服务、短信供应商、部署环境、监护人同意和隐私评估。
- 当前服务器只绑定 loopback，适用于本地试用。不要将未加鉴权的服务暴露到公网。
- 学情状态是可解释的演示规则，不是临床/心理诊断，也不保证学习成绩。

## 项目结构

```text
backend/       FastAPI、SQLite、模型适配和示例图谱
web/           响应式网页客户端
schemas/       数据契约
scripts/       数据校验
 docs/         产品和数据治理说明
```

## 验证

```bash
python scripts/validate_dataset.py
python -m unittest discover -s tests -v
```

## 后续路线

1. 与教材授权方确认来源及可处理范围，建立版本化内容清单和审核流程。
2. 扩展小学年级/学科/出版社映射，邀请一线教师审核知识点依赖和题目。
3. 增加监护人账号、认证、短信/扫码登录、同步和数据删除导出。
4. 做模型路由、评测、成本预算、内容安全与生产部署。
5. 完成桌面安装包签名及真实 Windows、iOS/Android 端验证。
