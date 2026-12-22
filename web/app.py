import os

import gradio as gr

from . import db
from .frontend import CSS, READ_ONLY_TEXTBOXES, EvaluationPage
from .router import bind_events
from .service import Session


def build_app():
    with gr.Blocks(title="LQM-VI · Đánh giá bản dịch") as demo:
        page = EvaluationPage(Session())
        bind_events(page)
    return demo


if __name__ == "__main__":
    db.init()
    port = os.environ.get("PORT")
    build_app().launch(
        server_name="0.0.0.0" if port else "127.0.0.1",
        server_port=int(port or "7860"),
        theme=gr.themes.Soft(primary_hue="blue", neutral_hue="slate"),
        css=CSS,
        js=READ_ONLY_TEXTBOXES,
        share=False,
        footer_links=[],
        enable_monitoring=False,
    )
