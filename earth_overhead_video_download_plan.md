# Earth Overhead Video–Narration Dataset 下载任务说明

**项目名称：** `EarthOverhead-200h`

**任务目标：** 从 3 个官方科学媒体网站下载“地球俯视视角 + 官方讲解/分析文本”的视频数据，用于学术研究中的 Earth / Urban / Climate World Model 训练。同时，下载同一来源中**高质量、具有详细官方说明的图片**，作为图像-文本补充数据。

**核心要求：**

- 视频格式：统一为 `720p.mp4`，即 1280×720 H.264 MP4。
- 视频总时长：最终可用视频时长 **≥ 200 小时**。
- 图片要求：下载高质量图片，尤其是卫星图、地球科学可视化图、灾害图、海洋/陆地/山脉/冰雪/火灾/飓风等图片；图片必须带有较详细的官方说明、caption、description 或 article text。
- 文本要求：每条视频必须在 `jsonl` 中保存 `video_id`、`video_title`、`official_description`、`reconstructed_narration`。每条图片必须保存 `image_id`、`image_title`、`official_description`、`reconstructed_caption`。
- 数据来源：只使用 NASA / NOAA 官方开放页面中可下载的公开视频和高质量图片，不下载 YouTube、BBC、NatGeo、Discovery、Netflix 等商业纪录片素材。
- 授权记录：每条数据都必须保留 source URL、asset URL、credit、rights notice、download date。

---

## 1. 三个数据源

本任务只使用以下 3 个网站/平台。

| 优先级 | 网站 | 入口 | 下载内容 | 用途 |
|---:|---|---|---|---|
| 1 | NOAA Earth from Orbit / GOES-R videos | https://goes-r.noaa.gov/multimedia/videos/earthfromOrbit.html | 视频、transcript、页面文章、相关高质量图像 | 核心视频源；大量短视频包含 `Download Video` 和 `Transcript`，适合“卫星俯视 + 灾害/气象讲解”。 |
| 2 | NASA Scientific Visualization Studio / SVS | https://svs.gsfc.nasa.gov/ | 视频、字幕、说明文本、可视化图片、preview images、still frames | 高质量地球科学可视化；适合海洋、火灾、气候、卫星、ISS 地球视角、夜光地球等。 |
| 3 | NASA Image and Video Library | https://images.nasa.gov/；API: https://images-api.nasa.gov/ | 视频、caption、metadata、图片、图片说明 | 批量补足规模；通过 API 搜索 `media_type=video` 和 `media_type=image`。 |

> 注意：NOAA Earth from Orbit 和 NASA SVS 的高质量 narration 数据可能不足 200 小时，因此必须把 NASA Image and Video Library 作为规模补充来源。第一轮先爬取 metadata、时长、文本质量和版权提示，确认候选视频总时长后再下载。

---

## 2. 最终交付内容

合作者最终需要交付一个完整数据目录：

```text
earth_overhead_video_dataset/
  README.md

  raw/
    videos/
      noaa_earth_from_orbit/
      nasa_svs/
      nasa_image_video_library/
    images/
      noaa_earth_from_orbit/
      nasa_svs/
      nasa_image_video_library/

  processed_720p/
    noaa_earth_from_orbit/
    nasa_svs/
    nasa_image_video_library/

  images/
    original/
      noaa_earth_from_orbit/
      nasa_svs/
      nasa_image_video_library/
    normalized/
      noaa_earth_from_orbit/
      nasa_svs/
      nasa_image_video_library/

  transcripts/
    noaa_earth_from_orbit/
    nasa_svs/
    nasa_image_video_library/

  metadata/
    candidates_all.jsonl
    downloaded_videos.jsonl
    downloaded_images.jsonl
    downloaded_all.jsonl
    rejected_all.jsonl
    manual_review_all.csv
    dataset_statistics.json

  logs/
    crawl.log
    download.log
    ffmpeg.log
    image_process.log
    error.log

  reports/
    download_report.md
    rights_review_report.md
    duration_report.csv
    image_report.csv

  scripts/
    crawl_noaa.py
    crawl_svs.py
    crawl_nasa_library.py
    normalize_to_720p.py
    process_images.py
    validate_dataset.py
```

---

## 3. 内容定义：什么视频可以下载

### 3.1 必须符合的主题

视频必须属于以下至少一类：

```text
Earth from space / satellite view / orbital view
Earth observation / Earth science visualization
land surface / vegetation / forest / desert / mountain / river / lake
Ocean / ocean current / sea surface temperature / sea ice / phytoplankton
Natural disaster / wildfire / smoke / flood / drought / hurricane / typhoon / volcano / volcanic ash / dust storm / severe weather / snowstorm
Climate / cloud / precipitation / aerosol / carbon / air quality / environmental hazard
Nighttime lights / city lights / urban expansion / land cover change
```

### 3.2 优先下载的视频类型

| 类型 | 是否下载 | 说明 |
|---|---:|---|
| 卫星俯视地球 + 官方解说 | 必须下载 | 最符合训练目标。 |
| 地球科学可视化 + 字幕/旁白 | 必须下载 | 如 NASA SVS 的 ocean, climate, wildfire, precipitation 等。 |
| ISS/太空站地球俯视画面 + 页面说明 | 下载 | 可作为视觉数据，文本标签设为 `description_only`。 |
| 气象卫星动画 + transcript | 必须下载 | NOAA Earth from Orbit 的核心。 |
| 主要是人物采访 / 会议 / 火箭发射 / 工程测试 | 不下载 | 与地球俯视分析不匹配。 |
| 月球、火星、深空、太阳系天体为主 | 不下载 | 除非内容直接解释地球环境。 |
| 含第三方版权、licensed music、stock footage 的页面 | 不直接下载 | 保存 metadata，进入人工审核。 |

---

## 4. 新增要求：高质量图片也要下载

除了视频，Agent 还需要下载三个网站中**高质量且有详细官方说明的图片**。这些图片不计入 200 小时视频时长，但必须作为图像-文本训练数据进入 `downloaded_images.jsonl` 和 `downloaded_all.jsonl`。

### 4.1 可以下载的图片类型

| 图片类型 | 是否下载 | 示例内容 |
|---|---:|---|
| 卫星俯视图 | 必须下载 | 飓风、云系、火山灰、烟尘、洪水、冰雪、海冰、浮游植物、夜光城市。 |
| 地球科学可视化图 | 必须下载 | 海表温度、洋流、气溶胶、碳循环、降水、火灾扩散、地表温度。 |
| NASA SVS still frame / preview image | 下载 | 如果图片本身清晰，并且页面 description 很详细。 |
| NOAA GOES-R 相关图像 | 下载 | 如果与 Earth from Orbit 视频或气象卫星事件相关。 |
| NASA Image Library 的 Earth image | 下载 | `media_type=image`，必须有详细 description。 |
| 纯人物照片、会议照片、设备照片 | 不下载 | 除非图片中有地球观测结果或科学图。 |
| 无说明、只有一句标题的图片 | 不下载或人工审核 | 不适合作为高质量图文数据。 |

### 4.2 图片质量要求

下载图片必须满足以下条件之一：

```text
原图宽度 >= 1280 或高度 >= 720
或来源为 NASA/NOAA 官方 scientific visualization / satellite image
或图片虽小但含有重要科学注释、图例、地图或事件标注
```

优先保存原图，不要强制压缩。另存一份 normalized 版本用于训练预览：

```text
original image: 保留原始格式，例如 .jpg / .png / .tif
normalized image: 转为 .jpg 或 .png，最长边不超过 2048 px，保持纵横比
```

### 4.3 图片文本要求

图片必须有比较详细的官方文本。优先级如下：

```text
1. 官方 caption / full description / article text
2. NASA/NOAA 页面中的 explanatory paragraph
3. SVS 页面中的 visualization description
4. NASA Image Library metadata description
5. 只有 title 和 keywords 的图片不进入高质量图片集，放入 manual_review
```

判断标准：

```text
official_description 英文 >= 50 words：直接保留
official_description 英文 20-49 words：保留，但标记 description_quality=medium
official_description 英文 < 20 words：不下载或 manual_review
```

### 4.4 图片说明文字还原规则

图片的 `reconstructed_caption` 只能基于官方 description / caption / article text 生成，不能编造页面没有的信息。

推荐生成方式：

```text
Input: image_title + official_description + keywords + source
Output: 1-3 句自然语言说明，解释图片中的地球现象、观测对象和科学意义。
```

示例：

```text
The satellite image shows a large smoke plume spreading from active wildfires across the region. The official description indicates that the smoke affected air quality and was observed by NOAA/NASA Earth-observing satellites.
```

---

## 5. 数据规模目标与下载配额

最终可用视频要求 **≥ 200 小时**。为了避免筛选、坏链、重复、版权审核和质量过滤造成损失，第一轮候选池建议达到 **260–320 小时原始视频**。

### 5.1 视频配额

| 数据源 | 第一轮候选目标 | 最终可用目标 | 说明 |
|---|---:|---:|---|
| NOAA Earth from Orbit | 全量抓取，预计约 10–25h | 8–20h | 质量最高，有 transcript，但总时长有限。 |
| NASA SVS | 50–150h 候选 | 40–80h | 重点抓 Earth/Ocean/Fire/Climate/ISS 类页面。 |
| NASA Image and Video Library | 180–250h 候选 | 120–170h | 用 API 批量补足 200h 总目标。 |
| **合计** | **260–320h** | **≥200h** | 实际数量以 metadata crawl 后统计为准。 |

### 5.2 图片配额

图片没有总时长要求，但建议第一版至少下载：

| 数据源 | 第一轮候选目标 | 最终可用目标 |
|---|---:|---:|
| NOAA Earth from Orbit / GOES-R related images | 300–800 张 | 200–500 张 |
| NASA SVS images / stills / preview frames | 1,000–3,000 张 | 500–1,500 张 |
| NASA Image and Video Library images | 5,000–20,000 条 metadata，筛后下载 | 2,000–8,000 张 |
| **合计** | **6,300–23,800 条候选** | **2,700–10,000 张高质量图片** |

> 图片数量不是越多越好，重点是“高质量 + 官方详细说明”。低质量、无说明、人物/设备为主的图片不要下载。

---

## 6. 下载格式要求

### 6.1 视频标准格式

所有最终交付视频必须统一为：

```text
format: .mp4
resolution: 1280x720
video codec: H.264 / libx264
audio codec: AAC
frame rate: keep original if possible; otherwise 30 fps
file suffix: _720p.mp4
```

### 6.2 视频文件选择优先级

每个页面可能提供多个版本，Agent 按下面顺序选择：

1. 直接下载 `1280x720` 的 `.mp4`，文件名常见形式：`*_720p.mp4`。
2. 如果没有 720p mp4，下载 1080p mp4 后转码成 720p。
3. 如果只有 `.mov` / `.webm` / `.m4v`，下载后转码成 720p mp4。
4. 避免下载 ProRes、4K、RAW、image sequence，除非没有其他版本。
5. 原始视频链接、原始分辨率、转码记录都必须写入 metadata。

### 6.3 FFmpeg 转码命令

```bash
ffmpeg -y -i input_original.ext \
  -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2" \
  -c:v libx264 -preset medium -crf 20 \
  -c:a aac -b:a 128k \
  -movflags +faststart \
  output_720p.mp4
```

如果原视频没有音频：

```bash
ffmpeg -y -i input_original.ext \
  -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2" \
  -c:v libx264 -preset medium -crf 20 \
  -an \
  -movflags +faststart \
  output_720p.mp4
```

### 6.4 图片保存格式

图片保存两份：

```text
images/original/...       # 原始下载文件，保留原始格式
images/normalized/...     # 训练预览版，jpg/png，最长边 <= 2048 px
```

ImageMagick 示例：

```bash
magick input_original.ext -auto-orient -resize "2048x2048>" output_normalized.jpg
```

如果是科学图、地图、带文字图例的图像，不要过度压缩：

```bash
magick input_original.ext -auto-orient -resize "2048x2048>" -quality 92 output_normalized.jpg
```

---

## 7. 文件命名规则

所有数据必须合理命名，不能保留网页下载时的混乱文件名。命名要求：

```text
小写英文
只使用 a-z, 0-9, 下划线 _ 和连字符 -
不使用空格、中文、特殊符号
长度建议 <= 140 个字符
必须包含来源、媒体类型、官方 ID 或日期、短标题 slug、处理状态
```

### 7.1 source_code

| 来源 | source_code |
|---|---|
| NOAA Earth from Orbit | `noaa_efo` |
| NASA SVS | `nasa_svs` |
| NASA Image and Video Library | `nasa_nil` |

### 7.2 视频命名模板

```text
{source_code}_vid_{official_id_or_date}_{title_slug}_720p.mp4
```

示例：

```text
noaa_efo_vid_20260407_goes19-as-goes-east_720p.mp4
nasa_svs_vid_11003_dynamic-earth_720p.mp4
nasa_svs_vid_12344_world-on-fire_720p.mp4
nasa_nil_vid_ksc-20230101-earth-from-space_720p.mp4
```

原始视频保存在 `raw/videos/`，可以使用：

```text
{source_code}_vid_{official_id_or_date}_{title_slug}_original.{ext}
```

### 7.3 图片命名模板

```text
{source_code}_img_{official_id_or_date}_{title_slug}_{asset_index}_original.{ext}
{source_code}_img_{official_id_or_date}_{title_slug}_{asset_index}_norm.jpg
```

示例：

```text
nasa_svs_img_11003_dynamic-earth_001_original.jpg
nasa_svs_img_11003_dynamic-earth_001_norm.jpg
nasa_nil_img_pia12345_hurricane-over-atlantic_001_original.jpg
nasa_nil_img_pia12345_hurricane-over-atlantic_001_norm.jpg
noaa_efo_img_20260407_goes19-as-goes-east_001_original.png
```

### 7.4 title_slug 生成规则

```python
import re
import unicodedata

def slugify(title: str, max_len: int = 60) -> str:
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    title = title.lower()
    title = re.sub(r"[^a-z0-9]+", "-", title)
    title = re.sub(r"-+", "-", title).strip("-")
    return title[:max_len].strip("-") or "untitled"
```

### 7.5 唯一 ID 生成规则

每条媒体数据必须有稳定的 `media_id`。

视频：

```text
video_id = {SOURCE_CODE_UPPER}_VID_{official_id_or_date}_{short_hash}
```

图片：

```text
image_id = {SOURCE_CODE_UPPER}_IMG_{official_id_or_date}_{asset_index}_{short_hash}
```

`short_hash` 使用 `source_url + asset_url` 的 SHA1 前 8 位，避免重复和改名后丢失对应关系。

---

## 8. JSONL 描述文件要求

所有已下载数据都要写入 JSONL。每行是一条媒体记录，视频和图片都进入 `downloaded_all.jsonl`，同时分别写入 `downloaded_videos.jsonl` 和 `downloaded_images.jsonl`。

### 8.1 视频 JSONL 必须字段

视频记录必须包含用户要求的四个核心字段：

```text
video_id
video_title
official_description
reconstructed_narration
```

完整视频 schema：

```json
{
  "media_id": "NOAA_EFO_VID_20260407_a1b2c3d4",
  "media_type": "video",
  "video_id": "NOAA_EFO_VID_20260407_a1b2c3d4",
  "video_title": "Earth from Orbit: One Year of GOES-19 as GOES East",
  "source": "NOAA Earth from Orbit",
  "source_code": "noaa_efo",
  "source_url": "https://...",
  "official_id": "20260407",
  "publication_date": "2026-04-07",
  "official_description": "Official page description or article text copied from the source page.",
  "official_transcript": "Official transcript text, if available.",
  "official_caption_text": "Official SRT/VTT converted to plain text, if available.",
  "reconstructed_narration": "Clean narration text reconstructed from official transcript, captions, ASR, and official description.",
  "narration_source": "official_transcript | official_caption | official_description_rewritten | asr_generated | mixed_official_sources",
  "narration_confidence": "high | medium | low",
  "topics": ["satellite", "weather", "hurricane", "wildfire"],
  "view_type": "satellite_overhead",
  "asset_original_url": "https://...original.mp4",
  "asset_downloaded_path": "raw/videos/noaa_earth_from_orbit/noaa_efo_vid_20260407_goes19-as-goes-east_original.mp4",
  "processed_720p_path": "processed_720p/noaa_earth_from_orbit/noaa_efo_vid_20260407_goes19-as-goes-east_720p.mp4",
  "transcript_url": "https://...txt",
  "transcript_path": "transcripts/noaa_earth_from_orbit/noaa_efo_vid_20260407_goes19-as-goes-east_transcript.txt",
  "caption_status": "official_transcript",
  "duration_sec": 155.2,
  "resolution_original": "1920x1080",
  "resolution_processed": "1280x720",
  "fps": 29.97,
  "audio_present": true,
  "credit": "NOAA/NASA/CIRA",
  "rights_notice": "Official NASA/NOAA media; no page-specific restriction found.",
  "manual_review_required": false,
  "download_score": 10,
  "download_date": "YYYY-MM-DD",
  "sha256_original": "...",
  "sha256_720p": "..."
}
```

### 8.2 图片 JSONL 必须字段

图片记录必须包含：

```text
image_id
image_title
official_description
reconstructed_caption
```

完整图片 schema：

```json
{
  "media_id": "NASA_SVS_IMG_11003_001_a1b2c3d4",
  "media_type": "image",
  "image_id": "NASA_SVS_IMG_11003_001_a1b2c3d4",
  "image_title": "Dynamic Earth",
  "source": "NASA Scientific Visualization Studio",
  "source_code": "nasa_svs",
  "source_url": "https://svs.gsfc.nasa.gov/11003/",
  "official_id": "11003",
  "asset_index": 1,
  "publication_date": "YYYY-MM-DD",
  "official_description": "Official page description, caption, or explanatory article text.",
  "reconstructed_caption": "A clean 1-3 sentence caption reconstructed only from official text.",
  "caption_source": "official_caption | official_description_rewritten | page_article_rewritten",
  "caption_confidence": "high | medium | low",
  "description_quality": "high | medium | low",
  "topics": ["ocean", "climate", "earth science visualization"],
  "view_type": "scientific_visualization",
  "asset_original_url": "https://...image.jpg",
  "asset_downloaded_path": "images/original/nasa_svs/nasa_svs_img_11003_dynamic-earth_001_original.jpg",
  "normalized_image_path": "images/normalized/nasa_svs/nasa_svs_img_11003_dynamic-earth_001_norm.jpg",
  "image_width": 1920,
  "image_height": 1080,
  "format_original": "jpg",
  "credit": "NASA/Goddard Space Flight Center Scientific Visualization Studio",
  "rights_notice": "NASA SVS official media; no page-specific restriction found.",
  "manual_review_required": false,
  "download_score": 9,
  "download_date": "YYYY-MM-DD",
  "sha256_original": "...",
  "sha256_normalized": "..."
}
```

### 8.3 reconstructed_narration 生成规则

`reconstructed_narration` 是“还原出视频的解说文字”。它不是随意生成的 caption，必须根据官方材料生成。

优先级：

```text
1. 如果有 official transcript：清洗 transcript，去掉音乐提示、网页噪声、重复空格，作为 reconstructed_narration。
2. 如果有 official SRT/VTT caption：合并字幕文本，去掉时间戳，作为 reconstructed_narration。
3. 如果只有官方 description / article：将 official_description 改写成自然旁白风格，标记 narration_source=official_description_rewritten。
4. 如果有音频但无官方字幕：可用 ASR 生成，但必须标记 narration_source=asr_generated，并保留 asr_model。
5. 如果没有任何官方说明或音频：不要编造 narration，标记 manual_review_required=true。
```

清洗规则：

```text
去掉 [Music], [Narrator], >>, 时间戳、HTML tag、重复换行
保留科学名词、地名、日期、卫星名称、事件名称
不要加入页面中没有的新结论
不要把关键词列表扩写成具体事件
```

推荐 LLM 改写提示词：

```text
Rewrite the official description into a concise documentary-style narration for model training.
Use only the information provided in the official text.
Do not add new facts, locations, dates, causes, impacts, or claims.
Keep scientific terms and event names unchanged.
Return 2-5 complete sentences.
```

---

## 9. 数据源 1：NOAA Earth from Orbit 下载方案

### 9.1 入口

```text
https://goes-r.noaa.gov/multimedia/videos/earthfromOrbit.html
```

该页面包含大量 `Earth from Orbit` 系列视频，通常每个条目有：

```text
Title
short article / summary
Download Video
Transcript
Credit
可能包含相关图片或页面 preview image
```

### 9.2 抓取规则

Agent 需要从页面中提取：

```text
title
source_page_url
article_text
Download Video link
Transcript link
image links / preview image / article image
credit
publication date, if available
```

只下载主题相关的视频和图片。优先关键词：

```text
hurricane
wildfire
smoke
fire
volcano
volcanic eruption
flood
atmospheric river
severe weather
snowstorm
ice
snow
cloud
lightning
dust storm
drought
phytoplankton
ocean
Earth Day
satellite
weather
climate
air quality
```

### 9.3 排除规则

不要下载以下内容：

```text
satellite launch only
GOES-T/GOES-R mission transport only
engineering test
solar flare only, unless it includes Earth/aurora/environmental interpretation
talking-head dominant video
```

### 9.4 下载逻辑

伪代码：

```python
from bs4 import BeautifulSoup
import requests

page = requests.get(NOAA_EARTH_FROM_ORBIT_URL).text
soup = BeautifulSoup(page, "html.parser")

# 找所有含 Download Video 和 Transcript 的 anchor
# 对每个视频条目，向上/向前解析 title、summary、credit、date
# 抽取 article image / preview image / image asset
# 过滤关键词
# 下载 video link、transcript link、image links
# 生成 video jsonl 和 image jsonl
```

输出：

```text
raw/videos/noaa_earth_from_orbit/
processed_720p/noaa_earth_from_orbit/
images/original/noaa_earth_from_orbit/
images/normalized/noaa_earth_from_orbit/
transcripts/noaa_earth_from_orbit/
metadata/downloaded_videos.jsonl
metadata/downloaded_images.jsonl
```

---

## 10. 数据源 2：NASA Scientific Visualization Studio / SVS 下载方案

### 10.1 入口

```text
https://svs.gsfc.nasa.gov/
```

推荐从以下关键词搜索页开始：

```text
https://svs.gsfc.nasa.gov/search/?keywords=Earth
https://svs.gsfc.nasa.gov/search/?keywords=Ocean
https://svs.gsfc.nasa.gov/search/?keywords=Wildfire
https://svs.gsfc.nasa.gov/search/?keywords=Hurricane
https://svs.gsfc.nasa.gov/search/?keywords=Climate
https://svs.gsfc.nasa.gov/search/?keywords=Smoke
https://svs.gsfc.nasa.gov/search/?keywords=Aerosol
https://svs.gsfc.nasa.gov/search/?keywords=Precipitation
https://svs.gsfc.nasa.gov/search/?keywords=Sea%20Ice
https://svs.gsfc.nasa.gov/search/?keywords=ISS%20Earth
https://svs.gsfc.nasa.gov/search/?keywords=Night%20Lights
https://svs.gsfc.nasa.gov/search/?keywords=Carbon
```

### 10.2 首批人工种子页面

Agent 可以先从这些类型开始，再向相关页面扩展：

```text
HD Earth Views from Space
Ultra-High-Definition Video from the International Space Station
Dynamic Earth
The Ocean: a driving force for Weather and Climate
World On Fire
Daily Visualizations of the Largest Wildfires in the United States
Global Transport of Smoke from Australian Bushfires
Perpetual Ocean
Ocean in Motion
Rotating Earth at Night
```

### 10.3 页面提取字段

每个 SVS 页面通常需要提取：

```text
title
SVS ID
release date
description
credits
keywords
related datasets
movie download links
image download links / still frames / preview images
resolution / file size / format
captions: .srt / .vtt / transcript, if available
page rights / notes
```

### 10.4 视频选择规则

在 `Movies` / `Download` 区域中优先选择：

```text
1. 1280x720 .mp4
2. 1280x720 .mov, then transcode
3. 1920x1080 .mp4, then downscale to 720p
4. 960x540 .mp4 only if no better version exists, then mark low_res_review
5. Avoid ProRes / 4K / EXR / image sequence unless no other version exists
```

### 10.5 图片选择规则

在 SVS 页面中，优先下载：

```text
main preview image
high-resolution still image
visualization frame with scientific meaning
map / chart / satellite visualization with detailed page description
```

不下载：

```text
logo
small thumbnail only
social media icon
人物照片
没有说明的装饰图
```

### 10.6 NASA SVS 权利检查

SVS 大多数内容可下载和使用，但 Agent 仍需要检查页面是否出现：

```text
copyright
third-party
licensed music
stock footage
courtesy of
Getty
BBC
National Geographic
all rights reserved
```

出现以上词时，不直接进入训练集，放入：

```text
metadata/manual_review_all.csv
```

---

## 11. 数据源 3：NASA Image and Video Library 下载方案

### 11.1 API 入口

```text
Search:
https://images-api.nasa.gov/search

Asset manifest:
https://images-api.nasa.gov/asset/{nasa_id}

Metadata:
https://images-api.nasa.gov/metadata/{nasa_id}

Captions:
https://images-api.nasa.gov/captions/{nasa_id}
```

### 11.2 API 查询模板：视频

```bash
curl "https://images-api.nasa.gov/search?q=earth%20science&media_type=video&page=1"
```

Python 示例：

```python
import requests

video_queries = [
    "earth from space",
    "earth science",
    "earth observation",
    "satellite earth",
    "ISS earth",
    "climate",
    "ocean",
    "hurricane",
    "wildfire",
    "fire smoke",
    "flood",
    "volcano",
    "sea ice",
    "glacier",
    "clouds",
    "precipitation",
    "aerosol",
    "night lights",
    "land cover",
]

for q in video_queries:
    for page in range(1, 101):
        r = requests.get(
            "https://images-api.nasa.gov/search",
            params={"q": q, "media_type": "video", "page": page},
            timeout=30,
        )
        data = r.json()
        items = data.get("collection", {}).get("items", [])
        if not items:
            break
        # extract nasa_id, title, description, keywords, date_created
```

### 11.3 API 查询模板：图片

图片也必须下载，使用 `media_type=image`。

```bash
curl "https://images-api.nasa.gov/search?q=earth%20observation&media_type=image&page=1"
```

Python 示例：

```python
image_queries = [
    "earth observation satellite image",
    "earth from space",
    "hurricane satellite image",
    "wildfire smoke satellite",
    "volcano ash satellite",
    "flood satellite image",
    "ocean color phytoplankton",
    "sea ice satellite",
    "glacier satellite",
    "night lights earth",
    "land cover earth",
    "aerosol earth",
    "clouds earth satellite",
]

for q in image_queries:
    for page in range(1, 101):
        r = requests.get(
            "https://images-api.nasa.gov/search",
            params={"q": q, "media_type": "image", "page": page},
            timeout=30,
        )
        data = r.json()
        items = data.get("collection", {}).get("items", [])
        if not items:
            break
        # extract nasa_id, title, description, keywords, date_created, links
```

### 11.4 视频下载流程

对每个 `nasa_id`：

```python
asset_manifest = GET https://images-api.nasa.gov/asset/{nasa_id}
metadata_link = GET https://images-api.nasa.gov/metadata/{nasa_id}
captions_link = GET https://images-api.nasa.gov/captions/{nasa_id}
```

然后：

1. 从 asset manifest 里找 `.mp4` / `.mov` / `.m4v` / `.webm`。
2. 优先选择 720p mp4；没有则选择 1080p mp4 转码。
3. 下载 captions；没有 captions 时，保存 description 并标记 `caption_status=missing_caption`。
4. 保存 metadata JSONL。

### 11.5 图片下载流程

对每个 `nasa_id`：

1. 从 asset manifest 或 item links 中找到最大分辨率图片。
2. 保存原图到 `images/original/nasa_image_video_library/`。
3. 生成 normalized 版本到 `images/normalized/nasa_image_video_library/`。
4. 保存官方 description、keywords、credit 和 source URL。
5. 基于官方 description 生成 `reconstructed_caption`。

### 11.6 NASA Library 筛选规则

API 搜索结果会混入很多不相关内容，必须打分筛选。

保留条件：

```text
media_type == video 或 image
contains Earth-related keywords
has downloadable asset
visual topic likely overhead/satellite/science visualization
has captions or long official description
```

排除条件：

```text
Mars / Moon / asteroid / galaxy / telescope / launch / engineering / press conference / interview
human-spaceflight-only without Earth view
short social media clip without scientific analysis
video/image dominated by people speaking indoors or equipment
```

---

## 12. 候选媒体评分公式

每个候选视频需要计算 `download_score`：

```text
video_score = 3 * overhead_or_satellite_view
            + 3 * has_transcript_or_caption
            + 2 * earth_science_relevance
            + 2 * natural_process_or_disaster
            + 1 * has_720p_or_1080p_asset
            + 1 * long_description_available
            - 3 * talking_head_dominant
            - 4 * non_earth_topic
            - 5 * third_party_rights_warning
```

每个候选图片需要计算 `download_score`：

```text
image_score = 3 * satellite_or_overhead_or_visualization
            + 3 * detailed_official_description
            + 2 * earth_science_relevance
            + 2 * natural_process_or_disaster
            + 1 * high_resolution_image
            - 3 * people_or_equipment_dominant
            - 4 * non_earth_topic
            - 5 * third_party_rights_warning
```

下载决策：

```text
score >= 7: download
score 4-6: save metadata only; manual review
score < 4: reject
```

---

## 13. 质量控制

### 13.1 视频质量检查

每个处理后的 720p 视频必须通过：

```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,duration,r_frame_rate \
  -of json processed_720p/xxx_720p.mp4
```

检查项：

```text
height == 720
width == 1280
container == mp4
video codec == h264
file is playable
not zero duration
duration >= 10 sec
```

### 13.2 图片质量检查

每个图片必须检查：

```text
image file is readable
width >= 1280 or height >= 720, unless scientific chart/map exception
not blank / not logo / not thumbnail only
official_description exists
description_quality != low
```

Python 检查示例：

```python
from PIL import Image

img = Image.open(path)
w, h = img.size
assert w > 0 and h > 0
```

### 13.3 文本质量检查

文本按优先级分类：

| caption_status | 含义 | 是否优先训练 |
|---|---|---:|
| `official_transcript` | 官方 transcript 文本 | 最高 |
| `official_caption` | 官方 SRT/VTT 字幕 | 最高 |
| `official_description` | 官方页面说明，无字幕 | 中 |
| `asr_generated` | 后续 ASR 生成 | 中，需要抽查 |
| `weak_text` | 只有标题/短描述 | 低，训练时降权 |
| `missing_text` | 无可用文本 | 不进入 video-narration 训练，只能作为无监督视频数据 |

图片文本质量：

| description_quality | 含义 | 是否下载 |
|---|---|---:|
| `high` | 官方说明详细，可直接生成 caption | 是 |
| `medium` | 官方说明中等，需要人工抽查 | 是，但降权 |
| `low` | 只有标题或极短说明 | 不下载或人工审核 |

### 13.4 重复检查

使用以下方式去重：

```text
source_url exact match
asset_original_url exact match
sha256 exact match
duration + title fuzzy match for videos
image perceptual hash / title fuzzy match for images
```

---

## 14. 训练前切分建议

原始视频归档后，再生成训练 clip。不要只保留 clip，必须保留原始下载记录。

推荐切分：

```text
clip length: 8–16 sec
overlap: 2 sec
minimum clip length: 6 sec
maximum clip length: 20 sec
```

文本对齐规则：

1. 有 SRT/VTT：按字幕时间戳切分。
2. 有 transcript 但无时间戳：按句子长度和视频时长平均对齐，标记 `alignment=estimated`。
3. 只有页面说明：整段说明作为 video-level caption，clip-level caption 后续生成。
4. 没有音频：不做 ASR，只用页面说明。

训练样本格式：

```json
{
  "clip_id": "NOAA_EFO_20260407_a1b2c3d4_0001",
  "parent_video_id": "NOAA_EFO_VID_20260407_a1b2c3d4",
  "video_clip_path": "clips/noaa_efo_vid_20260407_goes19-as-goes-east_0001.mp4",
  "instruction": "Describe the Earth observation process shown in the video.",
  "answer": "The satellite imagery shows weather and environmental hazards across the Western Hemisphere, including storms, wildfire smoke, and dust movement.",
  "source_text": "official transcript segment or description",
  "topics": ["satellite", "weather", "hazards"],
  "view_type": "satellite_overhead",
  "caption_status": "official_transcript",
  "alignment": "timestamp_exact"
}
```

---

## 15. Agent 总体执行流程

```text
Step 0. 初始化目录、日志、数据库。
Step 1. Crawl 三个来源，先只保存 candidate metadata，不急着下载视频和图片。
Step 2. 抽取每个候选的 title、description、keywords、credits、rights notice、asset links、caption/transcript links。
Step 3. 判断 media_type=video/image，分别计算 video_score 或 image_score。
Step 4. 生成 candidates_all.jsonl 和 first_duration_estimate.csv。
Step 5. 人工快速检查 score 4–6 的样本和 rights warning 样本。
Step 6. 下载 score >= 7 的视频、字幕、metadata、图片和图片说明。
Step 7. 将所有视频统一转码为 720p.mp4。
Step 8. 将图片保存为 original + normalized 两份。
Step 9. 使用 ffprobe 校验视频分辨率、时长、codec、音频；使用 PIL/ImageMagick 校验图片尺寸和可读性。
Step 10. 为视频生成 reconstructed_narration；为图片生成 reconstructed_caption。
Step 11. 写入 downloaded_videos.jsonl、downloaded_images.jsonl 和 downloaded_all.jsonl。
Step 12. 统计总视频时长。如果可用视频时长 < 200h，扩大 NASA Library 关键词后重复 Step 1–11。
Step 13. 生成 download_report.md、image_report.csv、dataset_statistics.json、manual_review_all.csv。
Step 14. 可选：切成 8–16 秒 clips，用于 VLM / video world model 训练。
```

---

## 16. 交付文件

合作者最终需要交付：

```text
1. processed_720p/                       # 所有 720p mp4 视频
2. images/original/                      # 原始高质量图片
3. images/normalized/                    # 归一化后的训练预览图片
4. transcripts/                          # 官方 transcript / captions / ASR 文本
5. metadata/downloaded_videos.jsonl       # 每个视频一条完整 metadata
6. metadata/downloaded_images.jsonl       # 每张图片一条完整 metadata
7. metadata/downloaded_all.jsonl          # 视频+图片统一索引
8. metadata/rejected_all.jsonl            # 被拒绝样本及原因
9. metadata/manual_review_all.csv         # 需要人工复核的样本
10. reports/duration_report.csv           # 每个视频时长、来源、主题
11. reports/image_report.csv              # 每张图片尺寸、来源、主题、文本质量
12. reports/download_report.md            # 下载数量、总时长、失败链接、版权警告
13. reports/rights_review_report.md       # 授权/版权检查结果
14. scripts/                              # 爬取、下载、转码、校验脚本
```

### 16.1 download_report.md 必须包含

```text
Total downloaded videos
Total usable videos
Total usable video duration hours
Duration by source
Duration by topic
Transcript coverage percentage
Number of videos with official transcript/caption
Number of videos with description only
Number of videos needing manual rights review
Number of failed downloads
Number of duplicate/removed videos
Total downloaded images
Total usable images
Images by source
Images by topic
Images with high/medium/low description quality
```

---

## 17. 验收标准

数据集验收时必须满足：

```text
1. processed_720p 中视频总时长 >= 200 小时，以 ffprobe 统计为准。
2. 所有视频均为 .mp4，height=720，width=1280，H.264 编码。
3. downloaded_videos.jsonl 中每条视频必须包含 video_id、video_title、official_description、reconstructed_narration。
4. downloaded_images.jsonl 中每张图片必须包含 image_id、image_title、official_description、reconstructed_caption。
5. downloaded_all.jsonl 中视频和图片都必须有 media_id、media_type、source_url、asset_original_url、credit、rights_notice、download_date。
6. 不得包含商业纪录片、普通 YouTube 下载内容、BBC、NatGeo、Discovery、Netflix 等素材。
7. rights warning 样本不得直接进入训练集，必须放入 manual_review_all.csv。
8. 图片必须是高质量地球观测/地球科学相关图片，不能主要是人物、设备、logo 或会议照片。
9. reconstructed_narration 和 reconstructed_caption 必须基于官方文本，不得编造官方未提供的信息。
```

---

## 18. 参考官方说明

- NOAA Earth from Orbit: https://goes-r.noaa.gov/multimedia/videos/earthfromOrbit.html
- NOAA Image/Video Usage Info: https://www.omao.noaa.gov/image-licensing-usage-info
- NASA SVS: https://svs.gsfc.nasa.gov/
- NASA SVS Help / Usage: https://svs.gsfc.nasa.gov/help/
- NASA Image and Video Library: https://images.nasa.gov/
- NASA Image and Video Library API portal: https://api.nasa.gov/
- NASA Images and Media Guidelines: https://www.nasa.gov/nasa-brand-center/images-and-media/

---

## 19. 重要注意事项

1. 不要用 YouTube 下载器抓普通 YouTube 纪录片。
2. 不要下载 BBC / NatGeo / Discovery / Netflix / 商业纪录片作为训练数据。
3. 不要绕过登录、付费墙、访问控制或 robots 限制。
4. 页面出现第三方版权、licensed music、stock footage 等提示时，必须人工复核。
5. 不要默认 NASA/NOAA logo 可以用于宣传；训练数据可以保留 credit，但论文或演示中不能暗示 NASA/NOAA endorsement。
6. 200 小时目标必须以 ffprobe 统计为准，不要按网页数量估算。
7. 图片不计入 200 小时视频时长，但必须进入统一 metadata。
8. 下载完成后必须保留 source URL、asset URL、credit、rights notice 和 download date。
9. 文件命名必须稳定、可读、可去重，不能只使用网页原始文件名。
10. 所有自动生成或改写的 narration/caption 必须标注来源和置信度。

---

## 20. 建议版本

```text
v0.1 metadata crawl only
v0.2 50h pilot 720p videos + 500 high-quality images
v0.3 200h full 720p videos + 3,000+ high-quality images
v1.0 reviewed + segmented + training-ready clips/images
```
