from __future__ import annotations

from collections import Counter

import customtkinter as ctk

from src.models.crawl_data import PageRecord
from src.ui.components import TableFrame


class DashboardPage(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master)
        self.cards: dict[str, ctk.CTkLabel] = {}
        labels = ["Total Pages", "Internal Links", "External Links", "Images", "Broken Links", "SEO Score", "Average Response Time", "HTTP Status Distribution"]
        for i, label in enumerate(labels):
            card = ctk.CTkFrame(self)
            card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=8, pady=8)
            ctk.CTkLabel(card, text=label, text_color="#9ca3af").pack(pady=(12, 2))
            value = ctk.CTkLabel(card, text="0", font=("Segoe UI", 22, "bold"))
            value.pack(pady=(0, 12))
            self.cards[label] = value
        self.chart = ctk.CTkTextbox(self, height=260)
        self.chart.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=8, pady=8)
        for column in range(4):
            self.grid_columnconfigure(column, weight=1)
        self.grid_rowconfigure(2, weight=1)

    def update_metrics(self, pages: list[PageRecord]) -> None:
        status = Counter(page.status_code for page in pages)
        avg = sum(page.response_time for page in pages) / len(pages) if pages else 0
        score = sum(int(page.seo.get("score", 0)) for page in pages) / len(pages) if pages else 0
        values = {
            "Total Pages": len(pages), "Internal Links": sum(len(p.internal_links) for p in pages),
            "External Links": sum(len(p.external_links) for p in pages), "Images": sum(len(p.images) for p in pages),
            "Broken Links": sum(1 for p in pages if p.status_code >= 400), "SEO Score": f"{score:.0f}/100",
            "Average Response Time": f"{avg:.0f} ms", "HTTP Status Distribution": ", ".join(f"{k}:{v}" for k, v in status.items()),
        }
        for key, value in values.items():
            self.cards[key].configure(text=str(value))
        self.chart.delete("1.0", "end")
        self.chart.insert("1.0", "Live crawl chart\n" + "\n".join(f"HTTP {k}: {'█' * v} {v}" for k, v in status.items()))


class TablePage(ctk.CTkFrame):
    def __init__(self, master, columns: list[str]) -> None:
        super().__init__(master)
        self.table = TableFrame(self, columns)
        self.table.pack(fill="both", expand=True)

class ExportPage(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master)
        ctk.CTkLabel(self, text="Export Center", font=("Segoe UI", 24, "bold")).pack(pady=25)
        ctk.CTkLabel(self, text="Export functionality will be implemented in Phase 2.").pack(pady=10)
        for label in ["Export Excel", "Export CSV", "Export JSON", "Export HTML", "Export ZIP"]:
            ctk.CTkButton(self, text=label, state="disabled", width=220).pack(pady=8)

class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, settings) -> None:
        super().__init__(master)
        self.widgets = {}
        for label, value in [("Theme", "Dark"), ("Maximum Threads", settings.max_threads), ("Timeout", settings.timeout), ("User-Agent", settings.user_agent), ("Default Export Folder", "reports")]:
            row = ctk.CTkFrame(self)
            row.pack(fill="x", padx=20, pady=8)
            ctk.CTkLabel(row, text=label, width=180, anchor="w").pack(side="left")
            entry = ctk.CTkEntry(row)
            entry.insert(0, str(value))
            entry.pack(side="left", fill="x", expand=True)
            self.widgets[label] = entry
