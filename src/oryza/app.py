"""Textual terminal browser application."""

from __future__ import annotations

import asyncio

import httpx
from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Center, VerticalScroll
from textual.widgets import Input, Markdown, Static

from .fetcher import close_client, fetch_page, normalize_url
from .parser import Page, parse_page
from .widgets import LinkScreen, StatusBar, URLBar


class OryzaApp(App[None]):
    """Keyboard-driven reader-mode browser."""

    TITLE = "oryza"
    CSS = """
    Screen { background: #101418; color: #dce5e8; }
    #url-bar { height: 3; margin: 0 2; border: round #4b6268; }
    #page-scroll { height: 1fr; scrollbar-size: 1 1; }
    #page-center { width: 100%; align-horizontal: center; }
    #page { width: 88; max-width: 100%; padding: 1 3 2 3; }
    #status {
        height: 1;
        dock: bottom;
        background: #1b2428;
        color: #9fb1b5;
        padding: 0 1;
    }
    #loading { dock: top; height: 1; color: #78c9b8; padding: 0 2; }
    #link-dialog {
        width: 72;
        max-width: 90%;
        height: 22;
        border: round #78c9b8;
        background: #172024;
        padding: 1 2;
    }
    #link-heading { height: 2; color: #78c9b8; }
    #link-filter { height: 3; }
    #link-options { height: 1fr; }
    """
    BINDINGS = [
        ("o", "open_url", "Open"),
        ("slash", "open_url", "Search"),
        ("ctrl+l", "open_url", "Open"),
        ("j", "scroll_down", "Down"),
        ("down", "scroll_down", "Down"),
        ("k", "scroll_up", "Up"),
        ("up", "scroll_up", "Up"),
        ("d", "half_page_down", "Half page down"),
        ("space", "page_down", "Page down"),
        ("u", "half_page_up", "Half page up"),
        ("shift+space", "page_up", "Page up"),
        ("g", "top", "Top"),
        ("shift+g", "bottom", "Bottom"),
        ("f", "links", "Links"),
        ("l", "links", "Links"),
        ("shift+h", "back", "Back"),
        ("backspace", "back", "Back"),
        ("shift+l", "forward", "Forward"),
        ("r", "reload", "Reload"),
        ("m", "toggle_mode", "Mode"),
        ("y", "copy_url", "Copy URL"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, initial_url: str | None = None) -> None:
        super().__init__()
        self.initial_url = initial_url
        self.reader_mode = True
        self.current_url = ""
        self.page: Page | None = None
        self.history: list[str] = []
        self.history_index = -1

    def compose(self) -> ComposeResult:
        yield URLBar()
        yield Static("", id="loading")
        with VerticalScroll(id="page-scroll"):
            with Center(id="page-center"):
                welcome = (
                    "\n\n  **oryza**  ·  A fast, lightweight web browser for your terminal."
                    "\n\n  Press `o` to open a URL or search."
                )
                yield Markdown(welcome, id="page")
        yield StatusBar("oryza · press o to open · q to quit", id="status")

    def on_mount(self) -> None:
        if self.initial_url:
            self.navigate(self.initial_url)
        else:
            self.scroll.focus()

    async def on_unmount(self) -> None:
        await close_client()

    @property
    def markdown(self) -> Markdown:
        return self.query_one("#page", Markdown)

    @property
    def scroll(self) -> VerticalScroll:
        return self.query_one("#page-scroll", VerticalScroll)

    def action_open_url(self) -> None:
        bar = self.query_one(URLBar)
        bar.value = self.current_url
        bar.focus()
        bar.cursor_position = len(bar.value)

    @on(Input.Submitted, "#url-bar")
    def submit_url(self, event: Input.Submitted) -> None:
        self.navigate(event.value)

    @work(exclusive=True, group="navigation")
    async def navigate(self, value: str, *, add_history: bool = True) -> None:
        try:
            url = normalize_url(value)
        except ValueError as exc:
            self._show_error(str(exc))
            return
        self.query_one("#loading", Static).update("Fetching page…")
        try:
            final_url, html = await fetch_page(url)
            # Trafilatura is synchronous, so parsing runs outside the event loop.
            page = await asyncio.to_thread(parse_page, html, final_url, self.reader_mode)
        except (httpx.HTTPError, ValueError) as exc:
            self._show_error(self._friendly_error(exc))
            return
        except Exception as exc:
            self._show_error(f"Could not read page: {exc}")
            return
        self.current_url = final_url
        self.page = page
        self.markdown.update(page.markdown)
        self.scroll.scroll_home(animate=False)
        if add_history:
            # A new visit discards any forward history branch.
            del self.history[self.history_index + 1:]
            self.history.append(final_url)
            self.history_index = len(self.history) - 1
        self.query_one("#loading", Static).update("")
        self._update_status()

    @staticmethod
    def _friendly_error(exc: Exception) -> str:
        if isinstance(exc, httpx.TimeoutException):
            return "The request timed out. Try again."
        if isinstance(exc, httpx.HTTPStatusError):
            return f"Server returned HTTP {exc.response.status_code}."
        if isinstance(exc, httpx.ConnectError):
            if "certificate verify failed" in str(exc).lower():
                return "The secure connection could not be verified."
            return "Could not connect. Check the address and your connection."
        if isinstance(exc, httpx.TransportError):
            return "Secure connection failed or the server could not be reached."
        return f"Could not load page: {exc}"

    def _show_error(self, message: str) -> None:
        self.query_one("#loading", Static).update("")
        self.markdown.update(f"# Unable to open page\n\n{message}")
        self._update_status(message)

    def _update_status(self, message: str | None = None) -> None:
        if message:
            text = message
        elif self.page:
            max_scroll = self.scroll.virtual_size.height - self.scroll.size.height
            progress = (
                min(100, int(100 * self.scroll.scroll_y / max_scroll))
                if max_scroll > 0
                else 100
            )
            mode = "READER" if self.reader_mode else "FULL"
            text = (
                f"{self.page.title} · {self.current_url} · {progress}% · {mode} · "
                "o open  f links  q quit"
            )
        else:
            text = "oryza · o open  j/k scroll  f links  q quit"
        self.query_one("#status", StatusBar).update(text[:240])

    def action_scroll_down(self) -> None:
        self.scroll.scroll_relative(y=3, animate=False)
        self._update_status()

    def action_scroll_up(self) -> None:
        self.scroll.scroll_relative(y=-3, animate=False)
        self._update_status()

    def action_page_down(self) -> None:
        self.scroll.scroll_page_down(animate=False)
        self._update_status()

    def action_page_up(self) -> None:
        self.scroll.scroll_page_up(animate=False)
        self._update_status()

    def action_half_page_down(self) -> None:
        self.scroll.scroll_relative(y=max(1, self.scroll.size.height // 2), animate=False)
        self._update_status()

    def action_half_page_up(self) -> None:
        self.scroll.scroll_relative(y=-max(1, self.scroll.size.height // 2), animate=False)
        self._update_status()

    def action_top(self) -> None:
        self.scroll.scroll_home(animate=False)
        self._update_status()

    def action_bottom(self) -> None:
        self.scroll.scroll_end(animate=False)
        self._update_status()

    def action_links(self) -> None:
        if self.page and self.page.links:
            self.push_screen(LinkScreen(self.page.links), self._open_link)

    def _open_link(self, number: int | None) -> None:
        if number is not None and self.page:
            match = next((url for n, _, url in self.page.links if n == number), None)
            if match:
                self.navigate(match)

    def action_back(self) -> None:
        if self.history_index > 0:
            self.history_index -= 1
            self.navigate(self.history[self.history_index], add_history=False)

    def action_forward(self) -> None:
        if self.history_index + 1 < len(self.history):
            self.history_index += 1
            self.navigate(self.history[self.history_index], add_history=False)

    def action_reload(self) -> None:
        if self.current_url:
            self.navigate(self.current_url, add_history=False)

    def action_toggle_mode(self) -> None:
        self.reader_mode = not self.reader_mode
        if self.current_url:
            self.navigate(self.current_url, add_history=False)
        else:
            self._update_status()

    def action_copy_url(self) -> None:
        if not self.current_url:
            return
        try:
            self.copy_to_clipboard(self.current_url)
            self.notify("URL copied to clipboard", timeout=2)
        except Exception:
            self.notify("Clipboard is unavailable", timeout=2)

