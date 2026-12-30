# A fast, lightweight web browser for your terminal.


<p align="center">
  <img src="https://github.com/user-attachments/assets/e5462000-9428-4607-9507-ba8464fd3b0f" alt="oryza" width="320" />
</p>







**Oryza** fetches web pages and presents their readable content in a keyboard-driven interface. It uses reader extraction for articles and a Markdown conversion fallback for indexes and other pages. Links are numbered so you can open them without leaving the keyboard.

## Features

- Clean article view with headings, lists, links, and code blocks.
- Full-page Markdown mode for pages that do not have a main article.
- Numbered, searchable link picker.
- Browser history, reload, reading progress, and URL copying when a clipboard is available.
- Search queries opened through DuckDuckGo Lite.

## Install

Oryza requires Python 3.11 or newer. From the project directory, install it with either tool:

```sh
uv tool install .
```

```sh
pipx install .
```

You can also use Python's built-in virtual environment support. After downloading or cloning the project, open a terminal in its directory and run the commands for your operating system.

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

Once installed, start Oryza with `oryza` or `oryza https://example.com`. You can also run `python -m oryza` while the virtual environment is active.

## Usage

Start on the welcome screen:

```sh
oryza
```

Open a page directly:

```sh
oryza https://example.com
```

Press `o`, `/`, or `Ctrl+L` while the app is open to enter a URL or search. Bare domains such as `example.com` are opened over HTTPS. Text that looks like a search query, including input beginning with `?`, is sent to DuckDuckGo Lite.

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| `o`, `/`, `Ctrl+L` | Focus the address and search bar |
| `j` / `k`, `Down` / `Up` | Scroll down / up |
| `d` / `u` | Scroll half a page down / up |
| `Space` / `Shift+Space` | Scroll a page down / up |
| `g` / `G` | Jump to the top / bottom |
| `f` / `l` | Open the numbered link picker |
| `H` / `Backspace` | Go back |
| `L` | Go forward |
| `r` | Reload the current page |
| `m` | Toggle reader / full-page Markdown mode |
| `y` | Copy the current URL when clipboard support is available |
| `q` | Quit |

In the link picker, type a link number or part of its label to filter the list, then press `Enter` to open the highlighted result. Press `Escape` to close the picker or leave the address bar.
