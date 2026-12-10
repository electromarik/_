# 3D-ассистент: Claude + Meshy

Консольный ИИ-ассистент. Claude (claude-opus-5-5) ведёт диалог, составляет промпты и сам вызывает Meshy API:

| Инструмент | Что делает |
|---|---|
| `text_to_3d` | черновая модель по описанию |
| `refine_model` | наложить текстуры (PBR) на черновик |
| `image_to_3d` | модель по картинке |
| `download_model` | скачать glb/fbx/obj/usdz в `models/` |

## Запуск

```bash
pip install -r requirements.txt
cp .env.example .env   # впишите ANTHROPIC_API_KEY и MESHY_API_KEY
python agent.py
```

Вместо `ANTHROPIC_API_KEY` можно выполнить `ant auth login`.
Ключи хранятся только в `.env` (он в `.gitignore`), никогда не коммитьте их.

Пример: «Сделай низкополигонального дракончика для игры, потом добавь текстуры и скачай glb».
