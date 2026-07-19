from __future__ import annotations

import tkinter as tk
import webbrowser
from typing import Iterable

import customtkinter as ctk


class TableFrame(ctk.CTkFrame):
    def __init__(self, master, columns: list[str]) -> None:
        super().__init__(master)
        self.columns = columns
        self.grid_columnconfigure(0, weight=1)
        self.search_var = tk.StringVar()
        search = ctk.CTkEntry(self, textvariable=self.search_var, placeholder_text="Search and filter...")
        search.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        self.box = ctk.CTkTextbox(self, font=("Consolas", 12))
        self.box.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.box.bind("<Double-Button-1>", self._open_clicked_url)
        self.grid_rowconfigure(1, weight=1)
        self.rows: list[list[str]] = []
        self.search_var.trace_add("write", lambda *_: self.refresh())

    def set_rows(self, rows: Iterable[Iterable[object]]) -> None:
        self.rows = [[str(cell) for cell in row] for row in rows]
        self.refresh()

    def add_row(self, row: Iterable[object]) -> None:
        self.rows.append([str(cell) for cell in row])
        self.refresh()

    def refresh(self) -> None:
        query = self.search_var.get().lower()
        visible = [row for row in self.rows if not query or query in " ".join(row).lower()]
        widths = [max(len(col), 14) for col in self.columns]
        lines = [" | ".join(col.ljust(widths[index]) for index, col in enumerate(self.columns))]
        lines.append("-" * len(lines[0]))
        for row in visible:
            lines.append(" | ".join(row[index][:60].ljust(widths[index]) for index in range(len(self.columns))))
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("1.0", "\n".join(lines))
        self.box.configure(state="disabled")

    def _open_clicked_url(self, event: tk.Event) -> None:
        index = self.box.index(f"@{event.x},{event.y}")
        line_number = int(index.split(".")[0]) - 3
        if 0 <= line_number < len(self.rows):
            for cell in self.rows[line_number]:
                if cell.startswith(("http://", "https://")):
                    webbrowser.open(cell)
                    break
