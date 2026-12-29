# Commute Podcast

把 Issue 里的中文口播稿自动合成 MP3，发布到 GitHub Releases，并更新 GitHub Pages 上的节目主页和 Podcast RSS。

- 节目主页：https://beckghub.github.io/commute-podcast/
- RSS：https://beckghub.github.io/commute-podcast/feed.xml

默认音色 `zh-CN-YunxiNeural`，默认语速 `+5%`。语音合成使用免费的 `edge-tts`，不需要 API Key。

## 一次性设置 GitHub Pages

合并到 `main` 之后，打开仓库 **Settings → Pages**：

1. **Source** 选 **Deploy from a branch**
2. **Branch** 选 `main`
3. 目录选 `/docs`
4. 保存

几分钟后即可打开节目主页和 `feed.xml`。封面图是 `docs/cover.png`（1400×1400），Apple Podcasts 和 Pocket Casts 可以直接识别。

仓库需要允许 Actions 写回内容：

1. **Settings → Actions → General**
2. **Workflow permissions** 选 **Read and write permissions**
3. 如有需要，勾选允许 GitHub Actions 创建 Pull Request 以外的仓库写入（本工作流会直接推送到 `main`，并创建 Release）

## 如何订阅

复制 RSS 地址：

```
https://beckghub.github.io/commute-podcast/feed.xml
```

- **Apple Podcasts**：资料库 → 通过 URL 关注节目 → 粘贴 RSS
- **Overcast**：Add URL → 粘贴 RSS
- **Pocket Casts**：搜索页右上角 `+` → 粘贴 RSS
- **小宇宙**：我的 → 订阅 → 输入 RSS 链接

也可以先打开节目主页，用页面里的播放器试听。

## 如何发布一集

### 用 Issue 发布（推荐）

1. 新建 Issue
2. 标题写成节目名
3. 正文贴上口播稿（纯文本中文即可，偶尔夹杂 GitHub、API 这类英文术语没有问题）
4. 提交

满足下面任一条件就会开始合成：

- Issue 带有 `episode` 标签
- Issue 由仓库所有者（`BeckGHub`）创建

已经带有 `published` 标签的 Issue 会被跳过，避免重复发布。

发布成功后，工作流会：

1. 用 `edge-tts` 生成 MP3
2. 把 MP3 上传到 GitHub Release（例如 `ep-12`），避免把二进制文件写进 git 历史
3. 更新 `data/episodes.json`、`docs/feed.xml`、`docs/index.html` 并提交回 `main`
4. 在 Issue 下评论 MP3 地址、RSS 地址和时长
5. 加上 `published` 标签并关闭 Issue

### 用 Actions 手动发布

打开 **Actions → Publish episode → Run workflow**，填写：

- `title`：节目标题
- `script`：口播稿
- `voice`：可选
- `rate`：可选
- `source_url`：可选，原文链接

手动发布没有 Issue 编号，Release 标签形如 `ep-YYYYMMDD-slug`。

## 如何改音色和设置

优先级从高到低：

1. 本次手动运行填写的 `voice` / `rate`
2. 口播稿开头的元数据行
3. 仓库变量 `PODCAST_VOICE`、`PODCAST_RATE`
4. `podcast_config.json` 里的 `default_voice`、`default_rate`

口播稿开头可以写：

```
voice: zh-CN-XiaoxiaoNeural
rate: +0%
source_url: https://example.com/article

今天通勤路上，我们聊一下 GitHub Actions 怎么把一篇稿子变成播客。
```

`source_url:`（或别名 `source:`）会从口播稿里去掉，不会被语音读出来，并显示在节目主页和 RSS 摘要里。只接受 `http://` 或 `https://` 链接。

常用中文音色：

- `zh-CN-YunxiNeural`：男声，默认
- `zh-CN-XiaoxiaoNeural`：女声
- `zh-CN-YunjianNeural`：男声，更沉稳
- `zh-CN-XiaoyiNeural`：女声

节目名称、简介、作者、站点地址也在 `podcast_config.json` 里修改。改完后可在本地重建页面：

```
python scripts/build_site.py --cover
```

## 本地开发

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python scripts/build_site.py --cover
```

合成单集（需要能访问 edge-tts 服务）：

```
python scripts/publish_episode.py \
  --title "测试节目" \
  --script-file script.txt \
  --output /tmp/episode.mp3 \
  --result-json /tmp/episode-result.json
```

## 仓库结构

- `.github/workflows/publish-episode.yml`：Issue / 手动触发的发布工作流
- `scripts/`：清洗稿件、TTS、测量时长、生成 RSS / 主页 / 封面
- `data/episodes.json`：全部节目的结构化元数据
- `docs/`：GitHub Pages 站点（`index.html`、`feed.xml`、`cover.png`）
- `podcast_config.json`：节目标题、作者、默认音色和语速
