import os

import gradio as gr

from . import db, frontend, service
from .annotation import SCOPES


def build_app():
    with gr.Blocks(title="LQM-VI · Đánh giá bản dịch") as demo:
        ui = frontend.EvaluationPage()
        bind_events(ui)
    return demo


def bind_events(ui):
    event = {
        "api_visibility": "undocumented",
        "show_progress": "hidden",
        "queue": False,
    }
    session = ui.session

    def start(name):
        try:
            state, notice = service.start(name)
        except ValueError as error:
            return {ui.notice: gr.update(value=str(error), visible=True)}
        return "", gr.update(visible=False), *frontend.page_values(state, notice)

    def advance(state, no_errors, data: gr.EventData):
        if state is None or state.row is None:
            return [gr.skip()] * len(ui.outputs)
        try:
            result = (
                service.save_current(state, no_errors)
                if data.target == ui.save
                else service.advance(state)
            )
        except ValueError as error:
            return {ui.save_feedback: gr.update(value=str(error), visible=True)}
        return frontend.page_values(*result)

    def select_span(state, displayed, data, scope):
        if (
            state
            and state.row
            and service.select_span(state, displayed, scope, data.index, data.value)
        ):
            span = state.span
            return state, f"{SCOPES[scope]} · {span['text']}"
        return gr.skip(), gr.skip()

    def select_source(state, displayed, data: gr.SelectData):
        return select_span(state, displayed, data, "source")

    def select_target(state, displayed, data: gr.SelectData):
        return select_span(state, displayed, data, "target")

    def add_error(state, category, error_type, subcategory, severity, note, no_errors):
        if no_errors:
            raise gr.Error(
                "Bỏ chọn Không có lỗi trước khi thêm nhãn lỗi.",
                title="Lỗi",
                print_exception=False,
            )
        try:
            service.add_error(state, category, error_type, subcategory, severity, note)
        except ValueError as error:
            raise gr.Error(str(error), title="Lỗi", print_exception=False) from error
        return state, *frontend.reset_form(), *frontend.error_values(state.errors)

    def remove_error(state, index):
        try:
            service.remove_error(state, index)
        except ValueError as error:
            raise gr.Error(str(error), title="Lỗi", print_exception=False) from error
        return state, *frontend.error_values(state.errors)

    gr.on(
        [ui.start.click, ui.name.submit],
        start,
        ui.name,
        [ui.name, ui.identity, *ui.outputs],
        **event,
    )
    gr.on(
        [ui.skip.click, ui.save.click],
        advance,
        [session, ui.no_errors],
        ui.outputs,
        **event,
    )

    for textbox, select in ((ui.source, select_source), (ui.target, select_target)):
        textbox.select(
            select,
            [session, textbox],
            [session, ui.selected],
            trigger_mode="always_last",
            **event,
        )

    label_outputs = [ui.severity, ui.note]
    ui.category.input(
        frontend.category_values,
        ui.category,
        [ui.error_type, ui.subcategory, *label_outputs],
        **event,
    )
    ui.error_type.input(
        frontend.type_values,
        [ui.category, ui.error_type],
        [ui.subcategory, *label_outputs],
        **event,
    )
    ui.subcategory.input(
        frontend.label_values,
        [ui.category, ui.error_type, ui.subcategory],
        label_outputs,
        **event,
    )
    ui.add.click(
        add_error,
        [
            session,
            ui.category,
            ui.error_type,
            ui.subcategory,
            ui.severity,
            ui.note,
            ui.no_errors,
        ],
        [session, *ui.form, *ui.error_list],
        **event,
    )
    ui.no_errors.input(
        lambda checked: (gr.update(interactive=not checked), gr.update(visible=False)),
        ui.no_errors,
        [ui.add, ui.save_feedback],
        trigger_mode="always_last",
        **event,
    )
    ui.remove.click(
        remove_error, [session, ui.tag_choice], [session, *ui.error_list], **event
    )


if __name__ == "__main__":
    db.init()
    port = os.environ.get("PORT")
    theme = gr.themes.Default(
        primary_hue="blue",
        neutral_hue="slate",
        spacing_size="sm",
        font=["Noto Sans", "system-ui", "sans-serif"],
    ).set(
        block_label_background_fill="transparent",
        block_label_background_fill_dark="transparent",
    )
    build_app().launch(
        server_name="0.0.0.0" if port else "127.0.0.1",
        server_port=int(port or "7860"),
        theme=theme,
        head=f"<style>{frontend.CSS}</style>",  # Keep the native @supports rule intact.
        js=frontend.READ_ONLY_TEXTBOXES,
        share=False,
        footer_links=[],
        enable_monitoring=False,
    )
