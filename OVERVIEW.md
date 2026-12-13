# music-plan — 项目终极总览与 Code Graph

> **维护铁律**：本文件永远反映 `music-plan` 当前真实架构与模块依赖。任何需求分析（`REQUIREMENTS.md`）与代码改动前**必先通读本文件**；每次改动交付后**必同步更新本文件与 Code Graph**，防止上下文漂移。

---

## 1. 项目定位

面向 Zoe 合唱排练（`12-26` 专场演出曲目）与视唱练耳进阶（15 调音阶、全拍号节奏、考场盲认、以及规划接入的《法国视唱》1A–2B+ 分级闯关）的本地/静态 Web 练唱工作台。

---

## 2. 目录与核心模块清单

- **前端主入口**：
  - `index.html`：单页交互核心（当前耦合了演出曲目、视唱训练、15 调音阶卡、全拍号节奏谱、触屏打拍 `#btnTapPad`、Web Audio 合成与麦克风音准识别 `startMic`；待按 `REQUIREMENTS.md` 重构解耦）。
  - `abcjs-basic-min.js`：五线谱前端渲染库。
  - `mp/studio.html`：练习工作台静态副本，与 `index.html` 字节一致。
- **乐谱与伴奏资产**：
  - `viva_la_musica_soprano.musicxml` / `viva_accompaniment.json` / `viva_percussion.json`：《Viva la Musica》女高音声部与伴奏/打击乐数据。
  - `how_far_ill_go_soprano.musicxml` / `hfig_accompaniment.json`：《How Far I'll Go》女高音声部与伴奏数据。
  - `wo_he_wo_de_zu_guo_soprano.musicxml` / `whwdzg_accompaniment.json`：《我和我的祖国》女高音声部（43 小节 · 降 E 大调 · 6/8 与 9/8 交替 · 含 1./2. 房子反复）与伴奏数据。
  - `dreamer_of_dreams_soprano.musicxml` / `dreamer_accompaniment.json`：《Dreamer of Dreams》（Patti Drennan）女高音声部（101 小节 · G 大调 · 2/2 拍 · 含四分三连音与 D2 临时降E大调色彩）与钢琴伴奏数据，另附三轨离线练唱音频包 `audio_pack/dreamer_of_dreams_pack.zip`。
  - `scores/`：存放曲谱源文件。
  - `audio_pack/` / `zoe_daily_audio_pack.zip`：离线练唱音频包。
- **后端校验与 CLI 工具（`mp/`）**：
  - `mp/__init__.py` / `mp/__main__.py`：模块入口。
  - `mp/score_gate.py`：零错音与 MusicXML / 调号 / 拍号确定性校验门禁。
- **自动化测试（`tests/`）**：
  - `tests/test_scale_theory.py`：15 调音阶与调号理论单测。
  - `tests/test_score_gate.py`：乐谱校验门禁单测。
  - `tests/test_mobile_tap.mjs`：独立无头 Chromium 回归；覆盖悬浮打拍、手动优先、停止、末谱避让和桌面空格。
- **需求与验收文档**：
  - `REQUIREMENTS.md`：当前迭代需求文档（PRD v2.0，已批准；本步仅实施现有合唱/随机视唱共用播放器的移动端打拍修复）。
  - `TEST_CASES.md`：32 条端到端测试用例集（含移动端 `390x844` 视口与异常边界）。

---

## 3. Code Graph（模块与数据流依赖图）

```mermaid
flowchart TD
    subgraph Assets["乐谱与伴奏资产"]
        VXML["viva_la_musica_soprano.musicxml"]
        HXML["how_far_ill_go_soprano.musicxml"]
        VJSON["viva_accompaniment.json / viva_percussion.json"]
        HJSON["hfig_accompaniment.json"]
        ABCJS["abcjs-basic-min.js"]
    end

    subgraph Backend["Python 校验门禁 (mp/)"]
        MAIN["mp/__main__.py"] --> GATE["mp/score_gate.py"]
        GATE --> VXML
        GATE --> HXML
        TESTS["tests/test_scale_theory.py
tests/test_score_gate.py"] --> GATE
    end

    subgraph Frontend["Web 练唱工作台 (index.html)"]
        UI["Tab 导航 (#tabChoir / #tabRhythm / Scales)"]
        STICKY["桌面吸顶 / 手机底部 #playbackDock + #btnTapPad"]
        FOLLOW["高亮跟随：避让控制坞 / 手动滚动优先 4 秒"]
        PARSER["parseMusicXmlText()"]
        RENDER["abcjs 五线谱渲染 + highlightFlatNote()"]
        AUDIO["Web Audio 节拍器/伴奏 + startMic()"]

        UI --> PARSER
        PARSER --> VXML
        PARSER --> HXML
        PARSER --> RENDER
        ABCJS --> RENDER
        STICKY --> AUDIO
        AUDIO --> RENDER
        RENDER --> FOLLOW
        STICKY --> FOLLOW
    end
    GATE --> A5PACK["scratch/solfege-1a-01/score.musicxml：第 11 条（本地练习素材，未接入 UI）"]
    A5PACK -. 验收时导入 .-> PARSER
```

---

## 4. 当前进度与剩余约束

1. **移动端打拍（2026-12-07）**：合唱/随机视唱的共用播放器在 `<=720px` 时将播放、节拍灯、跟随状态和 Step 2 的 56px 打拍按钮固定在底部；手动触屏滚动/滚轮优先 4 秒，可提前恢复或显式关闭跟随。末谱避让按控制坞实际高度计算，并修正 ABCJS 在窄列下多留的空白；桌面仍为顶部吸附。独立节奏题视图和未来的法国视唱/打卡未在本步重构。
2. **信息架构耦合**：演出曲目与视唱/盲认混在同一 Tab，且前端 `fifthsMap` 暂仅覆盖 `-3..4`（未对齐 15 调）。
3. **1A-01 本地离线包（2026-12-07）**：以卷 1A 印刷第 5 页正式首条（第 11 条 Moderato，H. L.）为本地首课。Audiveris 识别、原谱切片比对、`mp verify`（16 × 4 拍）和现有导入器回读均通过；已生成旋律 100 BPM、慢练 70 BPM 及明确标注为非原版的自编伴奏 100 BPM，三轨均已解码验证。成果与验收见 [本地练习包](scratch/solfege-1a-01.zip) / [说明](scratch/solfege-1a-01/README.md)。MuseScore CLI 转换超时，未做人工试听或真机检查；素材未接入闯关入口、不发布。
