# Wan 2.2 I2V 标准 Prompt 模板

> 权威模板 JSON: `templates/wan22-4step-i2v-template.json`  
> frame_rate 已修正为 16，shift=5.0/4.99

## 正向 Prompt 模板

### 走路（不说话）
```
Pixar-style 3D animation. Wide shot, [角色描述] standing at [位置] in the distance,
then walking forward toward the camera. Steady confident stride, arms swinging gently,
normal walking pace, posture upright, walking in a straight line.
Mouth firmly closed, lips sealed, not speaking, silent, no facial movement at all.
Only walking motion. No limp, no stagger. Warm morning sunlight. Fixed camera.
```

### 站立说话
```
Pixar-style 3D animation. Medium shot, [角色描述] facing the camera,
warm gentle smile, talking to someone off-camera. Mouth moving naturally while speaking,
gentle lip sync. Standing still in foreground, slight natural head movements while speaking,
blinking occasionally. [背景描述]. Warm morning sunlight. Fixed camera.
```

### 背对走远
```
Pixar-style 3D animation. Wide shot, [角色描述] seen from behind,
turning and walking away from camera toward [目标] in the distance.
Natural walking pace, arms swinging. Mouth closed. Warm morning sunlight. Fixed camera.
```

## 负向 Prompt 模板

### 基础（所有镜头共用）
```
blurry, distorted, low quality, bad anatomy, ugly, deformed, extra limbs,
jittery, body swaying, rocking, leaning, slouching, shaking,
text, watermark, woman, female, swimsuit, motionless, still
```

### 走路镜头追加（关嘴）
```
talking, speaking, mouth moving, mouth open, lips moving, lip sync,
lip movement, facial animation, jaw moving, articulation, chatting,
words, singing
```

### 对话镜头（不加嘴部禁用词！）
保留基础负向即可，不要加 talking/speaking/mouth 等词。

## 关键规则

1. **正向管视觉，负向管行为** — 想让角色不做某事，负向比正向有效得多
2. **走路 ≠ 说话** — 走路镜头负向必须加全部嘴部禁用词，对话镜头不能加
3. **不要 ChatGPT 增强** — Wan I2V 源图决定 80%+，GPT 加的视觉细节没用
4. **帧率必改 16** — 模板原值 72.33 是编辑器残留
