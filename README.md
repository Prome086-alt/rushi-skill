# 入诗 · Rushi

把古诗词和朗诵转成水墨短片的逐句分镜与 AI 视频提示词。让名词成为场景，让动词成为运镜，让朗诵决定节奏。

比如《鹿柴》里的“但闻人语响”，先让人声从远处传来，镜头循声转向空谷，停住，等回声散去。

## 在 Codex 中使用

把仓库克隆到个人技能目录。

```sh
git clone https://github.com/luocenter306-alt/rushi-skill.git "$HOME/.agents/skills/rushi"
```

新开一个对话，试试下面这句话。

> 用 $rushi 把王维的《鹿柴》做成 20 秒竖屏水墨分镜，标出每句的运镜和书法落点。

附上朗诵录音后，可以按实际停顿和重音安排镜头。需要成片时，渲染依赖本机可用工具。

[毛泽东诗词运镜示例](references/mao.md) · [转场案例](references/shots.md) · [逐字校时与字幕草稿](references/render.md)
