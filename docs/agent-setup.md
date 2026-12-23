# Agent 自装手册 — open-source-gap-fixes

## 1. 环境确认

```bash
python3 --version
```

## 2. 安装

```bash
git clone https://github.com/tanbopiao/open-source-gap-fixes.git
cd open-source-gap-fixes
# 安装与运行方式见 README 快速开始节
```

## 3. 验证

```bash
python3 -m unittest discover -s <条目目录>/tests -v
```

## 4. 首次调用自检

按 README 快速开始/用法节跑一遍，输出与 README 预期一致即接入完成。

## 5. 常见问题

- **安装失败**：确认网络可达与 Python 版本；具体依赖以 README 为准。
- **行为与 README 不符**：以 README 最新说明为准，必要时提 issue。
