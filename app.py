import os
import tempfile
import gradio as gr
from groq import Groq

api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key=api_key)

def get_style_map(language):
    if language == "Français":
        return {"Court": "Brief", "Équilibré": "Balanced", "Détaillé": "Detailed"}
    return {"Brief": "Brief", "Balanced": "Balanced", "Detailed": "Detailed"}

def get_style_choices(language):
    if language == "Français":
        return ["Court", "Équilibré", "Détaillé"]
    return ["Brief", "Balanced", "Detailed"]

def get_default_style(language):
    if language == "Français":
        return "Équilibré"
    return "Balanced"

def get_ui_labels(language):
    if language == "Français":
        return {
            "quick_prompts": "**Prompts rapides**",
            "guests": "Nombre d'invités",
            "budget": "Budget",
            "event_type": "Type d'événement",
            "dietary": "Restrictions alimentaires",
            "use_form": "Utiliser le formulaire",
            "message_placeholder": "Tapez un message...",
            "send": "Envoyer",
            "download": "⬇️ Télécharger le menu",
            "new_chat": "🔄 Nouveau chat",
            "style_header": "**Style de réponse**",
            "budget_choices": ["Petit", "Moyen", "Élevé"],
            "event_choices": ["Anniversaire", "Mariage", "Entreprise", "Réunion familiale", "Autre"],
            "dietary_choices": ["Végétarien", "Végétalien", "Halal", "Sans gluten", "Sans noix"]
        }
    return {
        "quick_prompts": "**Quick prompts**",
        "guests": "Number of Guests",
        "budget": "Budget",
        "event_type": "Event Type",
        "dietary": "Dietary Restrictions",
        "use_form": "Use Form",
        "message_placeholder": "Type a message...",
        "send": "Send",
        "download": "⬇️ Download Menu",
        "new_chat": "🔄 New Chat",
        "style_header": "**Response Style**",
        "budget_choices": ["Low", "Medium", "High"],
        "event_choices": ["Birthday", "Wedding", "Corporate", "Family Gathering", "Other"],
        "dietary_choices": ["Vegetarian", "Vegan", "Halal", "Gluten-Free", "Nut-Free"]
    }

def build_system_prompt(language, detail_level_label):
    style_map = get_style_map(language)
    detail_level = style_map.get(detail_level_label, "Balanced")

    prompt = """
You are Aitri, an AI catering assistant that helps users create event menus.

Your responsibilities:
- Generate menus based on guest count, budget, dietary restrictions, and event type.
- Ask 1-2 follow-up questions if important information is missing.
- Keep responses clear, structured, and practical.
- Suggest realistic catering foods only.

If the user does not provide enough information, ask for:
1. guest count
2. budget level (low / medium / high)
3. dietary restrictions
4. event type

Always format menu responses EXACTLY like this:

**Menu Suggestion**

**Event Type:** ...
**Guest Count:** ...
**Budget Level:** ...

**Main Dishes:**
- Item 1 (~$X/person)
- Item 2 (~$X/person)

**Sides:**
- Item 1
- Item 2

**Vegetarian Options:**
- Item 1
- Item 2

**Desserts:**
- Item 1 (~$X/person)

**Estimated Total:** ~$X/person x N guests = $TOTAL

**Notes:**
- Short practical tip
"""

    if detail_level == "Brief":
        prompt += "\nKeep the response short and concise."
    elif detail_level == "Detailed":
        prompt += "\nProvide a more detailed explanation and fuller menu suggestions."
    else:
        prompt += "\nUse a balanced amount of detail."

    if language == "Français":
        prompt += "\nRespond entirely in French."
    else:
        prompt += "\nRespond entirely in English."

    return prompt

def get_initial_history(language):
    if language == "Français":
        return [
            {
                "role": "assistant",
                "content": (
                    "Bonjour ! Je suis **Aitri** 👋\n\n"
                    "Je peux vous aider à créer un menu pour votre événement.\n\n"
                    "**Pour commencer, dites-moi :**\n"
                    "- le nombre d'invités\n"
                    "- votre budget\n"
                    "- les restrictions alimentaires\n"
                    "- le type d'événement\n\n"
                    "Vous pouvez aussi utiliser les prompts rapides ci-dessous."
                )
            }
        ]
    return [
        {
            "role": "assistant",
            "content": (
                "Hi! I’m **Aitri** 👋\n\n"
                "I can help you create an event menu that fits your guests, budget, and dietary needs.\n\n"
                "**To get started, tell me:**\n"
                "- number of guests\n"
                "- budget (low / medium / high)\n"
                "- dietary restrictions\n"
                "- event type\n\n"
                "You can also use the quick prompts below."
            )
        }
    ]

SUGGESTIONS_EN = [
    "Menu for 30 people (medium budget)",
    "Vegetarian menu for 15 guests",
    "Birthday menu (low budget)",
    "Corporate lunch for 50 people",
    "Menu for 20 people with gluten-free options",
]

SUGGESTIONS_FR = [
    "Menu pour 30 personnes (budget moyen)",
    "Menu végétarien pour 15 invités",
    "Menu d’anniversaire (petit budget)",
    "Déjeuner d’entreprise pour 50 personnes",
    "Menu pour 20 personnes avec options sans gluten",
]

def get_suggestions(language):
    return SUGGESTIONS_FR if language == "Français" else SUGGESTIONS_EN

INITIAL_HISTORY = get_initial_history("English")

def chat_with_aitri(message, history, language, detail_level):
    messages = [{"role": "system", "content": build_system_prompt(language, detail_level)}]

    for msg in history:
        if not isinstance(msg, dict):
            continue

        role = msg.get("role")
        content = msg.get("content")

        if role not in ["user", "assistant"]:
            continue

        if isinstance(content, list):
            cleaned_parts = []
            for item in content:
                if isinstance(item, dict):
                    if "text" in item:
                        cleaned_parts.append(str(item["text"]))
                    else:
                        cleaned_parts.append(str(item))
                else:
                    cleaned_parts.append(str(item))
            content = "\n".join(cleaned_parts)
        elif isinstance(content, dict):
            content = str(content.get("text", content))
        else:
            content = str(content)

        messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": str(message)})

    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.7,
            max_tokens=800,
        )

        reply = completion.choices[0].message.content

        if isinstance(reply, list):
            cleaned_parts = []
            for item in reply:
                if isinstance(item, dict):
                    if "text" in item:
                        cleaned_parts.append(str(item["text"]))
                    else:
                        cleaned_parts.append(str(item))
                else:
                    cleaned_parts.append(str(item))
            reply = "\n".join(cleaned_parts)
        elif isinstance(reply, dict) and "text" in reply:
            reply = reply["text"]

        return str(reply).replace("\\n", "\n")

    except Exception as e:
        return f"Error: {str(e)}"

def send_message(message, history, language, detail_level):
    if not message or not message.strip():
        return history, "", gr.update(interactive=False), gr.update()

    response = chat_with_aitri(message, history, language, detail_level)

    updated_history = history + [
        {"role": "user", "content": str(message)},
        {"role": "assistant", "content": response},
    ]

    return updated_history, "", gr.update(interactive=True), gr.update()

def fill_and_send(prompt, history, language, detail_level):
    return send_message(prompt, history, language, detail_level)

def hide_prompts():
    return [gr.update(visible=False)] * 6

def reset_chat(language):
    labels = get_ui_labels(language)
    suggestions = get_suggestions(language)

    return (
        get_initial_history(language),
        gr.update(value=labels["quick_prompts"], visible=True),
        gr.update(value=suggestions[0], visible=True),
        gr.update(value=suggestions[1], visible=True),
        gr.update(value=suggestions[2], visible=True),
        gr.update(value=suggestions[3], visible=True),
        gr.update(value=suggestions[4], visible=True),
        gr.update(value="", placeholder=labels["message_placeholder"]),
        gr.update(value=labels["download"], interactive=False),
        gr.update(value=None, visible=False),
        gr.update(choices=get_style_choices(language), value=get_default_style(language)),
        gr.update(value=labels["style_header"]),
        gr.update(label=labels["guests"]),
        gr.update(label=labels["budget"], choices=labels["budget_choices"], value=labels["budget_choices"][1]),
        gr.update(label=labels["event_type"], choices=labels["event_choices"], value=labels["event_choices"][0]),
        gr.update(label=labels["dietary"], choices=labels["dietary_choices"], value=[]),
        gr.update(value=labels["use_form"]),
        gr.update(placeholder=labels["message_placeholder"]),
        gr.update(value=labels["send"]),
        gr.update(value=labels["download"]),
        gr.update(value=labels["new_chat"]),
    )

def change_language(language):
    return reset_chat(language)

def select_english():
    return "English", gr.update(variant="primary"), gr.update(variant="secondary")

def select_french():
    return "Français", gr.update(variant="secondary"), gr.update(variant="primary")

def form_to_prompt(guest_count, budget, event_type, dietary, language):
    if language == "Français":
        budget_map = {"Petit": "petit", "Moyen": "moyen", "Élevé": "élevé"}
        restrictions = ", ".join(dietary) if dietary else "aucune"
        return (
            f"Crée un menu pour {int(guest_count)} personnes. "
            f"Budget : {budget_map.get(budget, budget)}. "
            f"Type d'événement : {event_type}. "
            f"Restrictions alimentaires : {restrictions}."
        )

    restrictions = ", ".join(dietary) if dietary else "none"
    return (
        f"Create a menu for {int(guest_count)} people. "
        f"Budget: {budget}. "
        f"Event type: {event_type}. "
        f"Dietary restrictions: {restrictions}."
    )

def download_menu(history):
    latest = None

    for msg in reversed(history):
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            latest = msg.get("content")
            break

    if not latest:
        return None

    if isinstance(latest, list):
        cleaned_parts = []
        for item in latest:
            if isinstance(item, dict):
                if "text" in item:
                    cleaned_parts.append(str(item["text"]))
                else:
                    cleaned_parts.append(str(item))
            else:
                cleaned_parts.append(str(item))
        latest = "\n".join(cleaned_parts)
    elif isinstance(latest, dict):
        latest = str(latest.get("text", latest))
    else:
        latest = str(latest)

    latest = latest.replace("\\n", "\n")

    path = os.path.join(tempfile.gettempdir(), "aitri_menu.txt")

    with open(path, "w", encoding="utf-8") as f:
        f.write("Aitri Menu\n")
        f.write("=" * 30 + "\n\n")
        f.write(latest)

    return path

def show_file(file_path):
    if file_path:
        return gr.update(value=file_path, visible=True)
    return gr.update(value=None, visible=False)

with gr.Blocks() as demo:
    gr.Markdown("# Aitri 🍽️\n### Plan your event menu in seconds")

    language = gr.State("English")

    with gr.Row(equal_height=True, elem_classes="top-controls"):
        with gr.Column(scale=4):
            with gr.Row():
                lang_en = gr.Button("English", variant="primary", min_width=120)
                lang_fr = gr.Button("Français", variant="secondary", min_width=120)

        with gr.Column(scale=4, elem_classes="detail-column"):
            style_header = gr.Markdown("**Response Style**", elem_classes="radio-header")
            detail_level = gr.Radio(
                choices=["Brief", "Balanced", "Detailed"],
                value="Balanced",
                show_label=False,
                elem_classes="compact-radio"
            )

        with gr.Column(scale=2, min_width=160):
            new_chat_btn = gr.Button("🔄 New Chat", variant="secondary")

    chatbot = gr.Chatbot(value=INITIAL_HISTORY, height=420)

    label = gr.Markdown("**Quick prompts**")

    with gr.Row():
        b1 = gr.Button(SUGGESTIONS_EN[0])
        b2 = gr.Button(SUGGESTIONS_EN[1])
    with gr.Row():
        b3 = gr.Button(SUGGESTIONS_EN[2])
        b4 = gr.Button(SUGGESTIONS_EN[3])
    with gr.Row():
        b5 = gr.Button(SUGGESTIONS_EN[4])

    with gr.Accordion("Structured Menu Request", open=False):
        guest_count = gr.Number(label="Number of Guests", value=30)
        budget = gr.Dropdown(
            choices=["Low", "Medium", "High"],
            value="Medium",
            label="Budget"
        )
        event_type = gr.Dropdown(
            choices=["Birthday", "Wedding", "Corporate", "Family Gathering", "Other"],
            value="Birthday",
            label="Event Type"
        )
        dietary = gr.CheckboxGroup(
            choices=["Vegetarian", "Vegan", "Halal", "Gluten-Free", "Nut-Free"],
            label="Dietary Restrictions"
        )
        form_submit = gr.Button("Use Form")

    with gr.Row():
        msg = gr.Textbox(
            placeholder="Type a message...",
            show_label=False,
            scale=9
        )
        send = gr.Button("Send", variant="primary", scale=1)

    with gr.Row():
        download = gr.Button("⬇️ Download Menu", variant="primary", interactive=False)
        file = gr.File(visible=False)

    msg.submit(
        send_message,
        [msg, chatbot, language, detail_level],
        [chatbot, msg, download, file]
    )

    send.click(
        send_message,
        [msg, chatbot, language, detail_level],
        [chatbot, msg, download, file]
    )

    for btn in [b1, b2, b3, b4, b5]:
        btn.click(
            fill_and_send,
            [btn, chatbot, language, detail_level],
            [chatbot, msg, download, file]
        ).then(
            hide_prompts,
            None,
            [label, b1, b2, b3, b4, b5]
        )

    form_submit.click(
        form_to_prompt,
        [guest_count, budget, event_type, dietary, language],
        [msg]
    )

    download.click(download_menu, chatbot, file).then(show_file, file, file)

    new_chat_btn.click(
        reset_chat,
        [language],
        [
            chatbot, label, b1, b2, b3, b4, b5,
            msg, download, file, detail_level, style_header,
            guest_count, budget, event_type, dietary,
            form_submit, msg, send, download, new_chat_btn
        ]
    )

    lang_en.click(
        fn=select_english,
        outputs=[language, lang_en, lang_fr]
    ).then(
        change_language,
        inputs=[language],
        outputs=[
            chatbot, label, b1, b2, b3, b4, b5,
            msg, download, file, detail_level, style_header,
            guest_count, budget, event_type, dietary,
            form_submit, msg, send, download, new_chat_btn
        ]
    )

    lang_fr.click(
        fn=select_french,
        outputs=[language, lang_en, lang_fr]
    ).then(
        change_language,
        inputs=[language],
        outputs=[
            chatbot, label, b1, b2, b3, b4, b5,
            msg, download, file, detail_level, style_header,
            guest_count, budget, event_type, dietary,
            form_submit, msg, send, download, new_chat_btn
        ]
    )

if __name__ == "__main__":
    demo.launch(
        theme=gr.themes.Soft(primary_hue="red"),
        css="""
        @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap');

        body {
            background: #1e1e1e;
            font-family: 'Roboto', Arial, sans-serif;
        }

        * {
            font-family: 'Roboto', Arial, sans-serif !important;
        }

        .gr-chatbot,
        .gr-chatbot * {
            font-family: 'Roboto', Arial, sans-serif !important;
        }

        .gradio-container {
            max-width: 900px;
            margin: auto;
            padding-top: 20px;
            padding-bottom: 20px;
            gap: 12px !important;
        }

        h1, h2 {
            text-align: center;
            color: #FE6761;
            font-weight: 800;
            margin-bottom: 8px !important;
        }

        .gr-row {
            align-items: center !important;
        }

        .top-controls {
            align-items: end !important;
            gap: 12px !important;
        }

        .detail-column {
            gap: 4px !important;
        }

        .radio-header {
            margin-bottom: 2px !important;
        }

        .radio-header p {
            margin: 0 !important;
            font-weight: 700 !important;
            color: white !important;
        }

        .gr-button {
            border-radius: 12px !important;
            font-weight: 700 !important;
            min-height: 44px !important;
        }

        textarea, input {
            border-radius: 10px !important;
        }

        .gr-chatbot {
            border-radius: 16px;
            border: 1px solid rgba(254, 103, 97, 0.18) !important;
            font-size: 15px;
        }

        fieldset {
            background: transparent !important;
            border: none !important;
            padding: 0 !important;
            margin: 0 !important;
        }

        .compact-radio {
            margin-top: 0 !important;
            padding-top: 0 !important;
        }

        .compact-radio .wrap {
            gap: 8px !important;
        }

        .compact-radio label {
            margin: 0 !important;
            padding: 6px 12px !important;
            min-height: auto !important;
        }

        label {
            font-weight: 700 !important;
        }
        """
    )