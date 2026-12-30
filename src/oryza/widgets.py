"""Small interface widgets used by the browser."""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option


class URLBar(Input):
    """Compact address and search input."""

    BINDINGS = [("escape", "blur", "Close address bar")]

    def __init__(self) -> None:
        super().__init__(placeholder="URL or search query…", id="url-bar")

    def action_blur(self) -> None:
        self.app.query_one("#page-scroll").focus()


class StatusBar(Static):
    """One-line page state and keyboard hints."""


class LinkScreen(ModalScreen[int | None]):
    """Filterable numbered link picker."""

    BINDINGS = [("escape", "dismiss(None)", "Close")]

    def __init__(self, links: list[tuple[int, str, str]]) -> None:
        super().__init__()
        self.links = links

    def compose(self) -> ComposeResult:
        with Vertical(id="link-dialog"):
            yield Static("Open a link · type its number or filter by text", id="link-heading")
            yield Input(placeholder="Number or link text", id="link-filter")
            yield OptionList(id="link-options")

    def on_mount(self) -> None:
        self._refresh_options("")
        self.query_one("#link-filter", Input).focus()

    @on(Input.Changed, "#link-filter")
    def filter_links(self, event: Input.Changed) -> None:
        self._refresh_options(event.value)

    def _refresh_options(self, query: str) -> None:
        options = self.query_one("#link-options", OptionList)
        options.clear_options()
        q = query.casefold().strip()
        for number, label, _ in self.links:
            if not q or q in str(number) or q in label.casefold():
                options.add_option(Option(f"[{number}]  {label}", id=str(number)))
        if options.option_count:
            options.highlighted = 0

    @on(OptionList.OptionSelected, "#link-options")
    def choose_link(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(int(event.option.id))

    @on(Input.Submitted, "#link-filter")
    def submit_filter(self, event: Input.Submitted) -> None:
        query = event.value.strip()
        if query.isdigit() and any(n == int(query) for n, _, _ in self.links):
            self.dismiss(int(query))
            return
        options = self.query_one("#link-options", OptionList)
        if options.highlighted is not None:
            option = options.get_option_at_index(options.highlighted)
            self.dismiss(int(option.id))
