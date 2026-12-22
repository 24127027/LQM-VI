from functools import partial

import gradio as gr

from . import frontend, service


def call_service(action, *args):
    try:
        return action(*args)
    except ValueError as error:
        raise gr.Error(str(error)) from error


def start(code):
    state, navigation = call_service(service.start, code)
    return ["", *frontend.page_values(state, navigation)]


def navigate(state, action, choice=None):
    navigation = call_service(service.navigate, state, action, choice)
    return frontend.page_values(state, navigation)


def select_span(state, displayed, event, scope):
    if not call_service(
        service.select_span, state, displayed, scope, event.index, event.value
    ):
        return gr.skip(), gr.skip()
    return state, frontend.span_preview(state.span)


def select_source(state, displayed, event: gr.SelectData):
    return select_span(state, displayed, event, "source")


def select_target(state, displayed, event: gr.SelectData):
    return select_span(state, displayed, event, "target")


def choose_whole(state):
    call_service(service.select_whole, state)
    return state, frontend.span_preview(state.span)


def clear_form(state):
    service.clear_form(state)
    return [state, *frontend.form_values(state.span)]


def add_tag(state, category, error_type, subcategory, severity, note):
    call_service(
        service.add_tag, state, category, error_type, subcategory, severity, note
    )
    return [
        state,
        *frontend.form_values(state.span),
        *frontend.tag_values(state.draft.errors),
    ]


def edit_tag(state, index):
    error = call_service(service.edit_tag, state, index)
    return [state, *frontend.form_values(state.span, error)]


def delete_tag(state, index):
    call_service(service.delete_tag, state, index)
    return [
        state,
        *frontend.form_values(state.span),
        *frontend.tag_values(state.draft.errors),
    ]


def change_status(state, value):
    call_service(service.change_status, state, value)
    return state


def save_current(state, status):
    navigation = call_service(service.save_current, state, status)
    return frontend.page_values(state, navigation)


def bind_events(ui):
    event = {"api_visibility": "undocumented", "show_progress": "hidden"}
    session = ui.session
    gr.on(
        [ui.login.click, ui.access_code.submit],
        start,
        ui.access_code,
        [ui.access_code, *ui.page_outputs],
        **event,
    )
    ui.model.input(
        lambda state, value: navigate(state, "model", value),
        [session, ui.model],
        ui.page_outputs,
        **event,
    )
    ui.sample.input(
        lambda state, value: navigate(state, "sample", value),
        [session, ui.sample],
        ui.page_outputs,
        **event,
    )
    for button, action in (
        (ui.previous, "previous"),
        (ui.following, "next"),
        (ui.skip, "skip"),
        (ui.shuffle, "shuffle"),
    ):
        button.click(
            partial(navigate, action=action), session, ui.page_outputs, **event
        )
    for textbox, handler in ((ui.source, select_source), (ui.target, select_target)):
        textbox.select(
            handler,
            [session, textbox],
            [session, ui.selected],
            trigger_mode="always_last",
            **event,
        )
    ui.whole.click(choose_whole, session, [session, ui.selected], **event)

    label_output = [ui.severity, ui.definition, ui.note]
    ui.category.input(
        frontend.category_values,
        ui.category,
        [ui.error_type, ui.subcategory, *label_output],
        **event,
    )
    ui.error_type.input(
        frontend.type_values,
        [ui.category, ui.error_type],
        [ui.subcategory, *label_output],
        **event,
    )
    ui.subcategory.input(
        frontend.subcategory_values,
        [ui.category, ui.error_type, ui.subcategory],
        label_output,
        **event,
    )
    form_output = [session, *ui.form_outputs]
    tags_output = [*form_output, *ui.tag_outputs]
    ui.add.click(
        add_tag,
        [session, ui.category, ui.error_type, ui.subcategory, ui.severity, ui.note],
        tags_output,
        **event,
    )
    ui.cancel.click(clear_form, session, form_output, **event)
    ui.edit.click(edit_tag, [session, ui.tag_choice], form_output, **event)
    ui.remove.click(delete_tag, [session, ui.tag_choice], tags_output, **event)
    ui.status.input(change_status, [session, ui.status], session, **event)
    ui.save.click(
        save_current,
        [session, ui.status],
        ui.page_outputs,
        concurrency_limit=8,
        **event,
    )
