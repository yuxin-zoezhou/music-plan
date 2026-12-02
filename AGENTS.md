# AGENTS.md — Music Plan (`music-plan`)

1. **Ponytail Mode**: Smallest complete code that works. Zero frontend build step (stdlib Python + single-file SVG/WebAudio HTML).
2. **五线谱零错音死红线（Zero-Error Score Gate）**：
   - 严禁让纯多模态大模型直接看五线谱像素猜音高入库（线间幻觉率高，会练坏肌肉记忆）。
   - 任何外部五线谱（PDF/图片经 `Audiveris` + `MuseScore 4` 转出的 `MusicXML`）必须先过 `python -m mp verify <file.musicxml>` 逐小节拍数守恒校验（`measure_beats == expected_beats`）与原谱听觉/切片核对；存在未闭合小节一律硬拦截（`BLOCKED`），禁止进入五步跟练。
3. **双核训练法**：
   - **视觉首调反射（Movable-Do Staff Geometry）**：调号秒定 `do` 线/间 + `do-mi-sol (1-3-5)` 同线/同间奇偶靶心轨，先图形反射再脱辅助轮。
   - **五步拆解学歌**：`① 定拍律动 → ② 纯节奏跟敲 → ③ 按拍读词 → ④ 首调视唱 → ⑤ 填词合成`。
