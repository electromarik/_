"""ИИ-ассистент для 3D: Claude ведёт диалог и вызывает Meshy для генерации моделей.

Запуск:  python agent.py
"""
import json
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import meshy

load_dotenv()

MODEL = "claude-opus-5-5"
MODELS_DIR = Path("models")

SYSTEM = """Ты — 3D-ассистент. Помогаешь пользователю придумывать и создавать 3D-модели через сервис Meshy.
Отвечай на языке пользователя.
Процесс:
1. Уточни идею, если она размыта, затем составь подробный англоязычный промпт для Meshy
   (объект, форма, материалы, стиль; до 600 символов).
2. Вызови text_to_3d (быстрый черновик без текстур). Покажи ссылку на превью.
3. Если пользователь доволен — вызови refine_model, чтобы добавить текстуры.
4. Для генерации по картинке используй image_to_3d.
5. Готовые модели сохраняй через download_model, если пользователь просит файл.
Генерация занимает минуты и тратит кредиты Meshy — не запускай её без явной просьбы пользователя."""

TOOLS = [
    {
        "name": "text_to_3d",
        "description": "Создать черновую 3D-модель (preview, без текстур) по текстовому описанию. Ждёт завершения и возвращает task_id, ссылки на модель и превью.",
        "input_schema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Описание объекта на английском, до 600 символов."},
                "art_style": {"type": "string", "enum": ["realistic", "sculpture"]},
                "negative_prompt": {"type": "string", "description": "Чего избегать."},
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "refine_model",
        "description": "Наложить текстуры на готовый черновик text_to_3d. Ждёт завершения и возвращает ссылки на текстурированную модель.",
        "input_schema": {
            "type": "object",
            "properties": {
                "preview_task_id": {"type": "string", "description": "task_id черновика из text_to_3d."},
                "texture_prompt": {"type": "string", "description": "Необязательное описание текстур на английском."},
            },
            "required": ["preview_task_id"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "image_to_3d",
        "description": "Создать текстурированную 3D-модель по картинке (публичный URL). Ждёт завершения.",
        "input_schema": {
            "type": "object",
            "properties": {"image_url": {"type": "string", "description": "Публичный URL изображения (jpg/png)."}},
            "required": ["image_url"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "name": "download_model",
        "description": "Скачать готовую модель в локальную папку models/.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "kind": {"type": "string", "enum": ["text", "image"], "description": "text — из text_to_3d/refine_model, image — из image_to_3d."},
                "format": {"type": "string", "enum": ["glb", "fbx", "obj", "usdz"]},
            },
            "required": ["task_id", "kind", "format"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


def _progress(status, pct):
    print(f"\r  Meshy: {status} {pct}%   ", end="", flush=True)


def _summary(task: dict) -> str:
    print()
    keys = ("id", "status", "progress", "model_urls", "thumbnail_url", "texture_urls", "task_error")
    return json.dumps({k: task.get(k) for k in keys if task.get(k) is not None}, ensure_ascii=False)


def run_tool(name: str, args: dict) -> str:
    if name == "text_to_3d":
        payload = {"mode": "preview", "prompt": args["prompt"], "art_style": args.get("art_style", "realistic")}
        if args.get("negative_prompt"):
            payload["negative_prompt"] = args["negative_prompt"]
        tid = meshy.create_task("text", payload)
        return _summary(meshy.wait_task("text", tid, on_progress=_progress))
    if name == "refine_model":
        payload = {"mode": "refine", "preview_task_id": args["preview_task_id"], "enable_pbr": True}
        if args.get("texture_prompt"):
            payload["texture_prompt"] = args["texture_prompt"]
        tid = meshy.create_task("text", payload)
        return _summary(meshy.wait_task("text", tid, on_progress=_progress))
    if name == "image_to_3d":
        tid = meshy.create_task("image", {"image_url": args["image_url"], "should_texture": True})
        return _summary(meshy.wait_task("image", tid, on_progress=_progress))
    if name == "download_model":
        task = meshy.get_task(args["kind"], args["task_id"])
        url = (task.get("model_urls") or {}).get(args["format"])
        if not url:
            return f"Формат {args['format']} недоступен для этой задачи (статус {task.get('status')})."
        path = meshy.download(url, MODELS_DIR / f"{args['task_id']}.{args['format']}")
        return f"Сохранено: {path.resolve()}"
    raise ValueError(f"Неизвестный инструмент {name}")


def chat_turn(client: anthropic.Anthropic, messages: list) -> str:
    """Один ход пользователя: крутим цикл, пока Claude вызывает инструменты."""
    while True:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        # Возвращаем ответ целиком (включая блоки thinking) — так требует API.
        messages.append({"role": "assistant", "content": response.content})

        for block in response.content:
            if block.type == "text" and block.text:
                print(f"\nClaude: {block.text}")

        if response.stop_reason == "refusal":
            print("\n[Claude отказался отвечать на этот запрос]")
            return "refusal"
        if response.stop_reason != "tool_use":
            return response.stop_reason

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"\n  → {block.name}({json.dumps(block.input, ensure_ascii=False)})")
            try:
                out, err = run_tool(block.name, block.input), False
            except Exception as e:  # ошибку отдаём Claude, чтобы он мог отреагировать
                out, err = f"Ошибка: {e}", True
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": out, "is_error": err})
        messages.append({"role": "user", "content": results})


def main() -> None:
    client = anthropic.Anthropic()
    messages: list = []
    print("3D-ассистент (Claude + Meshy). Опишите, что создать. Выход: Ctrl+C или 'exit'.")
    while True:
        try:
            text = input("\nВы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text.lower() in ("exit", "quit", "выход"):
            return
        if not text:
            continue
        checkpoint = len(messages)
        messages.append({"role": "user", "content": text})
        try:
            if chat_turn(client, messages) == "refusal":
                del messages[checkpoint:]
        except anthropic.AuthenticationError:
            sys.exit("Ошибка авторизации Claude: проверьте ANTHROPIC_API_KEY или выполните `ant auth login`.")
        except anthropic.RateLimitError:
            print("\nЛимит запросов Claude, попробуйте позже.")
            del messages[checkpoint:]
        except anthropic.APIStatusError as e:
            print(f"\nОшибка Claude API {e.status_code}: {e.message}")
            del messages[checkpoint:]
        except anthropic.APIConnectionError:
            print("\nНет связи с Claude API.")
            del messages[checkpoint:]


if __name__ == "__main__":
    main()
