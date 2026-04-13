import os
import json
import typing_extensions as typing
from flask import Flask, render_template, request
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
ACCESS_CODE_ENV_KEY = "ACCESS_CODE"

class UMLResponse(typing.TypedDict):
    uml_code: str
    diagram_type: str

def generate_uml(description: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "")
    
    proxy_url = "ваш_прокси_URL" 
    os.environ["HTTP_PROXY"] = proxy_url
    os.environ["HTTPS_PROXY"] = proxy_url

    genai.configure(api_key=api_key)

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={
            "response_mime_type": "application/json",
            "response_schema": UMLResponse
        }
    )
    
    prompt = (
        "Работай как опытный системный аналитик с опытом создания UML Sequence диаграмм более 15 лет.\n"
        "Задача: тебе нужно сделать UML диаграмму в формате кода PlantUML для Use Case: " + description + "\n\n"
        "Генерация PlantUML для UML-Sequence диаграммы должна быть по предоставленному Use Case.\n"
        "На UML-диаграмме покажи:\n"
        "+ всех участников процесса: пользователи, веб-приложения, Backend, внешние системы. "
        "Если в тексте Use Case есть описание микросервисов, сервисов, файловых хранилищ, брокеров и баз данных, то показывай их отдельно.\n"
        "+ В PlantUML при описании участников базы данные - database, брокер - queue\n"
        "+ бары активации - когда события начинается и завершается. Важно - если бар активации открылся, то он должен быть деактивирован, как процесс закончится.\n"
        "+ может быть так, что компонент запустит функцию внутри себя и тогда будут два бара активации.\n"
        "+ Если компонент вызывает сам себя, то должен быть тоже бар активации поверх другого бара активации.\n"
        "+ Все линии жизни должны иметь бары активации, когда они начинают работать. Самый первый бар, который начинает запускать первое событие - тоже.\n"
        "+ вправо обычные стрелки ->, которые подписаны глаголами и названиями вызовов конкретных методов. "
        "Если метода к бэкенду нет, но он должен быть, подставь [рекомендуется указать API метод] на языке описания use case. Пример: Зарегистрировать пользователя POST /users.\n"
        "+ стрелки ответов (сообщений в ответ на запросы) должны быть пунктирные -->. В ответ всегда данные или сообщения.\n"
        "+ показывать альтернативные сценарии и обработку ошибок, если только это есть в описании Use Case. Иначе - не надо.\n"
        "+ На брокерах бары активации не делать.\n\n"
        "Правило консистентности: на брокерах бары активации не делать.\n\n"
        "Верни результат СТРОГО в формате JSON с полями 'uml_code' (только код PlantUML) и 'diagram_type' (значение 'sequence').\n"
        "Не добавляй markdown (никаких ```), комментарии и пояснения вне JSON."
    )

    response = model.generate_content(prompt)
    
    try:
        data = json.loads(response.text)
        return data.get("uml_code", "").strip()
    except Exception:
        return response.text.strip()

@app.route("/", methods=["GET", "POST"])
def home() -> str:
    uml_result = ""
    error = ""
    description = ""
    access_code = ""

    if request.method == "POST":
        description = request.form.get("description", "").strip()
        access_code = request.form.get("access_code", "").strip()
        expected_access_code = os.getenv(ACCESS_CODE_ENV_KEY, "").strip()

        if not expected_access_code:
            error = "Доступ запрещен: код доступа не настроен."
        elif not access_code or access_code != expected_access_code:
            error = "Доступ запрещен: неверный код доступа."
        elif not description:
            error = "Введите описание диаграммы."
        else:
            try:
                uml_result = generate_uml(description)
            except Exception as exc:
                error = f"Ошибка генерации: {exc}"

    return render_template(
        "index.html",
        uml_result=uml_result,
        error=error,
        description=description,
        access_code=access_code,
    )

if __name__ == "__main__":
    app.run(debug=True)